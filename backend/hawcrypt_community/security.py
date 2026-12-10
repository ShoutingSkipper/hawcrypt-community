"""Rate limiting, request size limits and security headers for the public API."""

from __future__ import annotations

import os
import threading
import time
from collections import defaultdict, deque

from urllib.parse import urlparse

from fastapi import HTTPException, Request

from .config import settings
from fastapi.responses import JSONResponse

MAX_BODY_BYTES = 64 * 1024  # 25 answers with justifications fit in a few kilobytes
TRUST_PROXY = os.getenv("HAWCRYPT_TRUST_PROXY", "0") == "1"

HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), interest-cohort=()",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Cache-Control": "no-store",
}
API_CSP = "default-src 'none'; frame-ancestors 'none'"
# The bundled web interface (Next.js static export) needs its own scripts, styles and fonts.
WEB_CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
           "img-src 'self' data: blob:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; "
           "base-uri 'self'; form-action 'self'; object-src 'none'")


def client_ip(request: Request) -> str:
    """The caller's address. X-Forwarded-For is trusted only behind a proxy you control
    (HAWCRYPT_TRUST_PROXY=1); otherwise anyone could pick their own rate-limit bucket."""
    if TRUST_PROXY:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class RateLimiter:
    """Sliding-window limit per client address, in memory.

    Enough for one process. Behind several processes or hosts, put a shared limiter (reverse
    proxy or Redis) in front instead.
    """

    def __init__(self, limit: int, window_seconds: float):
        self.limit, self.window = limit, window_seconds
        self.hits: dict[str, deque] = defaultdict(deque)
        self.lock = threading.Lock()

    def check(self, request: Request) -> None:
        key, now = client_ip(request), time.monotonic()
        with self.lock:
            q = self.hits[key]
            while q and now - q[0] > self.window:
                q.popleft()
            if len(q) >= self.limit:
                retry = int(self.window - (now - q[0])) + 1
                raise HTTPException(429, "Too many requests. Try again shortly.",
                                    headers={"Retry-After": str(retry)})
            q.append(now)
            if len(self.hits) > 50_000:  # forget idle clients so memory stays bounded
                for k in [k for k, v in self.hits.items() if not v or now - v[-1] > self.window]:
                    del self.hits[k]


async def security_headers(request: Request, call_next):
    length = request.headers.get("content-length")
    if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
        return JSONResponse({"error": {"message": "Request too large"}}, status_code=413)
    response = await call_next(request)
    for k, v in HEADERS.items():
        response.headers.setdefault(k, v)
    path = request.url.path
    if not path.startswith("/api/"):
        response.headers.setdefault("Content-Security-Policy", WEB_CSP)
        if not path.startswith("/_next/"):
            response.headers["Cache-Control"] = "no-cache"
        else:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    elif not path.startswith("/api/docs"):
        response.headers.setdefault("Content-Security-Policy", API_CSP)
    return response


def _host_only(value: str) -> str:
    value = value.strip().lower()
    if value.startswith("["):
        return value[: value.index("]") + 1] if "]" in value else value
    return value.split(":")[0]


def local_only(request: Request) -> None:
    """Gate for the endpoint scan and saved reports.

    - Off unless HAWCRYPT_MODE=local.
    - The Host header must be a local name (HAWCRYPT_ALLOWED_HOSTS), which defeats DNS-rebinding pages.
    - A browser request must come from a local origin, so a website you visit cannot make your
      machine scan your network (cross-site request forgery against a local service).
    """
    if not settings.scan_enabled:
        raise HTTPException(404, "The endpoint scan is only available when HawCrypt Community runs locally")
    allowed = {_host_only(h) for h in settings.allowed_hosts}
    if _host_only(request.headers.get("host", "")) not in allowed:
        raise HTTPException(403, "Requests must be addressed to a local host name")
    origin = request.headers.get("origin") or request.headers.get("referer")
    if origin and _host_only(urlparse(origin).netloc) not in allowed:
        raise HTTPException(403, "Cross-site requests to the local scanner are refused")
