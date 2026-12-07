<div align="center">

# QuantumReady Community

**A free, open-source self-assessment of your organisation's readiness for post-quantum cryptography.**

Twenty-five questions across five areas. A deterministic score, a maturity band, a dashboard with
charts, and a PDF report to share with management. No account, and nothing stored on the server.

[![CI](https://github.com/ShoutingSkipper/quantumready-community/actions/workflows/ci.yml/badge.svg)](https://github.com/ShoutingSkipper/quantumready-community/actions/workflows/ci.yml)
![License](https://img.shields.io/badge/license-Apache--2.0-4d7c0f)
![Python](https://img.shields.io/badge/python-3.11+-0b0d10)
![Next.js](https://img.shields.io/badge/Next.js-15-0b0d10)

[Quick start](#quick-start) · [Methodology](docs/METHODOLOGY.md) · [Architecture](docs/ARCHITECTURE.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md)

<br />

<img src="docs/screenshots/results.jpg" alt="Results dashboard with readiness score, maturity band, radar chart and domain scores" width="100%" />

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

## Quick start

Requires Python 3.11+ and Node.js 20+.

```bash
git clone https://github.com/ShoutingSkipper/quantumready-community.git
cd quantumready-community

# Backend: http://127.0.0.1:8000
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
uvicorn qrc.app:app --port 8000

# Frontend: http://localhost:3000 (second terminal)
cd frontend
npm ci
npm run dev
```

Open <http://localhost:3000>. The frontend proxies `/api/*` to the backend; set `QRC_API_ORIGIN` if the
backend runs elsewhere. All settings are in [`.env.example`](.env.example); none are secrets.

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

- No account, no cookies, no analytics.
- Answers are kept in your browser (localStorage) so you can resume. Clear them from the questionnaire page.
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
                                                └─ POST /api/report   → PDF
```

No database, no background jobs, no external services. See **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

## Need more than a self-assessment?

The questionnaire measures how prepared an organisation is to change its cryptography. Deciding what
has to change also needs a technical inventory of the cryptography actually in use: certificates,
protocols, libraries and keys. That is outside the scope of this project.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities privately as described in
[SECURITY.md](SECURITY.md).

## License

[Apache License 2.0](LICENSE). Bundled IBM Plex fonts are under the SIL Open Font License 1.1
([NOTICE](NOTICE)). Dependency licences are listed in [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md).

## Disclaimer

Provided "as is", without warranty of any kind. The assessment and its report are based solely on
answers supplied by the user and are not verified. They are not legal, regulatory or security advice,
not a certification, and not evidence of compliance with any standard. Maturity bands are QuantumReady
levels, not NIST categories.
