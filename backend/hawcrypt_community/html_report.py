"""Self-contained HTML report of one endpoint scan.

One file, no scripts, no external requests: inline CSS and an inline SVG logo. Every value that
came from the scanned endpoint (certificate subjects, banners, algorithm names) is HTML-escaped,
because a hostile server controls those strings.
"""

from __future__ import annotations

from datetime import datetime
from html import escape

from . import __version__
from .config import settings
from .brand import DIVIDER, HAWK, HAWK_EYE, LOGO_VIEWBOX, WORD_CRYPT, WORD_HAW

RISK_LABEL = {"critical": "Act now", "high": "Plan replacement", "medium": "Fix old setting", "unknown": "Not determined",
              "low": "Monitor", "none": "Quantum-safe"}
OBS_LABEL = {"negotiated": "Negotiated", "observed": "Observed", "advertised": "Advertised", "unknown": "Not determined",
             "static_inferred": "Inferred", "manually_confirmed": "Confirmed"}

CSS = """
:root{--bg:#060708;--surface:#0f1114;--line:rgba(255,255,255,.09);--text:#f2f4f7;--text2:#a8b0bd;--text3:#8a93a1;
--green:#9af259;--critical:#f0705f;--high:#f08a4c;--medium:#e8b64a;--unknown:#8d94a1;--low:#8fa3c2;--none:#6fcf8f}
@media (prefers-color-scheme:light){:root{--bg:#f5f6f7;--surface:#fff;--line:rgba(17,20,26,.1);--text:#111418;
--text2:#3f4652;--text3:#5f6774;--green:#4d7c0f;--critical:#b9392f;--high:#b45a14;--medium:#8a6508;--unknown:#6b7280;
--low:#4f6585;--none:#2f7d4b}.logo .hawk,.logo .haw{fill:#111418}}
@media print{:root{--bg:#fff;--surface:#fff;--line:#ddd;--text:#111;--text2:#333;--text3:#555;--green:#3f6212}
.logo .hawk,.logo .haw{fill:#111}}
a{color:var(--green)}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,-apple-system,
"Segoe UI",Roboto,sans-serif}main{max-width:1040px;margin:0 auto;padding:40px 24px 64px}
.logo{height:34px;width:auto}.logo .hawk,.logo .haw{fill:#f5f5f5}.logo .eye,.logo .crypt{fill:var(--green)}
.logo .div{stroke:var(--line);stroke-width:1.6}
header{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap}
.tag{border:1px solid var(--line);border-radius:6px;padding:2px 8px;font-size:12px;color:var(--text2)}
h1{font-size:30px;font-weight:600;letter-spacing:-.01em;margin:36px 0 4px}h2{font-size:17px;margin:0 0 14px}
.muted{color:var(--text3)}.sub{color:var(--text2);margin:0}.mono{font-family:ui-monospace,"SFMono-Regular",Menlo,Consolas,monospace}
.card{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:22px;margin-top:16px}
.headline{font-size:18px;line-height:1.45}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-top:16px}
.tile{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:16px}
.tile b{display:block;font-size:28px;font-weight:600;font-variant-numeric:tabular-nums}.tile span{color:var(--text3);font-size:13px}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:8px;vertical-align:1px}
table{width:100%;border-collapse:collapse;font-size:14px}th{text-align:left;font-weight:500;color:var(--text3);
padding:8px 10px;border-bottom:1px solid var(--line)}td{padding:12px 10px;border-bottom:1px solid var(--line);vertical-align:top}
td .alg{font-weight:500}.small{font-size:13px;color:var(--text2)}dl{display:grid;grid-template-columns:180px 1fr;gap:6px 16px;margin:0}
dt{color:var(--text3)}dd{margin:0;word-break:break-word}ul{margin:8px 0 0;padding-left:20px}li{margin:4px 0}
.bar{display:flex;height:10px;border-radius:6px;overflow:hidden;gap:2px;margin-top:14px}
footer{margin-top:28px;font-size:12px;color:var(--text3)}
@media (max-width:640px){dl{grid-template-columns:1fr}table thead{display:none}table,tbody,tr,td{display:block}
tr{border-bottom:1px solid var(--line);padding:8px 0}td{border:0;padding:4px 0}}
"""


def e(value) -> str:
    return escape("" if value is None else str(value), quote=True)


def logo() -> str:
    return (f'<svg class="logo" viewBox="{LOGO_VIEWBOX}" role="img" aria-label="HawCrypt">'
            f'<path class="hawk" fill-rule="evenodd" d="{HAWK}"/><path class="eye" d="{HAWK_EYE}"/>'
            f'<path class="div" d="{DIVIDER}"/><path class="haw" fill-rule="evenodd" d="{WORD_HAW}"/>'
            f'<path class="crypt" fill-rule="evenodd" d="{WORD_CRYPT}"/></svg>')


def risk_bar(risk: dict) -> str:
    total = sum(risk.values()) or 1
    return '<div class="bar" role="img" aria-label="Findings by risk">' + "".join(
        f'<span style="width:{n / total * 100:.2f}%;background:var(--{k})" title="{e(RISK_LABEL[k])}: {n}"></span>'
        for k, n in risk.items() if n) + "</div>"


def next_step() -> str:
    """A plain link for readers who need more than one endpoint. Nothing is loaded or sent."""
    url = settings.pro_url.strip()
    if not url.startswith(("https://", "http://")):
        return ""
    return (f'<section class="card"><h2>Need more than one endpoint?</h2><p class="small">This report covers one '
            f'endpoint. An organisation-wide inventory covers every endpoint, your code, certificates and keys, '
            f'with a prioritised migration plan mapped to your regulator. '
            f'<a href="{escape(url, quote=True)}" rel="noopener noreferrer">See how</a>.</p></section>')


def build(scan: dict) -> str:
    s = scan["summary"]
    when = datetime.fromisoformat(scan["scanned_at"])
    rows = []
    for f in scan["findings"]:
        k = f["quantum_risk"]
        target = f.get("pqc_target") or ("Investigate first" if f["purpose"] == "unknown" and k != "none" else "No change")
        rows.append(
            f'<tr><td><span class="dot" style="background:var(--{k})"></span>{e(RISK_LABEL[k])}'
            f'<div class="small">{e(f["priority"])}</div></td>'
            f'<td><div class="alg mono">{e(f["algorithm"])}</div><div class="small">{e(f["observation"])}</div></td>'
            f'<td>{e(f["purpose"].replace("_", " "))}<div class="small">{e(OBS_LABEL.get(f["observation_type"], f["observation_type"]))}'
            f' · {e(f["confidence"])}</div></td>'
            f'<td>{e(target)}<div class="small">{e(f["recommended_action"])}</div></td></tr>')
    details = scan.get("details") or {}
    facts = [("Target", scan["target"]), ("Address scanned", scan["ip"]), ("Port", scan["port"]),
             ("Protocol", scan["protocol"].upper()), ("Network exposure", scan["exposure"]),
             ("Data sensitivity (as stated)", scan["data_sensitivity"]),
             ("Scanned", when.strftime("%d %B %Y, %H:%M UTC")), ("Duration", f'{scan["duration_seconds"]} s'),
             ("Scanner", scan["scanner_version"]), ("Risk model", scan["risk_model_version"])]
    if details.get("protocols"):
        facts.append(("Protocol versions accepted", ", ".join(details["protocols"])))
    if details.get("hybrid_probe"):
        facts.append(("Hybrid ML-KEM probe", details["hybrid_probe"] + (f' ({details["hybrid_probe_reason"]})'
                                                                       if details.get("hybrid_probe_reason") else "")))
    if details.get("banner"):
        facts.append(("SSH banner", details["banner"]))
    errors = "".join(f"<li>{e(x)}</li>" for x in scan.get("errors") or [])
    targets = "".join(f"<li>{e(t)}</li>" for t in s["migration_targets"]) or "<li>None needed for what was observed.</li>"
    tiles = "".join(f'<div class="tile"><b style="color:var(--{k})">{s["risk"][k]}</b><span>{e(RISK_LABEL[k])}</span></div>'
                    for k in ["critical", "high", "medium", "unknown", "low", "none"])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">
<title>HawCrypt endpoint scan: {e(scan["target"])}:{e(scan["port"])}</title><style>{CSS}</style></head>
<body><main>
<header>{logo()}<span class="tag">Community · endpoint scan</span></header>
<h1 class="mono">{e(scan["target"])}:{e(scan["port"])}</h1>
<p class="sub">{e(scan["protocol"].upper())} endpoint scanned {e(when.strftime("%d %B %Y at %H:%M UTC"))}</p>

<section class="card"><p class="headline">{e(s["headline"])}</p>{risk_bar(s["risk"])}</section>
<div class="grid">{tiles}</div>

<section class="card"><h2>Findings</h2>
<table><thead><tr><th>Risk</th><th>What was found</th><th>Used for</th><th>Replace with</th></tr></thead>
<tbody>{"".join(rows) or '<tr><td colspan="4">No findings: the endpoint could not be read.</td></tr>'}</tbody></table></section>

<section class="card"><h2>NIST post-quantum replacements to plan for</h2><ul>{targets}</ul></section>

<section class="card"><h2>Scan details</h2><dl>{"".join(f"<dt>{e(k)}</dt><dd class='mono'>{e(v)}</dd>" for k, v in facts)}</dl>
{f'<p class="small" style="margin-top:14px">Problems during the scan:</p><ul class="small">{errors}</ul>' if errors else ""}</section>

<section class="card"><h2>How to read this</h2><ul class="small">
<li><b>Act now</b>: key exchange or encryption a future quantum computer could break. Data sent today could be recorded and decrypted later.</li>
<li><b>Plan replacement</b>: signatures or certificates that could be forged once such computers exist.</li>
<li><b>Fix old setting</b>: weak today, regardless of quantum computing.</li>
<li><b>Not determined</b>: a check was skipped or failed. Unknown is never counted as safe.</li>
<li>Negotiated means a real handshake used it; advertised means the server offered it; observed means it was read directly.</li>
</ul></section>

<section class="card"><h2>Limits of this scan</h2><ul class="small">
<li>One endpoint, one port. It is not an inventory of your organisation's cryptography.</li>
<li>It sees what this endpoint offers to a client; it does not see inside the system, its code or its keys.</li>
<li>Priorities assume medium business criticality and the data sensitivity you selected.</li>
<li>Only scan systems you own or are authorised to test.</li>
</ul></section>

{next_step()}
<footer>Generated by HawCrypt Community {e(__version__)} on your own machine. This file was not uploaded anywhere.</footer>
</main></body></html>
"""
