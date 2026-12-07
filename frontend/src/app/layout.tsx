import type { Metadata, Viewport } from "next";
import localFont from "next/font/local";
import { Footer, Header } from "@/components/Chrome";
import "./globals.css";

// IBM Plex (SIL Open Font License, fonts/OFL.txt), bundled so builds never download fonts.
const sans = localFont({
  variable: "--font-plex-sans",
  display: "swap",
  src: [
    { path: "./fonts/ibm-plex-sans-latin-400-normal.woff2", weight: "400", style: "normal" },
    { path: "./fonts/ibm-plex-sans-latin-500-normal.woff2", weight: "500", style: "normal" },
    { path: "./fonts/ibm-plex-sans-latin-600-normal.woff2", weight: "600", style: "normal" },
  ],
});
const mono = localFont({
  variable: "--font-plex-mono",
  display: "swap",
  src: [
    { path: "./fonts/ibm-plex-mono-latin-400-normal.woff2", weight: "400", style: "normal" },
    { path: "./fonts/ibm-plex-mono-latin-500-normal.woff2", weight: "500", style: "normal" },
  ],
});

export const metadata: Metadata = {
  title: "HawCrypt Community: PQC readiness self-assessment",
  description: "A free, open-source 25-question self-assessment of your organisation's readiness for post-quantum cryptography.",
};

export const viewport: Viewport = { themeColor: "#060708" };

// Static string, no user input: applies a stored light/dark choice before first paint.
const THEME_SCRIPT = `try{var t=localStorage.getItem("hawcrypt-theme");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch(e){}`;

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body className={`${sans.variable} ${mono.variable} flex min-h-dvh flex-col antialiased`}>
        <Header />
        <main className="mx-auto w-full max-w-[1120px] flex-1 px-4 py-8 sm:px-6 sm:py-12">{children}</main>
        <Footer />
      </body>
    </html>
  );
}
