"""Runtime settings, read from environment variables prefixed with HAWCRYPT_."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    # local (default): you run HawCrypt Community on your own machine. The endpoint scan is on,
    # it may reach private addresses on your network, and HTML reports are saved to reports_dir.
    # public: a shared deployment. The scan and saved reports are off; only the questionnaire runs.
    mode: str = field(default_factory=lambda: os.getenv("HAWCRYPT_MODE", "local").strip().lower())
    reports_dir: Path = field(default_factory=lambda: Path(
        os.getenv("HAWCRYPT_REPORTS_DIR", str(Path.home() / "HawCrypt Reports"))).expanduser().resolve())
    scan_timeout_seconds: float = field(default_factory=lambda: float(os.getenv("HAWCRYPT_SCAN_TIMEOUT", "8")))
    # Hosts the API answers to in local mode. Blocks DNS-rebinding pages from talking to it.
    allowed_hosts: list[str] = field(default_factory=lambda: [
        h.strip() for h in os.getenv("HAWCRYPT_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",") if h.strip()])

    # Where the "need more than one endpoint?" link in reports points. A plain link, nothing is sent.
    pro_url: str = field(default_factory=lambda: os.getenv(
        "HAWCRYPT_PRO_URL", "https://github.com/ShoutingSkipper/hawcrypt-community#need-more-than-one-endpoint"))

    @property
    def scan_enabled(self) -> bool:
        return self.mode == "local"

    @property
    def allow_private_targets(self) -> bool:
        return self.mode == "local"


settings = Settings()
