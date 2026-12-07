# Contributing

Thanks for helping. Issues and pull requests are welcome.

## Before you start

- For anything larger than a small fix, open an issue first so we can agree on the approach.
- Do not paste real assessment answers from your organisation into issues.
- Security problems go through [SECURITY.md](SECURITY.md), not public issues.

## Development

```bash
cd backend && python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]" && pytest -q
cd frontend && npm ci && npm run dev
```

Before opening a pull request:

```bash
cd backend && pytest -q
cd frontend && npm run lint && npx tsc --noEmit && npm run build
```

## Methodology changes

The scoring is deterministic and versioned so results stay comparable over time. A change to the
questions, answer values, weights, bands or coverage rules:

1. needs an issue explaining the reasoning and any sources;
2. needs a new methodology version (the current one is 2.0.0);
3. must update `docs/METHODOLOGY.md` and the tests in `backend/tests/test_scoring.py`.

Changes to wording, the dashboard or the report that do not change any score do not need a new version.

## Scope

This project is the organisational self-assessment only. Network or code scanning, certificate
discovery, cryptographic inventories and similar technical discovery are out of scope.

## Style

- Python: type hints, small pure functions, tests for every scoring rule.
- Frontend: accessible by default (labels, focus states, 44 px touch targets, contrast 4.5:1 for text).
- Plain, direct copy. Do not describe self-reported answers as verified.

By contributing you agree that your contribution is licensed under the Apache License 2.0.
