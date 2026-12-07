# Assessment methodology 2.0.0

The same answers always produce the same result. The rules below are implemented in
`backend/hawcrypt_community/scoring.py` and `backend/hawcrypt_community/methodology.py` and pinned by `backend/tests/test_scoring.py`.

## What the score measures

Self-reported organisational preparedness for migrating to post-quantum cryptography. It is not a
technical cryptographic inventory, a vulnerability assessment, a certification, a compliance attestation
or proof that an organisation is quantum-safe.

## Areas and weights

| ID | Area | Weight | Questions |
| --- | --- | --- | --- |
| CV | Cryptographic visibility | 25% | CV01–CV05 |
| IR | Infrastructure readiness | 25% | IR01–IR05 |
| AR | Application and dependency readiness | 20% | AR01–AR05 |
| DR | Data sensitivity and retention | 15% | DR01–DR05 |
| GM | Governance and migration preparedness | 15% | GM01–GM05 |

Every question has weight 1 within its area. The full question text is on the app's Methodology page
and in `backend/hawcrypt_community/methodology.py`.

## Answers

| Answer | Value | Effect |
| --- | --- | --- |
| Implemented and evidenced | 100 | scored |
| Documented or substantially implemented | 75 | scored |
| Partially implemented | 50 | scored |
| Informal or minimally implemented | 25 | scored |
| Not implemented | 0 | scored |
| Unknown or not sure | none | counts as unanswered: lowers coverage, never the score |
| Not applicable | none | removes the question from the area's denominator, only with a reason |

A "Not applicable" reason must be at least 10 characters and contain at least two words. The API
refuses N/A answers without one; the app treats them as unanswered until the reason is long enough.

## Calculation

```text
area score    = Σ(value × question weight) / Σ(question weight)   over answered, applicable questions
overall score = Σ(area score × area weight) / Σ(area weight)      over areas that have a score
```

An area with no applicable questions (everything marked N/A) passes its weight to the other areas.
Scores are rounded to one decimal.

## Coverage

```text
coverage = answered questions / applicable questions
```

A score and maturity band are shown only when coverage is at least **80% overall** and at least **50% in
every area**. Otherwise the assessment is shown as incomplete, with no band. Confidence is reported as
high (coverage ≥ 95%), medium (≥ 80%) or low.

## Maturity bands

| Score | Band |
| --- | --- |
| 0 to 20 | Initial |
| above 20 to 40 | Developing |
| above 40 to 60 | Intermediate |
| above 60 to 80 | Advanced |
| above 80 to 100 | Mature |

Bands are HawCrypt maturity levels, not NIST categories.

## Gaps (risk flags)

Raised by specific answers whatever the overall score. "Low" means Not implemented, Informal or Unknown.

| Gap | Severity | Raised when |
| --- | --- | --- |
| Cryptographic inventory unknown | high | CV01 or CV02 is low |
| Long-lived sensitive data without a transition plan | high | DR03 is at least partial and GM02 is low, or DR03 is unknown |
| No crypto-agility | high | AR03 or IR01 is low |
| Third-party cryptographic dependencies unknown | medium | CV03, AR04 or IR04 is Not implemented or Unknown |
| No accountable PQC owner | medium | GM01 is low |
| Legacy protocol dependencies not identified | medium | IR05 or CV04 is Not implemented or Unknown |

## Recommendations

One recommendation per area scoring below 75, lowest area first.

## Dashboard extras (not part of the score)

- **Strengths**: areas scoring 75 or more with at least 50% of their questions answered, and practices
  answered "Implemented and evidenced".
- **Areas needing improvement**: the gaps above, then areas scoring below 50 with at least 50% answered.
- **Answer distribution**: how many questions in each area got each answer.

## Origin

Methodology 2.0.0 is the assessment used by the HawCrypt product, copied unchanged. A cross-check of
5,000 random answer sets gave identical results in both implementations at the time of extraction.
