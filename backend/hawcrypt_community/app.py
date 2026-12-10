"""HawCrypt Community API.

The questionnaire is stateless: answers arrive with each request, are scored or rendered, and
are not stored or logged. There are no accounts, sessions, cookies or assessment identifiers.

The endpoint scan exists only in local mode (HAWCRYPT_MODE=local, the default), when you run
HawCrypt Community on your own machine. It scans one host and one port per request and saves an
HTML report to your reports folder.

Endpoints
    GET    /api/health
    GET    /api/methodology        question bank, answer scale, weights, bands, coverage rules
    POST   /api/score              score + dashboard data for a set of answers
    POST   /api/report             PDF report for a set of answers
    POST   /api/scan               scan one endpoint, save its HTML report        (local mode)
    GET    /api/scan-reports       saved reports                                  (local mode)
    GET    /api/scan-reports/{id}  one saved HTML report                          (local mode)
    DELETE /api/scan-reports/{id}  delete a saved report                          (local mode)
"""

from __future__ import annotations

import os
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from . import __version__
from . import html_report, reports_store
from .config import settings
from .endpoint_scan import run_scan
from .insights import analyse
from .methodology import METHODOLOGY
from .report import build_report
from .scanner.guard import TargetRejected
from .schemas import NA_MIN, Assessment, ReportRequest, ScanRequest
from .security import MAX_BODY_BYTES, RateLimiter, local_only, security_headers

score_limiter = RateLimiter(int(os.getenv("HAWCRYPT_RATE_LIMIT_SCORE", "60")), 60)
report_limiter = RateLimiter(int(os.getenv("HAWCRYPT_RATE_LIMIT_REPORT", "10")), 60)
scan_limiter = RateLimiter(int(os.getenv("HAWCRYPT_RATE_LIMIT_SCAN", "10")), 60)
REPORT_CSP = "default-src 'none'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'self'"


def web_dir() -> Path | None:
    """The built web interface, bundled into release packages and the Docker image."""
    path = Path(os.getenv("HAWCRYPT_WEB_DIR", Path(__file__).parent / "web"))
    return path if (path / "index.html").is_file() else None


def public_methodology() -> dict:
    m = METHODOLOGY
    return {
        "version": m["version"],
        "answers": m["answers"],
        "domains": [{"id": d["id"], "name": d["name"], "weight": d["weight"],
                     "questions": [{"id": q["id"], "text": q["text"], "weight": q["weight"]} for q in d["questions"]]}
                    for d in m["domains"]],
        "bands": [{"upper": u, "label": label} for u, label in m["bands"]],
        "coverage": m["coverage"],
        "na_min_justification": NA_MIN,
    }


def create_app() -> FastAPI:
    docs = os.getenv("HAWCRYPT_ENABLE_DOCS", "1") == "1"
    app = FastAPI(title="HawCrypt Community API", version=__version__,
                  docs_url="/api/docs" if docs else None, redoc_url=None, swagger_ui_oauth2_redirect_url=None,
                  openapi_url="/api/openapi.json" if docs else None)
    origins = [o for o in os.getenv("HAWCRYPT_CORS_ORIGINS", "").split(",") if o]
    if origins:  # only needed when the frontend is served from another origin
        app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"],
                           allow_headers=["Content-Type"], allow_credentials=False)
    app.middleware("http")(security_headers)

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, exc: RequestValidationError):
        msgs = [str(e.get("msg", "")).removeprefix("Value error, ") for e in exc.errors()][:5]
        return JSONResponse({"error": {"message": "; ".join(msgs) or "Invalid request"}}, status_code=422)

    @app.get("/api/health")
    def health():
        return {"status": "ok", "version": __version__, "scan_enabled": settings.scan_enabled,
                "reports_dir": str(settings.reports_dir) if settings.scan_enabled else None,
                "pro_url": settings.pro_url}

    @app.post("/api/scan")
    def scan(body: ScanRequest, request: Request):
        local_only(request)
        scan_limiter.check(request)
        try:
            result = run_scan(body.target, body.port, body.protocol, body.data_sensitivity)
        except TargetRejected as exc:
            raise HTTPException(422, str(exc)) from exc
        result["authorisation"] = "The user confirmed they own or are authorised to test this endpoint."
        result["report_id"] = reports_store.save(html_report.build(result), result)
        return result

    @app.get("/api/scan-reports")
    def scan_reports(request: Request):
        local_only(request)
        return {"folder": str(settings.reports_dir), "reports": reports_store.list_reports()}

    @app.get("/api/scan-reports/{report_id}")
    def scan_report(report_id: str, request: Request, download: bool = False):
        local_only(request)
        html = reports_store.read(report_id)
        if html is None:
            raise HTTPException(404, "Report not found")
        headers = {"Content-Security-Policy": REPORT_CSP}
        if download:
            headers["Content-Disposition"] = f'attachment; filename="hawcrypt-scan-{report_id[:8]}.html"'
        return HTMLResponse(html, headers=headers)

    @app.delete("/api/scan-reports/{report_id}", status_code=204)
    def delete_scan_report(report_id: str, request: Request):
        local_only(request)
        if not reports_store.delete(report_id):
            raise HTTPException(404, "Report not found")
        return Response(status_code=204)

    @app.get("/api/methodology")
    def methodology():
        return public_methodology()

    @app.post("/api/score")
    def score(body: Assessment, request: Request):
        score_limiter.check(request)
        return analyse(body.plain())

    @app.post("/api/report")
    def report(body: ReportRequest, request: Request):
        report_limiter.check(request)
        pdf = build_report(analyse(body.plain()), body.plain(), body.organisation,
                           datetime.now(timezone.utc))
        return Response(pdf, media_type="application/pdf", headers={
            "Content-Disposition": 'attachment; filename="pqc-readiness-assessment.pdf"'})

    app.state.max_body = MAX_BODY_BYTES
    web = web_dir()
    if web is not None:  # one process serves the app and the API (release packages, Docker)
        app.mount("/", StaticFiles(directory=web, html=True), name="web")
    return app


app = create_app()
