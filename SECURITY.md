# Security policy

## Reporting a vulnerability

Please report security problems privately through
[GitHub private vulnerability reporting](https://github.com/ShoutingSkipper/hawcrypt-community/security/advisories/new),
not in a public issue. Include steps to reproduce and the impact you expect.

We aim to acknowledge reports within five working days and to agree a disclosure date with you.

## Supported versions

Only the latest release on `main` receives fixes.

## Security design

- **Stateless API.** No database, accounts, sessions, cookies or stored assessment identifiers, so there
  is nothing to enumerate or take over.
- **Strict validation.** Request bodies are validated against the methodology: unknown questions, unknown
  answer values, unexpected fields and oversized bodies are refused. "Not applicable" needs a written reason.
- **Rate limiting.** Per client address, in memory: 60 scoring and 10 report requests per minute by
  default. `X-Forwarded-For` is trusted only when `HAWCRYPT_TRUST_PROXY=1`.
- **Headers.** API responses carry `Content-Security-Policy: default-src 'none'`, `X-Frame-Options: DENY`,
  `nosniff`, `no-referrer`, HSTS and `Cache-Control: no-store`. The web app sets its own CSP.
- **No secrets.** The project needs no API keys or signing keys. Do not add any to the repository.

## Deployment notes

- Serve over HTTPS.
- The in-memory rate limiter works per process. With several processes or hosts, add a shared limit at
  the reverse proxy.
- The body-size check uses `Content-Length`. Also set a request-body limit at the reverse proxy.
- Set `HAWCRYPT_ENABLE_DOCS=0` if you do not want the interactive API documentation public.
