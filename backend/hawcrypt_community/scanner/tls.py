"""TLS discovery (PRD 8.1).

Three sources, in order of trust:
1. Python ssl handshakes: protocol enumeration, negotiated cipher, leaf certificate.
2. OpenSSL s_client (3.5+): negotiated key-exchange group, peer signature type,
   full chain, and a probe for hybrid X25519MLKEM768 support.
3. SSLScan, when installed: full cipher-suite enumeration.

Python alone cannot see the TLS 1.3 key-exchange group. When OpenSSL is missing the
group is recorded as inferred, never as confirmed.
"""

from __future__ import annotations

import re
import shutil
import socket
import ssl
import subprocess
import warnings
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.serialization import Encoding
from cryptography.hazmat.primitives.asymmetric import dsa, ec, ed448, ed25519, rsa

from .. import SCANNER_VERSION
from ..config import settings
from .sandbox import run_tool
from .guard import resolve_and_validate

PROTOCOLS = [
    ("TLSv1.0", ssl.TLSVersion.TLSv1),
    ("TLSv1.1", ssl.TLSVersion.TLSv1_1),
    ("TLSv1.2", ssl.TLSVersion.TLSv1_2),
    ("TLSv1.3", ssl.TLSVersion.TLSv1_3),
]


@dataclass
class CertInfo:
    subject: str
    issuer: str
    serial: str
    not_before: str
    not_after: str
    days_remaining: int
    key_algorithm: str
    key_size: int | None
    curve: str | None
    signature_algorithm: str
    san: list[str]
    sha256: str
    position: int  # 0 = leaf
    self_signed: bool


@dataclass
class TLSScanResult:
    hostname: str
    port: int
    ip: str
    scanned_at: str
    scanner_version: str
    protocols: dict[str, bool] = field(default_factory=dict)
    negotiated: dict[str, str] = field(default_factory=dict)  # protocol -> cipher
    cipher_suites: list[str] = field(default_factory=list)
    key_exchange: dict = field(default_factory=dict)
    pqc_hybrid_supported: bool | None = None  # True/False only after a conclusive probe
    pqc_hybrid: str = "not_tested"  # supported | unsupported | unknown | error | not_tested
    pqc_hybrid_reason: str | None = None
    peer_signature: str | None = None
    certificates: list[CertInfo] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _name(n: x509.Name) -> str:
    return n.rfc4514_string()


def parse_certificate(der: bytes, position: int = 0) -> CertInfo:
    cert = x509.load_der_x509_certificate(der)
    pub = cert.public_key()
    curve = None
    if isinstance(pub, rsa.RSAPublicKey):
        alg, size = "RSA", pub.key_size
    elif isinstance(pub, ec.EllipticCurvePublicKey):
        alg, size, curve = "EC", pub.curve.key_size, pub.curve.name
    elif isinstance(pub, ed25519.Ed25519PublicKey):
        alg, size = "Ed25519", 256
    elif isinstance(pub, ed448.Ed448PublicKey):
        alg, size = "Ed448", 456
    elif isinstance(pub, dsa.DSAPublicKey):
        alg, size = "DSA", pub.key_size
    else:
        alg, size = type(pub).__name__, None
    try:
        sig = cert.signature_algorithm_oid._name  # noqa: SLF001
    except Exception:
        sig = cert.signature_algorithm_oid.dotted_string
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName)
        names = san.value.get_values_for_type(x509.DNSName)
    except x509.ExtensionNotFound:
        names = []
    not_after = cert.not_valid_after_utc
    return CertInfo(
        subject=_name(cert.subject), issuer=_name(cert.issuer),
        serial=format(cert.serial_number, "x"),
        not_before=cert.not_valid_before_utc.isoformat(), not_after=not_after.isoformat(),
        days_remaining=(not_after - datetime.now(timezone.utc)).days,
        key_algorithm=alg, key_size=size, curve=curve, signature_algorithm=sig,
        san=names[:20], sha256=cert.fingerprint(hashes.SHA256()).hex(),
        position=position, self_signed=cert.subject == cert.issuer,
    )


def _handshake(ip: str, host: str, port: int, version: ssl.TLSVersion, timeout: float):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # discovery, not trust evaluation
    with warnings.catch_warnings():  # probing legacy versions is the point
        warnings.simplefilter("ignore", DeprecationWarning)
        ctx.minimum_version = version
        ctx.maximum_version = version
    # Offer every suite: the question is what the server accepts, not what is wise.
    # A narrower offer turns "accepts only legacy suites" into a false "protocol not supported".
    ctx.set_ciphers("ALL:COMPLEMENTOFALL:@SECLEVEL=0")
    with socket.create_connection((ip, port), timeout=timeout) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as tls:
            return tls.version(), tls.cipher(), tls.getpeercert(binary_form=True)


def _openssl(args: list[str], timeout: float) -> tuple[str, str]:
    """Run openssl. Returns (status, output) with status ok, missing, timeout or error.

    A failed run is never confused with an empty answer from the server.
    """
    exe = shutil.which("openssl")
    if not exe:
        return "missing", ""
    try:
        proc = run_tool([exe, *args], timeout, stdin_data=b"")
    except subprocess.TimeoutExpired:
        return "timeout", ""
    except OSError as exc:
        return "error", str(exc)
    return "ok", proc.stdout.decode("utf-8", "replace") + proc.stderr.decode("utf-8", "replace")


PEM = re.compile(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----", re.S)
GROUP = re.compile(r"Negotiated TLS1\.3 group: (\S+)|(?:Server|Peer) Temp Key: ([^,\n]+)")
HYBRID = "X25519MLKEM768"
# The server answered and refused the offered group, as opposed to a network or tool failure.
REFUSAL = re.compile(r"handshake failure|alert number 40|alert number 47|alert number 71|"
                     r"illegal parameter|insufficient security|no suitable key share|no shared group", re.I)


def negotiated_group(out: str) -> str | None:
    m = GROUP.search(out)
    return (m.group(1) or m.group(2)).strip() if m else None


def classify_hybrid_probe(status: str, out: str) -> tuple[str, str | None]:
    """Turn one `openssl s_client -tls1_3 -groups X25519MLKEM768` run into an explicit outcome.

    Returns (outcome, reason). `unsupported` needs a handshake that reached the server and a
    refusal from it. Timeouts, start failures and unrecognised output are unknown or error,
    never "unsupported".
    """
    if status == "missing":
        return "not_tested", "no openssl binary available"
    if status == "timeout":
        return "unknown", "the probe timed out"
    if status == "error":
        return "error", f"the probe could not start: {out[:120]}"
    if "Unknown group" in out or "Error with command" in out or "unknown option" in out.lower():
        return "not_tested", "the local OpenSSL is too old to offer X25519MLKEM768"
    group = negotiated_group(out) or ""
    if HYBRID.lower() in group.lower():
        return "supported", None
    if "CONNECTED" in out and REFUSAL.search(out):
        return "unsupported", None
    if "CONNECTED" not in out:
        return "unknown", "no connection was established for the probe"
    return "unknown", "the probe completed without a recognisable result"


def _openssl_probe(ip: str, host: str, port: int, timeout: float, result: TLSScanResult) -> None:
    target = f"[{ip}]:{port}" if ":" in ip else f"{ip}:{port}"
    base = ["s_client", "-connect", target, "-servername", host]
    status, out = _openssl([*base, "-showcerts"], timeout)
    if status != "ok" or not out:
        result.pqc_hybrid = "not_tested" if status == "missing" else "unknown"
        result.pqc_hybrid_reason = "no openssl binary available" if status == "missing" else f"openssl {status}"
        if status != "missing":
            result.errors.append(f"openssl: {status}")
        return
    result.tools.append("openssl")
    group = negotiated_group(out)
    if group:
        result.key_exchange = {"group": group, "confidence": "confirmed", "source": "openssl s_client"}
    m = re.search(r"(?:Peer )?[Ss]ignature type: (\S+)", out)
    if m:
        result.peer_signature = m.group(1)
    pems = PEM.findall(out)
    if len(pems) > 1:
        chain = []
        for i, pem in enumerate(pems):
            try:
                der = x509.load_pem_x509_certificate(pem.encode()).public_bytes(Encoding.DER)
                chain.append(parse_certificate(der, i))
            except ValueError:
                continue
        if chain:
            result.certificates = chain
    h_status, hybrid = _openssl([*base, "-tls1_3", "-groups", HYBRID], timeout)
    result.pqc_hybrid, result.pqc_hybrid_reason = classify_hybrid_probe(h_status, hybrid)
    result.pqc_hybrid_supported = {"supported": True, "unsupported": False}.get(result.pqc_hybrid)


def _sslscan(ip: str, host: str, port: int, timeout: float, result: TLSScanResult) -> None:
    exe = shutil.which("sslscan")
    if not exe:
        return
    try:
        proc = run_tool([exe, "--no-colour", "--xml=-", f"--sni-name={host}", f"{ip}:{port}"], timeout * 6)
        root = ET.fromstring(proc.stdout)
    except (subprocess.TimeoutExpired, OSError, ET.ParseError) as exc:
        result.errors.append(f"sslscan: {exc}")
        return
    result.tools.append("sslscan")
    suites = {c.get("cipher") for c in root.iter("cipher") if c.get("status") in {"accepted", "preferred"}}
    result.cipher_suites = sorted(s for s in suites if s)


def _infer_kex(result: TLSScanResult) -> None:
    """Fallback when no tool reported the negotiated group.

    TLS 1.3 cipher suites do not encode the key exchange, so nothing is inferred when TLS 1.3 is
    negotiated: the group stays unknown. Only TLS 1.2 suite names (ECDHE-, DHE-, plain RSA)
    carry the key-exchange family.
    """
    if result.key_exchange:
        return
    if "TLSv1.3" in result.negotiated:
        result.key_exchange = {"group": None, "confidence": "unknown",
                               "source": "TLS 1.3 was negotiated but no tool reported the group"}
        return
    best = "TLSv1.2" if "TLSv1.2" in result.negotiated else None
    if not best:
        return
    cipher = result.negotiated[best]
    if "ECDHE" in cipher:
        group = "ECDHE"
    elif "DHE" in cipher:
        group = "DHE"
    else:
        group = "RSA"
    result.key_exchange = {"group": group, "confidence": "inferred",
                           "source": f"cipher suite {cipher}"}


def scan_endpoint(hostname: str, port: int = 443, timeout: float | None = None,
                  pinned_ip: str | None = None) -> TLSScanResult:
    timeout = timeout or settings.scan_timeout_seconds
    ip = pinned_ip or resolve_and_validate(hostname, port)
    result = TLSScanResult(hostname=hostname, port=port, ip=ip,
                           scanned_at=datetime.now(timezone.utc).isoformat(),
                           scanner_version=SCANNER_VERSION, tools=["python-ssl"])
    leaf_der = None
    for label, version in PROTOCOLS:
        try:
            _, cipher, der = _handshake(ip, hostname, port, version, timeout)
            result.protocols[label] = True
            result.negotiated[label] = cipher[0]
            leaf_der = leaf_der or der
        except (ssl.SSLError, ValueError):
            result.protocols[label] = False
        except OSError as exc:
            result.protocols[label] = False
            result.errors.append(f"{label}: {exc}")
    if not any(result.protocols.values()):
        result.errors.append("No TLS handshake succeeded")
        return result
    if leaf_der:
        result.certificates = [parse_certificate(leaf_der, 0)]
    _openssl_probe(ip, hostname, port, timeout, result)
    _sslscan(ip, hostname, port, timeout, result)
    if not result.cipher_suites:
        result.cipher_suites = sorted(set(result.negotiated.values()))
    _infer_kex(result)
    return result
