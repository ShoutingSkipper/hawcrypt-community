"""HawCrypt Community API.

Stateless: answers arrive with each request, are scored or rendered, and are not stored or
logged. There are no accounts, sessions, cookies or assessment identifiers.

Endpoints
    GET  /api/health
    GET  /api/methodology   question bank, answer scale, weights, bands, coverage rules
    POST /api/score         score + dashboard data for a set of answers
    POST /api/report        PDF report for a set of answers
"""

from __future__ import annotations

import os
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from . import __version__
from .insights import analyse
from .methodology import METHODOLOGY
from .report import build_report
from .schemas import NA_MIN, Assessment, ReportRequest
from .security import MAX_BODY_BYTES, RateLimiter, security_headers

score_limiter = RateLimiter(int(os.getenv("HAWCRYPT_RATE_LIMIT_SCORE", "60")), 60)
report_limiter = RateLimiter(int(os.getenv("HAWCRYPT_RATE_LIMIT_REPORT", "10")), 60)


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
        return {"status": "ok", "version": __version__}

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
    return app


app = create_app()
