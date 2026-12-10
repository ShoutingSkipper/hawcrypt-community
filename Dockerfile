# HawCrypt Community in one container: the web interface and the API in a single process.
#   docker build -t hawcrypt-community .
#   docker run --rm -p 127.0.0.1:8100:8100 -v "$HOME/HawCrypt Reports:/reports" hawcrypt-community
# Then open http://localhost:8100

FROM node:22-alpine AS web
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN mkdir -p ../backend/hawcrypt_community && node scripts/bundle.mjs

FROM python:3.12-slim-trixie
# openssl: the TLS probe uses `openssl s_client` for the hybrid ML-KEM check (Debian trixie ships OpenSSL 3.5, which knows the group).
RUN apt-get update && apt-get install -y --no-install-recommends openssl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 hawcrypt
WORKDIR /app
COPY backend/ ./backend/
COPY --from=web /src/backend/hawcrypt_community/web ./backend/hawcrypt_community/web
RUN pip install --no-cache-dir ./backend && rm -rf ./backend \
    && mkdir /reports && chown hawcrypt /reports
USER hawcrypt
ENV HAWCRYPT_MODE=local \
    HAWCRYPT_REPORTS_DIR=/reports \
    PYTHONDONTWRITEBYTECODE=1
EXPOSE 8100
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8100/api/health')"
# Listens on all interfaces inside the container; publish it on 127.0.0.1 only (see above).
CMD ["hawcrypt-community", "serve", "--host", "0.0.0.0", "--port", "8100", "--no-browser"]
