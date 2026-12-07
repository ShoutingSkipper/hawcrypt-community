"""SSH discovery (dossier module B).

Reads the server identification banner and its SSH_MSG_KEXINIT algorithm offer, then
disconnects. No key exchange is completed and no credentials are sent. Everything here
is *advertised*: the server lists what it would accept, not what a session negotiated.
"""

from __future__ import annotations

import socket
import struct
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

from .. import pqc
from ..config import settings
from ..evidence import make_finding
from .guard import resolve_and_validate

SSH_SCANNER_VERSION = "hawcrypt-ssh/1.0.0"
CLIENT_BANNER = b"SSH-2.0-HawCrypt_Scanner_1.0\r\n"
MSG_KEXINIT = 20
MAX_PACKET = 256 * 1024
LISTS = ["kex", "hostkey", "cipher_c2s", "cipher_s2c", "mac_c2s", "mac_s2c",
         "compression_c2s", "compression_s2c", "lang_c2s", "lang_s2c"]


@dataclass
class SSHScanResult:
    hostname: str
    port: int
    ip: str
    scanned_at: str
    scanner_version: str = SSH_SCANNER_VERSION
    banner: str | None = None
    algorithms: dict[str, list[str]] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("connection closed")
        buf += chunk
    return buf


def parse_kexinit(payload: bytes) -> dict[str, list[str]]:
    if not payload or payload[0] != MSG_KEXINIT:
        raise ValueError("not a KEXINIT message")
    pos = 1 + 16  # message id + cookie
    out: dict[str, list[str]] = {}
    for name in LISTS:
        (length,) = struct.unpack(">I", payload[pos:pos + 4])
        pos += 4
        raw = payload[pos:pos + length]
        if len(raw) != length:
            raise ValueError("truncated name-list")
        pos += length
        out[name] = [a for a in raw.decode("ascii", "replace").split(",") if a]
    return out


def read_banner_and_kexinit(sock: socket.socket) -> tuple[str, dict[str, list[str]]]:
    banner = b""
    # RFC 4253 lets servers send other lines before the identification string.
    for _ in range(32):
        line = b""
        while not line.endswith(b"\n"):
            ch = _recv_exact(sock, 1)
            line += ch
            if len(line) > 255:
                raise ValueError("banner line too long")
        if line.startswith(b"SSH-"):
            banner = line
            break
    if not banner:
        raise ValueError("no SSH identification string")
    sock.sendall(CLIENT_BANNER)
    (length,) = struct.unpack(">I", _recv_exact(sock, 4))
    if not 5 <= length <= MAX_PACKET:
        raise ValueError(f"implausible packet length {length}")
    packet = _recv_exact(sock, length)
    padding = packet[0]
    payload = packet[1:length - padding]
    return banner.decode("ascii", "replace").strip(), parse_kexinit(payload)


def scan_ssh(hostname: str, port: int = 22, timeout: float | None = None,
             pinned_ip: str | None = None) -> SSHScanResult:
    timeout = timeout or settings.scan_timeout_seconds
    ip = pinned_ip or resolve_and_validate(hostname, port)
    result = SSHScanResult(hostname=hostname, port=port, ip=ip,
                           scanned_at=datetime.now(timezone.utc).isoformat())
    try:
        with socket.create_connection((ip, port), timeout=timeout) as sock:
            sock.settimeout(timeout)
            result.banner, result.algorithms = read_banner_and_kexinit(sock)
    except (OSError, ValueError, struct.error) as exc:
        result.errors.append(str(exc))
    return result


def normalize_ssh(scan: SSHScanResult, asset: dict | None = None) -> list[dict]:
    asset = asset or {}
    if not scan.algorithms:
        return [make_finding(
            asset=asset, category="ssh", component="key-establishment",
            observation="SSH algorithm offer could not be read", algorithm="unknown", purpose="unknown",
            observation_type="unknown", source_type="network",
            cls=pqc.probe_not_checked("The SSH algorithm offer", "; ".join(scan.errors) or "no response"),
            confidence="unknown", rationale="Probe failed.", method="ssh-kexinit",
            scanner_name="hawcrypt-ssh", scanner_version=SSH_SCANNER_VERSION, rule_id="QR-SSH-KEXINIT",
            network_location={"fqdn": scan.hostname, "ip": scan.ip, "port": scan.port, "protocol": "ssh"})]
    base = dict(asset=asset, source_type="network", observation_type="advertised", confidence="confirmed",
                method="ssh-kexinit", scanner_name="hawcrypt-ssh", scanner_version=SSH_SCANNER_VERSION,
                network_location={"fqdn": scan.hostname, "ip": scan.ip, "port": scan.port, "protocol": "ssh"},
                params={"banner": scan.banner})
    out = []
    kinds = [("kex", "key-establishment", "key_establishment", "key exchange"),
             ("hostkey", "host-key", "authentication", "host key"),
             ("cipher_s2c", "symmetric-encryption", "encryption", "cipher"),
             ("mac_s2c", "mac", "MAC", "MAC")]
    for list_name, component, purpose, label in kinds:
        kind = list_name.split("_")[0]
        for name in scan.algorithms.get(list_name, []):
            cls = pqc.classify_ssh(kind, name)
            if kind == "kex" and cls.relevance.endswith("not an algorithm."):
                continue
            out.append(make_finding(
                **base, category="ssh", component=component, purpose=purpose,
                observation=f"Server offers SSH {label} {name}", algorithm=name, cls=cls,
                rationale="Listed in the server's SSH_MSG_KEXINIT; offered, not necessarily negotiated.",
                rule_id=f"QR-SSH-{kind.upper()}"))
    return out
