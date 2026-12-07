"""Single-endpoint scan: target rules, the local-only gate, report storage and the HTML report."""

import dataclasses
import datetime
import socket
import ssl
import threading

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID
from fastapi.testclient import TestClient

from hawcrypt_community import app as app_module
from hawcrypt_community import config, reports_store, security
from hawcrypt_community.scanner import guard
from hawcrypt_community.security import RateLimiter

HOSTILE_CN = '<script>alert(1)</script>"><img src=x onerror=alert(2)>'


@pytest.fixture()
def local(monkeypatch, tmp_path):
    s = dataclasses.replace(config.settings, mode="local", reports_dir=tmp_path / "reports")
    for module in (guard, security, reports_store, app_module):
        monkeypatch.setattr(module, "settings", s)
    monkeypatch.setattr(app_module, "scan_limiter", RateLimiter(1000, 60))
    return TestClient(app_module.app, base_url="http://localhost")


@pytest.fixture(scope="module")
def tls_server(tmp_path_factory):
    """A local TLS 1.2/1.3 server whose certificate subject is hostile markup."""
    d = tmp_path_factory.mktemp("tls")
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, HOSTILE_CN[:64])])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(1).not_valid_before(now).not_valid_after(now + datetime.timedelta(days=30))
            .sign(key, hashes.SHA256()))
    (d / "c.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    (d / "k.pem").write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                serialization.NoEncryption()))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(d / "c.pem", d / "k.pem")
    srv = socket.create_server(("127.0.0.1", 0))
    port = srv.getsockname()[1]
    stop = threading.Event()

    def loop():
        srv.settimeout(0.5)
        while not stop.is_set():
            try:
                conn, _ = srv.accept()
            except OSError:
                continue
            try:
                with ctx.wrap_socket(conn, server_side=True) as s:
                    s.recv(1)
            except (ssl.SSLError, OSError):
                pass

    threading.Thread(target=loop, daemon=True).start()
    yield port
    stop.set()
    srv.close()


# ---------- the full flow against a real local endpoint ----------

def test_scan_saves_an_escaped_html_report(local, tls_server):
    r = local.post("/api/scan", json={"target": "127.0.0.1", "port": tls_server, "authorised": True})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["reached"] and j["protocol"] == "tls" and j["exposure"] == "internal"
    certs = [f for f in j["findings"] if f["component"] == "certificate-public-key"]
    assert certs and certs[0]["algorithm"] == "EC" and certs[0]["pqc_target"].startswith("FIPS 204")
    listed = local.get("/api/scan-reports").json()["reports"]
    assert [x["id"] for x in listed] == [j["report_id"]]
    html = local.get(f"/api/scan-reports/{j['report_id']}")
    assert html.status_code == 200 and html.headers["content-type"].startswith("text/html")
    assert "default-src 'none'" in html.headers["content-security-policy"]
    body = html.text
    # The hostile certificate subject is shown, but only as text.
    assert "&lt;script" in body and "<script" not in body.lower() and "<img" not in body.lower()
    assert "HawCrypt" in body and "Limits of this scan" in body
    dl = local.get(f"/api/scan-reports/{j['report_id']}?download=true")
    assert "attachment" in dl.headers["content-disposition"]
    assert local.delete(f"/api/scan-reports/{j['report_id']}").status_code == 204
    assert local.get("/api/scan-reports").json()["reports"] == []


def test_ssh_port_defaults_to_ssh_probe(local):
    srv = socket.create_server(("127.0.0.1", 0))
    port = srv.getsockname()[1]

    def serve():
        conn, _ = srv.accept()
        conn.sendall(b"SSH-2.0-OpenSSH_9.9\r\n")
        conn.close()

    threading.Thread(target=serve, daemon=True).start()
    r = local.post("/api/scan", json={"target": "127.0.0.1", "port": port, "protocol": "ssh", "authorised": True})
    srv.close()
    assert r.status_code == 200 and r.json()["protocol"] == "ssh"
    # No KEXINIT followed the banner: the offer is unknown, never treated as safe.
    assert all(f["quantum_risk"] == "unknown" for f in r.json()["findings"])


# ---------- one endpoint, valid targets only ----------

@pytest.mark.parametrize("target", ["https://example.com", "example.com/path", "10.0.0.0/24", "a.com,b.com",
                                    "a.com b.com", "-oProxyCommand=x", "example.com:443", ""])
def test_only_one_plain_host_is_accepted(local, target):
    r = local.post("/api/scan", json={"target": target, "port": 443, "authorised": True})
    assert r.status_code == 422


@pytest.mark.parametrize("target", ["169.254.169.254", "169.254.1.1", "0.0.0.0", "224.0.0.1", "255.255.255.255",
                                    "fd00:ec2::254", "::ffff:169.254.169.254"])
def test_metadata_and_non_host_addresses_are_refused(local, target):
    r = local.post("/api/scan", json={"target": target, "port": 443, "authorised": True})
    assert r.status_code == 422


def test_authorisation_is_required(local):
    r = local.post("/api/scan", json={"target": "127.0.0.1", "port": 443, "authorised": False})
    assert r.status_code == 422 and "authorised" in r.json()["error"]["message"]


@pytest.mark.parametrize("bad", [{"port": 0}, {"port": 70000}, {"protocol": "http"}, {"targets": ["a", "b"]}])
def test_invalid_scan_requests(local, bad):
    body = {"target": "127.0.0.1", "port": 443, "authorised": True, **bad}
    assert local.post("/api/scan", json=body).status_code == 422


# ---------- local-only gate ----------

def test_scan_is_off_in_public_mode(monkeypatch):
    s = dataclasses.replace(config.settings, mode="public")
    for module in (guard, security, reports_store, app_module):
        monkeypatch.setattr(module, "settings", s)
    c = TestClient(app_module.app, base_url="http://localhost")
    assert c.post("/api/scan", json={"target": "example.com", "port": 443, "authorised": True}).status_code == 404
    assert c.get("/api/scan-reports").status_code == 404
    assert c.get("/api/health").json()["scan_enabled"] is False


def test_public_mode_refuses_private_targets_and_odd_ports(monkeypatch):
    monkeypatch.setattr(guard, "settings", dataclasses.replace(config.settings, mode="public"))
    with pytest.raises(guard.TargetRejected):
        guard.resolve_and_validate("127.0.0.1", 443)
    with pytest.raises(guard.TargetRejected):
        guard.resolve_and_validate("example.com", 8080)


def test_dns_rebinding_host_is_refused(local):
    r = local.post("/api/scan", json={"target": "127.0.0.1", "port": 1, "authorised": True},
                   headers={"Host": "attacker.example"})
    assert r.status_code == 403


def test_cross_site_request_is_refused(local):
    r = local.post("/api/scan", json={"target": "127.0.0.1", "port": 1, "authorised": True},
                   headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    assert local.get("/api/scan-reports", headers={"Origin": "http://localhost:3000"}).status_code == 200


@pytest.mark.parametrize("rid", ["../../etc/passwd", "..%2F..%2Fsecret", "a" * 31, "A" * 32, "0" * 33])
def test_report_ids_cannot_escape_the_folder(local, rid):
    assert local.get(f"/api/scan-reports/{rid}").status_code == 404
    assert reports_store.read(rid) is None and reports_store.delete(rid) is False
