# Architecture

```text
┌──────────────┐  /, /assess, /results, /methodology   ┌──────────────────────────┐
│   Browser    │ ────────────────────────────────────► │ Next.js 15 (frontend/)   │
│ localStorage │                                       │ pages + /api/* rewrite   │
│  (answers)   │ ◄──────────── JSON / PDF ──────────── │                          │
└──────────────┘                                       └────────────┬─────────────┘
                                                                    │ /api/*
                                                       ┌────────────▼─────────────┐
                                                       │ FastAPI (backend/hawcrypt_community)    │
                                                       │ stateless, no storage    │
                                                       └──────────────────────────┘
```

## Backend (`backend/hawcrypt_community`)

| Module | Role |
| --- | --- |
| `methodology.py` | Question bank, answer scale, weights, bands, coverage rules, risk flags, recommendations (methodology 2.0.0) |
| `scoring.py` | Deterministic scoring engine. Pure function of the answers |
| `insights.py` | Dashboard extras derived from the answers: answer distribution, strengths, ordered gaps. Never changes the score |
| `schemas.py` | Request validation: known question ids and answer values only, meaningful N/A reasons, no extra fields |
| `report.py` | PDF report with fpdf2 drawing primitives (no browser or plotting library) |
| `security.py` | Per-client rate limits, body-size limit, security headers |
| `app.py` | Questionnaire routes (`/api/methodology`, `/api/score`, `/api/report`) and, in local mode, `POST /api/scan` and `/api/scan-reports` |
| `endpoint_scan.py` | Runs one TLS or SSH scan and summarises it |
| `scanner/` | HawCrypt TLS and SSH probes, normaliser, target rules (`guard.py`) and process sandbox |
| `pqc.py`, `evidence.py` | Versioned risk model and finding builder: purpose-aware NIST PQC mapping, unknown never counted as safe |
| `html_report.py`, `reports_store.py` | Self-contained HTML report; files in `HAWCRYPT_REPORTS_DIR` addressed by random ids |
| `config.py` | `HAWCRYPT_MODE` (local or public), scan settings, `HAWCRYPT_PRO_URL` |
| `cli.py` | `hawcrypt-community` command: `serve` (the whole app in one process) and `scan` (terminal and CI, with `--fail-on` and `--require-pqc` gates) |

Every request carries the full set of answers. The backend scores them, returns the result or PDF, and
forgets them. Because nothing is stored, there are no identifiers to guess and nothing to delete.

## Frontend (`frontend/src`)

| Path | Role |
| --- | --- |
| `app/page.tsx` | Introduction |
| `app/assess/page.tsx` | Questionnaire, one area per step, answers saved to localStorage as you go |
| `app/results/page.tsx` | Dashboard: score, band scale, coverage, radar, bars, answer distribution, strengths, gaps, recommendations, report download |
| `app/methodology/page.tsx` | How the score is calculated, generated from the API's methodology |
| `app/scan/page.tsx` | Scan one endpoint and see the result |
| `app/reports/page.tsx` | Saved HTML scan reports: open, download, delete |
| `components/Charts.tsx` | Radar, domain bars, answer distribution and band scale, in plain SVG and CSS |
| `lib/` | API client, local answer storage, types |

Charts are hand-built SVG, so there is no charting dependency. Every chart has its numbers printed next
to it and an accessible label.

## Packaging

- **Single process.** `npm run bundle` builds the frontend as a static export (`HAWCRYPT_STATIC_EXPORT=1`)
  and copies it into `backend/hawcrypt_community/web`. FastAPI serves it at `/` with a page CSP, next to
  `/api`. Release wheels and the Docker image contain it; a source checkout does not until you bundle.
- **Docker.** `Dockerfile` (Debian trixie, OpenSSL 3.5 for the hybrid ML-KEM probe, non-root user) and
  `docker-compose.yml`, which publishes port 8100 on `127.0.0.1` only.
- **GitHub Action.** `action.yml` installs the package from the action's own checkout and runs `scan`.
- **Releases.** `.github/workflows/release.yml` builds the wheel and image on a `v*` tag, with SHA-256
  checksums and signed build provenance (GitHub artifact attestations).

## Deployment

Any host that runs a Python ASGI app and a Node.js app works, or the single-process build. Put it behind
one HTTPS origin, or set `HAWCRYPT_API_ORIGIN` on the development frontend. There is nothing to migrate
or back up.
