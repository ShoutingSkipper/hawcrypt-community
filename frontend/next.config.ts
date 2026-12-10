import type { NextConfig } from "next";

// The browser talks only to this origin. /api/* is proxied to the FastAPI backend, which keeps
// nothing: answers are scored or rendered per request.
const API_ORIGIN = process.env.HAWCRYPT_API_ORIGIN ?? "http://127.0.0.1:8000";
const dev = process.env.NODE_ENV !== "production";
// HAWCRYPT_STATIC_EXPORT=1 (scripts/bundle.mjs) builds plain files that the Python package serves
// itself, so one process runs the whole app. Headers and the /api proxy are then set by FastAPI.
const staticExport = process.env.HAWCRYPT_STATIC_EXPORT === "1";

const csp = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${dev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "font-src 'self'",
  `connect-src 'self'${dev ? " ws:" : ""}`,
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "object-src 'none'",
].join("; ");

const exportConfig: NextConfig = {
  output: "export",
  trailingSlash: true,
  devIndicators: false,
  images: { unoptimized: true },
};

const serverConfig: NextConfig = {
  devIndicators: false,
  poweredByHeader: false,
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_ORIGIN}/api/:path*` }];
  },
  async headers() {
    return [{
      source: "/(.*)",
      headers: [
        { key: "Content-Security-Policy", value: csp },
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "Referrer-Policy", value: "no-referrer" },
        { key: "X-Frame-Options", value: "DENY" },
        { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
      ],
    }];
  },
};

export default staticExport ? exportConfig : serverConfig;
