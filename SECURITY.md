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

## The endpoint scan (local mode)

- **One target.** One host name or IP address and one port per request; URLs, paths, ranges and lists are
  refused. The host is resolved once, every address is checked, and the connection is pinned to it.
- **Never scanned:** link-local and cloud metadata addresses (`169.254.0.0/16`, `fd00:ec2::254`,
  `100.100.100.200`), multicast, broadcast, unspecified and reserved addresses.
- **Local only.** In `HAWCRYPT_MODE=public` the scan and report routes return 404. In local mode the API
  answers only to local host names (`HAWCRYPT_ALLOWED_HOSTS`), which defeats DNS rebinding, and refuses
  browser requests from other origins, which stops a website from making your machine scan your network.
- **Explicit authorisation.** Each scan requires confirming that you own the endpoint or have permission.
- **Hostile servers.** Everything a scanned server returns is HTML-escaped in reports. Reports carry a
  `default-src 'none'` Content-Security-Policy and contain no scripts. Report files are addressed only by
  128-bit random ids, so requests cannot read or delete files outside the reports folder.
- **External tool.** `openssl` runs with no shell, a scrubbed environment and a timeout that kills its
  whole process tree.

## Verifying a release

Release wheels and container images carry signed build provenance (Sigstore, through GitHub artifact
attestations), and each release lists SHA-256 checksums.

```bash
gh attestation verify hawcrypt_community-<version>-py3-none-any.whl --repo ShoutingSkipper/hawcrypt-community
sha256sum -c SHA256SUMS
```

The app and the command line send no telemetry. The only outbound connections are the scans you start.

## Deployment notes

- Serve over HTTPS.
- The in-memory rate limiter works per process. With several processes or hosts, add a shared limit at
  the reverse proxy.
- The body-size check uses `Content-Length`. Also set a request-body limit at the reverse proxy.
- Set `HAWCRYPT_ENABLE_DOCS=0` if you do not want the interactive API documentation public.
