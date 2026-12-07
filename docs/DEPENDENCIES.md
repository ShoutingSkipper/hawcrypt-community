# Dependencies and licences

Audited on 7 December 2026 from the installed packages and `frontend/package-lock.json`. None of these
are copied into the repository; pip and npm install them. No GPL or AGPL licence appears anywhere in the
tree.

## Backend runtime (Python)

| Package | Version tested | Licence | Note |
| --- | --- | --- | --- |
| fastapi | 0.118.0 | MIT | |
| starlette | 0.48.0 | BSD-3-Clause | via fastapi |
| pydantic / pydantic-core | 2.11.9 / 2.33.2 | MIT | |
| uvicorn | 0.37.0 | BSD-3-Clause | server |
| fpdf2 | 2.8.4 | **LGPL-3.0-or-later** | PDF generation; used unmodified as a library |
| pillow | 13.0.0 | MIT-CMU | via fpdf2 |
| fonttools | 4.69.1 | MIT | via fpdf2 |
| defusedxml | 0.7.1 | PSF-2.0 | via fpdf2 |
| anyio, h11, annotated-types | | MIT | |
| idna, click | | BSD-3-Clause | |
| typing-extensions | | PSF-2.0 | |

## Backend development

| Package | Licence |
| --- | --- |
| pytest | MIT |
| httpx | BSD-3-Clause |
| pypdf | BSD-3-Clause |

## Frontend (direct)

| Package | Version | Licence |
| --- | --- | --- |
| next | 15.5.4 | MIT |
| react, react-dom | 19.1.0 | MIT |
| lucide-react | 0.544.0 | ISC |
| tailwindcss, @tailwindcss/postcss | 4.x | MIT |
| typescript | 5.x | Apache-2.0 |
| eslint, eslint-config-next, @eslint/eslintrc | | MIT |
| @types/* | | MIT |

## Frontend (all 400 packages in the lock file)

MIT 315 · ISC 14 · Apache-2.0 30 · BSD-2/3-Clause 9 · MPL-2.0 13 · LGPL-3.0-or-later 10 (+4 mixed) ·
BlueOak-1.0.0 3 · 0BSD 2 · CC-BY-4.0 1 · CC0-1.0 1 · Python-2.0 1.

- **LGPL-3.0**: `@img/sharp-libvips-*`, optional native binaries Next.js uses for image optimisation. This
  app does not use `next/image`; the packages are installed per platform, not distributed with the code.
- **MPL-2.0**: `lightningcss` (build-time CSS tool) and `axe-core` (lint-time). Not shipped to browsers.
- **CC-BY-4.0**: `caniuse-lite` browser data, used at build time.

## Bundled assets

| Asset | Licence |
| --- | --- |
| IBM Plex Sans, IBM Plex Mono (`frontend/src/app/fonts/`) | SIL OFL 1.1 (`OFL.txt`) |

## Licence decision

Apache-2.0 for this project. All dependencies are compatible with distributing an Apache-2.0 project
that depends on them: permissive licences impose notice requirements only; LGPL-3.0 (fpdf2, libvips)
permits use as an unmodified, separately installed library; MPL-2.0 is file-level copyleft on its own
files only. If you ship a container image or other bundle that includes these packages, include their
licence texts and, for LGPL components, keep them replaceable.

This is a technical summary, not legal advice.
