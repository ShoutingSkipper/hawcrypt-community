<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.svg" />
  <img src="docs/logo-light.svg" alt="HawCrypt" width="320" />
</picture>

# HawCrypt Community

**Free, open-source post-quantum readiness: a self-assessment for your organisation and a scan of one endpoint.**

Twenty-five questions across five areas. A deterministic score, a maturity band, a dashboard with
charts, and a PDF report to share with management. Then scan one website, API, device or network
service for the cryptography it actually uses, with an HTML report saved on your own machine.

[![CI](https://github.com/ShoutingSkipper/hawcrypt-community/actions/workflows/ci.yml/badge.svg)](https://github.com/ShoutingSkipper/hawcrypt-community/actions/workflows/ci.yml)
![License](https://img.shields.io/badge/license-Apache--2.0-4d7c0f)
![Python](https://img.shields.io/badge/python-3.11+-0b0d10)
![Next.js](https://img.shields.io/badge/Next.js-15-0b0d10)

[Quick start](#quick-start) · [Methodology](docs/METHODOLOGY.md) · [Architecture](docs/ARCHITECTURE.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md)

<br />

<img src="docs/screenshots/results.png" alt="Results dashboard with readiness score, maturity band, radar chart and domain scores" width="100%" />

</div>

> [!IMPORTANT]
> This is a **self-assessment of organisational readiness**. The score reflects your own answers. It is
> not a technical cryptographic inventory, a vulnerability assessment, a certification or a compliance
> attestation, and it does not show that any system is quantum-safe.

## Why

Quantum computers large enough to break today's public-key cryptography (RSA, elliptic curves,
Diffie-Hellman) do not exist yet, but data encrypted today can be recorded now and decrypted later.
NIST published the replacement standards in 2024 (FIPS 203, 204 and 205). Moving to them takes years
and starts with knowing how prepared the organisation is: who owns the work, what is known about the
cryptography in use, which data must stay secret for long, and whether systems can change algorithms.

This tool asks those questions in a consistent, repeatable way.

## What you get

- **The questionnaire**: 25 questions in five weighted areas. "Unknown" is a valid answer; "Not applicable" needs a reason.
- **A deterministic score** from 0 to 100 and a maturity band: Initial, Developing, Intermediate, Advanced or Mature.
- **A dashboard**: score, band, coverage, a radar chart and bar chart of the five areas, how questions were answered, strengths, gaps and priority recommendations.
- **A PDF report** with the same content, the scoring method and a disclaimer, ready for a leadership meeting.
- **An honest incomplete state**: below the coverage threshold, no band is shown.
- **A single-endpoint scan** (run locally): one host and one port, TLS or SSH. HawCrypt's own probes read
  protocol versions, the negotiated key exchange, a hybrid ML-KEM (`X25519MLKEM768`) probe, the
  certificate chain and handshake signature, or the SSH algorithm offer. Every item is mapped to its NIST
  post-quantum replacement (FIPS 203 ML-KEM, FIPS 204 ML-DSA, FIPS 205 SLH-DSA) by purpose.
- **HTML scan reports on your disk**: each scan is saved as one self-contained HTML file (no scripts, no
  external requests) in `~/HawCrypt Reports`, listed on the app's Reports page.

<table>
<tr>
<td width="50%"><img src="docs/screenshots/scan.png" alt="Endpoint scan result with risk summary and findings" /></td>
<td width="50%"><img src="docs/screenshots/scan-report.png" alt="Saved HTML scan report for github.com:443" /></td>
</tr>
<tr>
<td width="50%"><img src="docs/screenshots/assess.png" alt="Questionnaire with one area per step" /></td>
<td width="50%"><img src="docs/screenshots/reports.png" alt="Saved scan reports on this computer" /></td>
</tr>
</table>

### The endpoint scan

| You want to check | Enter | Port | Probe |
| --- | --- | --- | --- |
| A website or domain | `example.com` | 443 | TLS |
| An API | `api.example.com` | 443 | TLS |
| A server, router or appliance | `192.168.1.10` | 22 | SSH |
| Another network service | `mail.example.com` | 993, 636, 8443… | TLS |

One host and one port per scan, by design: no ranges, lists or crawling. Only scan systems you own or are
authorised to test; the app asks you to confirm each time.

## Quick start

### One command, with Docker

```bash
git clone https://github.com/ShoutingSkipper/hawcrypt-community.git
cd hawcrypt-community
docker compose up
```

Open <http://localhost:8100>. Scan reports land in `./reports`. The port is published on `127.0.0.1` only,
so nobody else on your network can use the scanner.

### One command, with Python

Install a release package (it contains the web interface), then start it:

```bash
pipx install ./hawcrypt_community-<version>-py3-none-any.whl   # from the Releases page
hawcrypt-community                                              # opens http://127.0.0.1:8100
```

### From source, for development

Requires Python 3.11+ and Node.js 20+.

```bash
# Backend: http://127.0.0.1:8000
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scriptsctivate
pip install -e ".[dev]"
uvicorn hawcrypt_community.app:app --port 8000

# Frontend: http://localhost:3000 (second terminal)
cd frontend
npm ci
npm run dev
```

The development frontend proxies `/api/*` to the backend; set `HAWCRYPT_API_ORIGIN` if it runs elsewhere.
To build the single-process app yourself, run `npm run bundle` in `frontend` (it copies the web interface into
the Python package) and then `hawcrypt-community`. All settings are in [`.env.example`](.env.example); none are
secrets.

## Scan from the terminal

```bash
hawcrypt-community scan example.com --authorised
hawcrypt-community scan 192.168.1.10:22 --authorised --html router.html
hawcrypt-community scan api.example.com:8443 --authorised --fail-on high --require-pqc
```

| Option | What it does |
| --- | --- |
| `--authorised` | Confirms you own or may test the endpoint. Required, like the checkbox in the app. |
| `--html FILE`, `--json FILE`, `--markdown FILE` | Write the report in that format. |
| `--save` | Also save the HTML report to your HawCrypt Reports folder. |
| `--fail-on critical\|high\|medium` | Exit 1 if any finding is at that risk or worse. |
| `--require-pqc` | Exit 1 unless the endpoint offers hybrid ML-KEM key exchange. |

Exit codes: `0` passed, `1` a policy failed, `2` the endpoint could not be scanned.

## Check an endpoint in CI

The repository is also a GitHub Action. It scans one endpoint, writes the HTML report and a job summary,
and fails the job when your policy is broken, so a release that loses post-quantum support is caught.

```yaml
- uses: ShoutingSkipper/hawcrypt-community@v1
  with:
    target: api.example.com
    authorised: "true"        # you own or may test this endpoint
    fail-on: critical         # or high, medium, none
    require-pqc: "true"
- uses: actions/upload-artifact@v4
  if: always()
  with:
    name: hawcrypt-report
    path: hawcrypt-report.html
```

Outputs: `quantum-vulnerable` (count) and `pqc-key-exchange` (`true` or `false`).

### Tests

```bash
cd backend && pytest -q
cd frontend && npm run lint && npx tsc --noEmit && npm run build
```

## How the score works

| Answer | Value |
| --- | --- |
| Implemented and evidenced | 100 |
| Documented or substantially implemented | 75 |
| Partially implemented | 50 |
| Informal or minimally implemented | 25 |
| Not implemented | 0 |
| Unknown or not sure | counts as unanswered |
| Not applicable | left out, only with a written reason |

| Area | Weight |
| --- | --- |
| Cryptographic visibility | 25% |
| Infrastructure readiness | 25% |
| Application and dependency readiness | 20% |
| Data sensitivity and retention | 15% |
| Governance and migration preparedness | 15% |

Area score = average of its answered questions. Overall score = weighted average of the area scores.
A score and band are shown only when at least **80%** of questions are answered overall and at least
**50%** in every area.

| Score | Band |
| --- | --- |
| 0–20 | Initial |
| above 20–40 | Developing |
| above 40–60 | Intermediate |
| above 60–80 | Advanced |
| above 80–100 | Mature |

Full details, including how gaps are raised: **[docs/METHODOLOGY.md](docs/METHODOLOGY.md)**.

## Privacy

- No account, no cookies, no analytics, no telemetry. The app and the command line never contact
  HawCrypt; the only outbound connections are the scans you start.
- Answers are kept in your browser (localStorage) so you can resume. Clear them from the questionnaire page.
- Scan reports are written only to your own disk (`HAWCRYPT_REPORTS_DIR`) and never uploaded. Delete them
  from the Reports page.
- The server receives answers only to score them or build the PDF, and keeps nothing. There is no
  assessment identifier, so nobody can fetch someone else's results.
- An optional organisation name is printed on the PDF cover and not stored.
- Like any web server, the hosting platform may keep standard access logs (IP address, time, path).
  Answers are sent in request bodies, which are not logged.

## Architecture

```text
browser ──► Next.js (UI, proxies /api/*) ──► FastAPI (stateless)
  └─ answers in localStorage                    ├─ GET  /api/methodology
                                                ├─ POST /api/score    → score, charts data
                                                ├─ POST /api/report   → PDF
                                                └─ POST /api/scan     → one endpoint (local mode)
                                                     └─ HTML report → ~/HawCrypt Reports
```

No database, no background jobs, no external services. The scan uses Python's TLS stack and, when
installed, OpenSSL 3.5+ for the hybrid ML-KEM probe. See **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

## Local mode and public deployments

`HAWCRYPT_MODE=local` (the default) is for running HawCrypt Community on your own machine: the endpoint
scan is on, it may reach private addresses on your network, and reports are saved to your disk. The API
then answers only to local host names and refuses cross-site browser requests, so a website you visit
cannot use it to scan your network.

`HAWCRYPT_MODE=public` is for a shared deployment: the scan and saved reports are switched off and only the
questionnaire runs.

## Need more than one endpoint?

The questionnaire measures how prepared an organisation is to change its cryptography, and the scan shows
one endpoint. A migration plan needs an inventory of all the cryptography in use across systems, code,
certificates, keys and suppliers.

That is what HawCrypt Pro does, usually delivered as a fixed-price PQC readiness assessment: every
endpoint in scope, source code, certificate and key stores, cloud key services, a prioritised migration
plan, and a mapping to what your regulator expects. Reports link here with a plain link; nothing is sent.
Set `HAWCRYPT_PRO_URL` to change or remove the link (an empty value removes it).

Community stays free and complete for what it does. It will not get batch scanning, code scanning,
history or multi-user features; those are the paid edition.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities privately as described in
[SECURITY.md](SECURITY.md).

## License

[Apache License 2.0](LICENSE).  Dependency licences are listed in [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md).

## Disclaimer

Provided "as is", without warranty of any kind. The assessment and its report are based solely on
answers supplied by the user and are not verified. They are not legal, regulatory or security advice,
not a certification, and not evidence of compliance with any standard. Maturity bands are HawCrypt
levels, not NIST categories.
