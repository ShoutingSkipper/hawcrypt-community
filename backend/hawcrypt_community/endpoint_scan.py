"""Scan one endpoint with HawCrypt's TLS or SSH probe and summarise the result.

One host and one port per scan, by design. The probes are HawCrypt's own: protocol versions,
negotiated key exchange, a hybrid ML-KEM probe, the certificate chain and handshake signature
for TLS; the algorithm offer (SSH_MSG_KEXINIT) for SSH. Every finding goes through the same
versioned risk model, which maps it to a NIST post-quantum replacement when the purpose is known.
"""

from __future__ import annotations

import ipaddress
from collections import Counter
from datetime import datetime, timezone

from . import pqc
from .scanner.guard import TargetRejected, parse_host, resolve_and_validate
from .scanner.normalize import normalize
from .scanner.ssh import normalize_ssh, scan_ssh
from .scanner.tls import scan_endpoint

RISK_ORDER = ["critical", "high", "medium", "unknown", "low", "none"]
SSH_PORTS = {22, 2222}


def guess_protocol(port: int) -> str:
    return "ssh" if port in SSH_PORTS else "tls"


def run_scan(target: str, port: int, protocol: str | None = None, sensitivity: str = "medium") -> dict:
    """Scan exactly one endpoint. Raises TargetRejected for a target that may not be scanned."""
    protocol = protocol or guess_protocol(port)
    if protocol not in {"tls", "ssh"}:
        raise TargetRejected("Protocol must be tls or ssh")
    host = parse_host(target)
    ip = resolve_and_validate(host, port)
    exposure = "external" if ipaddress.ip_address(ip).is_global else "internal"
    asset = {"criticality": "medium", "exposure": exposure, "data_sensitivity": sensitivity}
    started = datetime.now(timezone.utc)
    if protocol == "ssh":
        raw = scan_ssh(host, port, pinned_ip=ip)
        findings = normalize_ssh(raw, asset)
        reached = bool(raw.algorithms)
        details = {"banner": raw.banner}
    else:
        raw = scan_endpoint(host, port, pinned_ip=ip)
        findings = normalize(raw, asset)
        reached = any(raw.protocols.values())
        details = {"protocols": [k for k, v in raw.protocols.items() if v],
                   "hybrid_probe": raw.pqc_hybrid, "hybrid_probe_reason": raw.pqc_hybrid_reason,
                   "tools": raw.tools}
    findings.sort(key=lambda f: (RISK_ORDER.index(f["quantum_risk"]), f["priority"], f["category"]))
    return {
        "target": host, "ip": ip, "port": port, "protocol": protocol, "exposure": exposure,
        "data_sensitivity": sensitivity, "scanned_at": started.isoformat(timespec="seconds"),
        "duration_seconds": round((datetime.now(timezone.utc) - started).total_seconds(), 1),
        "reached": reached, "errors": list(raw.errors), "details": details,
        "risk_model_version": pqc.RISK_MODEL_VERSION, "scanner_version": raw.scanner_version,
        "summary": summarise(findings), "findings": findings,
    }


def summarise(findings: list[dict]) -> dict:
    risk = Counter(f["quantum_risk"] for f in findings)
    kex = [f for f in findings if f["component"] == "key-establishment"]
    pqc_kex = [f for f in kex if f["quantum_risk"] == "none" and f["observation_type"] in {"negotiated", "advertised"}]
    vulnerable = risk["critical"] + risk["high"]
    if not findings:
        headline = "Nothing could be read from this endpoint."
    elif pqc_kex and not vulnerable:
        headline = "This endpoint already uses post-quantum key exchange and no quantum-vulnerable cryptography was found."
    elif pqc_kex:
        headline = (f"This endpoint supports post-quantum key exchange, but {vulnerable} item(s) still rely on "
                    "quantum-vulnerable cryptography.")
    elif vulnerable:
        headline = f"{vulnerable} item(s) on this endpoint rely on cryptography a quantum computer could break."
    else:
        headline = "No quantum-vulnerable cryptography was found; some items could not be determined."
    targets = sorted({f["pqc_target"] for f in findings if f.get("pqc_target")})
    return {"total": len(findings), "risk": {r: risk.get(r, 0) for r in RISK_ORDER},
            "quantum_vulnerable": vulnerable, "pqc_key_exchange": bool(pqc_kex), "headline": headline,
            "migration_targets": targets}
