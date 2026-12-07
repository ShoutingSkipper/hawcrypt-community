"""HTTP API: validation, report generation, security headers, rate limits and route inventory."""

import io

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from hawcrypt_community import app as app_module
from hawcrypt_community.methodology import METHODOLOGY
from hawcrypt_community.security import RateLimiter

ALL_IDS = [q["id"] for d in METHODOLOGY["domains"] for q in d["questions"]]


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(app_module, "score_limiter", RateLimiter(1000, 60))
    monkeypatch.setattr(app_module, "report_limiter", RateLimiter(1000, 60))
    return TestClient(app_module.app)


def body(answer="partial", **extra):
    return {"answers": {q: {"answer": answer} for q in ALL_IDS}, **extra}


def pdf_text(content: bytes) -> str:
    return " ".join(p.extract_text() for p in PdfReader(io.BytesIO(content)).pages)


def test_methodology_endpoint(client):
    m = client.get("/api/methodology").json()
    assert m["version"] == "2.0.0" and len(m["domains"]) == 5
    assert sum(len(d["questions"]) for d in m["domains"]) == 25
    assert m["coverage"] == {"overall_min": 0.8, "domain_min": 0.5} and m["na_min_justification"] == 10


def test_score_endpoint(client):
    r = client.post("/api/score", json=body("substantial"))
    assert r.status_code == 200
    j = r.json()
    assert j["overall_score"] == 75.0 and j["classification"] == "Advanced" and j["coverage"] == 1.0
    assert len(j["distribution"]) == 5 and "strengths" in j and "gaps" in j
    assert "set-cookie" not in r.headers  # nothing to identify or resume server-side


@pytest.mark.parametrize("payload,fragment", [
    ({"answers": {"XX99": {"answer": "full"}}}, "unknown question"),
    ({"answers": {"CV01": {"answer": "yes"}}}, ""),
    ({"answers": {"CV01": {"answer": "na"}}}, "justification"),
    ({"answers": {"CV01": {"answer": "na", "justification": ".........."}}}, "justification"),
    ({"answers": {"CV01": {"answer": "full", "evidence": "x"}}}, ""),
    ({"answers": {}, "methodology_version": "1.0.0"}, ""),
    ({"answers": {}, "organisation_id": "x"}, ""),
])
def test_invalid_input_is_rejected(client, payload, fragment):
    r = client.post("/api/score", json=payload)
    assert r.status_code == 422
    assert fragment in r.json()["error"]["message"].lower()


def test_valid_not_applicable_is_accepted(client):
    b = body("full")
    b["answers"]["DR04"] = {"answer": "na", "justification": "We do not send sensitive data to third parties"}
    j = client.post("/api/score", json=b).json()
    dr = next(d for d in j["domains"] if d["id"] == "DR")
    assert dr["applicable"] == 4 and j["totals"]["not_applicable"] == 1


def test_oversized_request_is_refused(client):
    r = client.post("/api/score", content=b"{" + b" " * 70_000 + b"}",
                    headers={"Content-Type": "application/json"})
    assert r.status_code == 413


def test_report_contains_every_required_section(client):
    r = client.post("/api/report", json=body("partial", organisation="Example Ltd"))
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    text = pdf_text(r.content)
    for expected in ("Post-quantum readiness self-assessment", "Example Ltd", "Assessed", "50.0",
                     "Intermediate", "Coverage", "100%", "Results by domain", "Answer distribution",
                     "Strengths and gaps", "Prioritised recommendations", "How the score is calculated",
                     "not a technical", "self"):
        assert expected.lower() in text.lower(), expected


def test_incomplete_report_does_not_claim_a_band(client):
    r = client.post("/api/report", json={"answers": {"CV01": {"answer": "full"}}})
    text = pdf_text(r.content)
    assert "Not enough questions were answered" in text and "Incomplete" in text
    assert "Mature" not in text.split("Maturity bands")[0]


def test_organisation_name_is_cleaned(client):
    r = client.post("/api/report", json=body(organisation="Acme\x00\x07 Ltd"))
    assert r.status_code == 200 and "Acme Ltd" in pdf_text(r.content)
    assert client.post("/api/report", json=body(organisation="x" * 81)).status_code == 422


def test_security_headers(client):
    r = client.get("/api/methodology")
    for header in ("x-content-type-options", "x-frame-options", "referrer-policy", "content-security-policy",
                   "strict-transport-security"):
        assert header in r.headers
    assert r.headers["cache-control"] == "no-store"


def test_rate_limit(monkeypatch):
    monkeypatch.setattr(app_module, "report_limiter", RateLimiter(2, 60))
    c = TestClient(app_module.app)
    codes = [c.post("/api/report", json=body()).status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_only_assessment_routes_exist():
    paths = {r.path for r in app_module.app.routes if hasattr(r, "methods")}
    assert paths - {"/api/docs", "/api/docs/oauth2-redirect", "/api/openapi.json"} == {
        "/api/health", "/api/methodology", "/api/score", "/api/report",
        "/api/scan", "/api/scan-reports", "/api/scan-reports/{report_id}"}
    banned = ("finding", "asset", "cbom", "sarif", "import", "admin", "inventory", "lead", "auth", "token")
    assert not [p for p in paths if any(b in p for b in banned)]
