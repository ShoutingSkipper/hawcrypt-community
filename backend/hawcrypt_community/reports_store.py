"""Saved endpoint-scan reports, kept as files on the user's own machine (local mode only).

Each scan writes `<id>.html` (the report) and `<id>.json` (a small summary for the list). The id is
128 random bits in hex; only ids of exactly that form are ever turned into a path, so a request can
never read or delete anything outside the reports folder.
"""

from __future__ import annotations

import json
import re
import secrets
from pathlib import Path

from .config import settings

ID = re.compile(r"^[0-9a-f]{32}$")


def folder() -> Path:
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    return settings.reports_dir


def _path(report_id: str, suffix: str) -> Path | None:
    if not ID.fullmatch(report_id or ""):
        return None
    p = folder() / f"{report_id}{suffix}"
    return p if p.parent == folder() else None


def save(html: str, scan: dict) -> str:
    rid = secrets.token_hex(16)
    (folder() / f"{rid}.html").write_text(html, encoding="utf-8")
    meta = {"id": rid, "target": scan["target"], "port": scan["port"], "protocol": scan["protocol"],
            "scanned_at": scan["scanned_at"], "summary": {k: scan["summary"][k] for k in
                                                          ("total", "risk", "quantum_vulnerable", "pqc_key_exchange", "headline")}}
    (folder() / f"{rid}.json").write_text(json.dumps(meta), encoding="utf-8")
    return rid


def list_reports() -> list[dict]:
    out = []
    for p in folder().glob("*.json"):
        if not ID.fullmatch(p.stem):
            continue
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return sorted(out, key=lambda m: m.get("scanned_at", ""), reverse=True)


def read(report_id: str) -> str | None:
    p = _path(report_id, ".html")
    return p.read_text(encoding="utf-8") if p and p.exists() else None


def delete(report_id: str) -> bool:
    found = False
    for suffix in (".html", ".json"):
        p = _path(report_id, suffix)
        if p and p.exists():
            p.unlink()
            found = True
    return found
