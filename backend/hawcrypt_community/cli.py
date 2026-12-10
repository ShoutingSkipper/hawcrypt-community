"""Command line for HawCrypt Community.

    hawcrypt-community                      start the app on http://127.0.0.1:8100 and open it
    hawcrypt-community serve [--port N]     same, with options
    hawcrypt-community scan HOST[:PORT]     scan one endpoint from the terminal or a CI job

`scan` exit codes: 0 passed, 1 a --fail-on or --require-pqc policy failed, 2 the endpoint could
not be scanned (refused target, unreachable, bad arguments).
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import sys
import threading
import webbrowser
from pathlib import Path

from . import __version__

RISK_ORDER = ["critical", "high", "medium", "unknown", "low", "none"]
FAIL_LEVELS = ["critical", "high", "medium", "none"]  # "none" disables the risk gate
LABEL = {"critical": "Act now", "high": "Plan replacement", "medium": "Fix old setting",
         "unknown": "Not determined", "low": "Monitor", "none": "Quantum-safe"}
AUTH_NOTE = ("Only scan systems you own or are authorised to test. Pass --authorised to confirm, "
             "as the app's checkbox does.")


def split_target(value: str, port: int | None) -> tuple[str, int | None]:
    """example.com, example.com:8443, 192.0.2.1:22, [2001:db8::1]:443 or a bare IPv6 address."""
    value = value.strip()
    if value.startswith("[") and "]" in value:
        host, _, rest = value[1:].partition("]")
        if rest.startswith(":") and rest[1:].isdigit():
            return host, port or int(rest[1:])
        return host, port
    try:
        ipaddress.ip_address(value)
        return value, port  # bare IPv6 (or IPv4) without a port
    except ValueError:
        pass
    host, sep, tail = value.rpartition(":")
    if sep and tail.isdigit() and ":" not in host:
        return host, port or int(tail)
    return value, port


def describe(f: dict) -> str:
    if f["category"] == "pqc-probe":
        return f["observation"]
    return f"{f['algorithm']} ({f['component']})"


def failed_policy(scan: dict, fail_on: str, require_pqc: bool) -> list[str]:
    reasons = []
    risk = scan["summary"]["risk"]
    if fail_on != "none":
        worst = RISK_ORDER[: RISK_ORDER.index(fail_on) + 1]
        hits = {r: risk[r] for r in worst if risk.get(r)}
        if hits:
            reasons.append("findings at or above '" + fail_on + "': "
                           + ", ".join(f"{n} {LABEL[r].lower()}" for r, n in hits.items()))
    if require_pqc and not scan["summary"]["pqc_key_exchange"]:
        reasons.append("no post-quantum key exchange was negotiated or advertised")
    return reasons


def markdown(scan: dict, reasons: list[str]) -> str:
    s = scan["summary"]
    lines = [f"### HawCrypt endpoint scan: `{scan['target']}:{scan['port']}`", "",
             s["headline"], "",
             "| Risk | Count |", "| --- | --- |"]
    lines += [f"| {LABEL[r]} | {s['risk'][r]} |" for r in RISK_ORDER if s["risk"][r]]
    lines += ["", f"Post-quantum key exchange: **{'yes' if s['pqc_key_exchange'] else 'no'}**", ""]
    if scan["findings"]:
        lines += ["| Risk | What was found | Replace with |", "| --- | --- | --- |"]
        for f in scan["findings"]:
            what = describe(f).replace("|", "/")
            lines.append(f"| {LABEL[f['quantum_risk']]} | {what} | {f.get('pqc_target') or '-'} |")
    lines += ["", ("**Policy failed:** " + "; ".join(reasons)) if reasons else "Policy passed."]
    return "\n".join(lines) + "\n"


def cmd_scan(args: argparse.Namespace) -> int:
    from . import html_report, reports_store
    from .endpoint_scan import guess_protocol, run_scan
    from .scanner.guard import TargetRejected

    if not args.authorised:
        print(AUTH_NOTE, file=sys.stderr)
        return 2
    host, port = split_target(args.target, args.port)
    port = port or (22 if args.protocol == "ssh" else 443)
    try:
        scan = run_scan(host, port, args.protocol or guess_protocol(port), args.sensitivity)
    except TargetRejected as exc:
        print(f"Refused: {exc}", file=sys.stderr)
        return 2
    scan["authorisation"] = "The user confirmed on the command line that they own or are authorised to test this endpoint."
    html = html_report.build(scan)
    reasons = failed_policy(scan, args.fail_on, args.require_pqc)

    if args.html:
        Path(args.html).write_text(html, encoding="utf-8")
    if args.json:
        Path(args.json).write_text(json.dumps(scan, indent=2, default=str), encoding="utf-8")
    if args.markdown:
        Path(args.markdown).write_text(markdown(scan, reasons), encoding="utf-8")
    saved = None
    if args.save:
        saved = reports_store.save(html, scan)

    s = scan["summary"]
    print(f"{scan['target']}:{scan['port']} ({scan['protocol'].upper()}, {scan['ip']}) "
          f"in {scan['duration_seconds']} s")
    print(s["headline"])
    for r in RISK_ORDER:
        if s["risk"][r]:
            print(f"  {LABEL[r]:<17} {s['risk'][r]}")
    for f in scan["findings"]:
        target = f" -> {f['pqc_target']}" if f.get("pqc_target") else ""
        print(f"  [{LABEL[f['quantum_risk']]}] {describe(f)}{target}")
    for e in scan["errors"]:
        print(f"  note: {e}")
    if saved:
        from .config import settings
        print(f"Report saved to {settings.reports_dir / (saved + '.html')}")
    if args.html:
        print(f"HTML report written to {args.html}")
    if not scan["reached"]:
        print("The endpoint could not be read.", file=sys.stderr)
        return 2
    if reasons:
        print("Policy failed: " + "; ".join(reasons), file=sys.stderr)
        return 1
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    from .app import app, web_dir

    if args.host not in {"127.0.0.1", "localhost", "::1"}:
        print(f"Listening on {args.host}. The scanner answers only to the host names in "
              "HAWCRYPT_ALLOWED_HOSTS; do not expose this port to other people.", file=sys.stderr)
    url = f"http://127.0.0.1:{args.port}/"
    if web_dir() is None:
        print("The web interface is not bundled in this install; only the API runs. "
              "Use a release package or Docker image for the full app.", file=sys.stderr)
        url += "api/docs"
    print(f"HawCrypt Community {__version__} on {url}  (Ctrl+C to stop)")
    if not args.no_browser:
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="hawcrypt-community", description="HawCrypt Community: post-quantum readiness")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command")

    s = sub.add_parser("serve", help="start the app in your browser")
    s.add_argument("--port", type=int, default=8100)
    s.add_argument("--host", default="127.0.0.1", help="interface to listen on (default 127.0.0.1)")
    s.add_argument("--no-browser", action="store_true", help="do not open a browser window")
    s.set_defaults(func=cmd_serve)

    c = sub.add_parser("scan", help="scan one endpoint (TLS or SSH)",
                       description="Scan one host and one port. " + AUTH_NOTE)
    c.add_argument("target", help="host name or IP address, optionally with :port")
    c.add_argument("--port", type=int, help="port (default 443, or 22 for --protocol ssh)")
    c.add_argument("--protocol", choices=["tls", "ssh"], help="default: ssh on ports 22 and 2222, otherwise tls")
    c.add_argument("--sensitivity", choices=["low", "medium", "high"], default="medium",
                   help="sensitivity of the data this endpoint handles (affects priorities)")
    c.add_argument("--authorised", "--authorized", action="store_true",
                   help="confirm you own or are authorised to test this endpoint")
    c.add_argument("--html", metavar="FILE", help="write the HTML report to FILE")
    c.add_argument("--json", metavar="FILE", help="write the full result as JSON to FILE")
    c.add_argument("--markdown", metavar="FILE", help="write a Markdown summary to FILE (for CI job summaries)")
    c.add_argument("--save", action="store_true", help="also save the report to your HawCrypt Reports folder")
    c.add_argument("--fail-on", choices=FAIL_LEVELS, default="none",
                   help="exit 1 if any finding is at this risk or worse (critical, high, medium); default none")
    c.add_argument("--require-pqc", action="store_true",
                   help="exit 1 unless the endpoint offers post-quantum (hybrid ML-KEM) key exchange")
    c.set_defaults(func=cmd_scan)
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if not getattr(args, "func", None):
        args = parser().parse_args(["serve", *(argv or [])])
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
