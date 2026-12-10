"""Command line scan, the bundled web interface and the report's next-step link."""

import dataclasses
import json

import pytest
from fastapi.testclient import TestClient

from hawcrypt_community import cli, config, html_report, reports_store, security
from hawcrypt_community import app as app_module
from hawcrypt_community.scanner import guard

from test_scan import tls_server  # noqa: F401  (fixture)


@pytest.fixture()
def local(monkeypatch, tmp_path):
    s = dataclasses.replace(config.settings, mode="local", reports_dir=tmp_path / "reports")
    for module in (guard, security, reports_store, html_report):
        monkeypatch.setattr(module, "settings", s)
    return s


@pytest.mark.parametrize("value,port,expected", [
    ("example.com", None, ("example.com", None)),
    ("example.com:8443", None, ("example.com", 8443)),
    ("example.com:8443", 9000, ("example.com", 9000)),
    ("192.0.2.1:22", None, ("192.0.2.1", 22)),
    ("[2001:db8::1]:443", None, ("2001:db8::1", 443)),
    ("2001:db8::1", None, ("2001:db8::1", None)),
])
def test_split_target(value, port, expected):
    assert cli.split_target(value, port) == expected


def _scan(risk: dict, pqc: bool) -> dict:
    full = {r: 0 for r in cli.RISK_ORDER} | risk
    return {"summary": {"risk": full, "pqc_key_exchange": pqc}}


def test_policy_gates():
    assert cli.failed_policy(_scan({"high": 2}, True), "none", False) == []
    assert cli.failed_policy(_scan({"high": 2}, True), "critical", False) == []
    assert "2 plan replacement" in cli.failed_policy(_scan({"high": 2}, True), "high", False)[0]
    assert cli.failed_policy(_scan({"medium": 1}, True), "high", False) == []
    assert cli.failed_policy(_scan({}, False), "none", True) == ["no post-quantum key exchange was negotiated or advertised"]


def test_scan_requires_authorisation(capsys):
    assert cli.main(["scan", "127.0.0.1:1"]) == 2
    assert "--authorised" in capsys.readouterr().err


def test_scan_refuses_metadata_address(local, capsys):
    assert cli.main(["scan", "169.254.169.254", "--authorised"]) == 2
    assert "Refused" in capsys.readouterr().err


def test_cli_scan_writes_reports_and_applies_policy(local, tls_server, tmp_path):  # noqa: F811
    html, js, md = tmp_path / "r.html", tmp_path / "r.json", tmp_path / "r.md"
    code = cli.main(["scan", f"127.0.0.1:{tls_server}", "--authorised", "--html", str(html), "--json", str(js),
                     "--markdown", str(md), "--save", "--fail-on", "high"])
    assert code == 1  # the self-signed EC certificate is quantum-vulnerable
    data = json.loads(js.read_text())
    assert data["reached"] and data["summary"]["quantum_vulnerable"] >= 1
    assert "<script" not in html.read_text().lower()
    assert "Policy failed" in md.read_text() and "| Risk |" in md.read_text()
    assert len(reports_store.list_reports()) == 1
    assert cli.main(["scan", f"127.0.0.1:{tls_server}", "--authorised"]) == 0  # no gate, no failure


def test_report_links_to_next_step_only_for_web_urls(local, monkeypatch):
    scan = {"target": "example.com", "port": 443, "protocol": "tls", "ip": "192.0.2.1", "scanned_at": "2026-01-01T00:00:00+00:00",
            "duration_seconds": 1, "errors": [], "details": {}, "findings": [], "scanner_version": "x",
            "risk_model_version": "y", "summary": {"risk": {r: 0 for r in cli.RISK_ORDER}, "headline": "h",
                                                    "migration_targets": []}, "exposure": "external",
            "data_sensitivity": "medium", "reached": True}
    assert "Need more than one endpoint?" in html_report.build(scan)
    monkeypatch.setattr(html_report, "settings", dataclasses.replace(local, pro_url="javascript:alert(1)"))
    assert "Need more than one endpoint?" not in html_report.build(scan)


def test_bundled_web_interface_is_served_with_a_page_csp(monkeypatch, tmp_path):
    web = tmp_path / "web"
    (web / "scan").mkdir(parents=True)
    (web / "index.html").write_text("<html>home</html>")
    (web / "scan" / "index.html").write_text("<html>scan page</html>")
    monkeypatch.setenv("HAWCRYPT_WEB_DIR", str(web))
    client = TestClient(app_module.create_app(), base_url="http://localhost")
    home = client.get("/")
    assert home.status_code == 200 and "home" in home.text
    assert "script-src 'self'" in home.headers["content-security-policy"]
    assert client.get("/scan/").text == "<html>scan page</html>"
    api = client.get("/api/health")
    assert api.json()["status"] == "ok" and api.headers["content-security-policy"].startswith("default-src 'none'")
