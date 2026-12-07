# Origin of this project

HawCrypt Community was extracted from the HawCrypt product. Only the organisational
self-assessment was taken.

## Taken unchanged

- Assessment methodology 2.0.0: the 25 questions, five areas and their weights, the answer scale, the
  maturity bands, the coverage rules, the risk-flag rules and the per-area recommendations
  (`backend/hawcrypt_community/methodology.py`).
- The scoring engine (`backend/hawcrypt_community/scoring.py`).
- The rule that "Not applicable" needs a written justification of at least 10 characters.

At extraction, 5,000 random answer sets scored identically in both implementations.

## Written for this project

- A stateless API: no database, accounts, sessions or stored identifiers.
- Stricter "Not applicable" validation: the reason must also contain at least two words.
- The dashboard, charts and PDF report.
- Dashboard extras that do not change the score: answer distribution, strengths, ordered gaps
  (`backend/hawcrypt_community/insights.py`).

## Not taken

Everything technical: see [REMOVED.md](REMOVED.md).
