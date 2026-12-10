# Remaining issues before public release

Open items found while preparing the first release. None block local use.

## Must decide

- [ ] **Legal review of the licence choice.** Apache-2.0 is recommended in `DEPENDENCIES.md`; confirm it,
      and confirm the copyright holder named in `NOTICE`.
- [ ] **Trademark.** Decide whether "HawCrypt" may be used by forks, and say so in the README.
- [ ] **Hosted instance.** If you run a public instance: privacy notice, hosting-provider access logs,
      and who operates it.

## Should fix

- [ ] **Shared rate limiting.** The limiter is in memory per process; a multi-instance deployment needs
      one at the reverse proxy or a shared store.
- [ ] **Body-size limit for chunked requests.** The API checks `Content-Length`; requests without it rely
      on validation limits (25 answers, 500-character reasons). Set a body limit at the proxy as well.
- [ ] **Frontend unit tests.** Charts and storage were checked manually in the browser (desktop and
      375 px mobile, dark and light). Add component tests (for example Vitest + Testing Library).
- [ ] **End-to-end test** of the questionnaire flow (for example Playwright) in CI.
- [ ] **Accessibility audit** with a screen reader. Radio groups, labels, focus outlines and 44 px
      targets are in place; a full audit has not been done.
- [ ] **Starlette test-client deprecation warning** (`httpx2`): harmless now, will need a test dependency
      update.

- [ ] **Scan from a hosted instance.** Public mode switches the scan off. If a hosted scan is ever wanted, it
      needs ownership verification, egress restrictions and abuse handling first.
- [ ] **SSH probe coverage.** The SSH probe reads the algorithm offer only; host keys are not fetched.

## Nice to have

- [ ] Translations (the copy uses British English).
- [ ] Export of answers as JSON so an assessment can be moved between browsers.
- [x] Container image and a one-command `docker compose up`.
- [ ] **Publish the `v1` tag** so `uses: ShoutingSkipper/hawcrypt-community@v1` resolves, and make the
      repository public (actions in private repositories can only be used by that repository).
- [ ] **PyPI.** Publishing to PyPI would allow `pipx install hawcrypt-community`; until then install the
      wheel from a release.
- [ ] **Docker image on Docker Hub or GHCR** made public, once the repository is.
