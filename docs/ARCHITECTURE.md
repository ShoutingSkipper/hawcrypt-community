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
| `app.py` | Four routes: `GET /api/health`, `GET /api/methodology`, `POST /api/score`, `POST /api/report` |

Every request carries the full set of answers. The backend scores them, returns the result or PDF, and
forgets them. Because nothing is stored, there are no identifiers to guess and nothing to delete.

## Frontend (`frontend/src`)

| Path | Role |
| --- | --- |
| `app/page.tsx` | Introduction |
| `app/assess/page.tsx` | Questionnaire, one area per step, answers saved to localStorage as you go |
| `app/results/page.tsx` | Dashboard: score, band scale, coverage, radar, bars, answer distribution, strengths, gaps, recommendations, report download |
| `app/methodology/page.tsx` | How the score is calculated, generated from the API's methodology |
| `components/Charts.tsx` | Radar, domain bars, answer distribution and band scale, in plain SVG and CSS |
| `lib/` | API client, local answer storage, types |

Charts are hand-built SVG, so there is no charting dependency. Every chart has its numbers printed next
to it and an accessible label.

## Deployment

Any host that runs a Python ASGI app and a Node.js app works. Put both behind one HTTPS origin, or set
`HAWCRYPT_API_ORIGIN` on the frontend. There is nothing to migrate or back up.
