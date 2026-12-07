import Link from "next/link";
import { HawkMark } from "./Brand";
import { ThemeToggle } from "./ThemeToggle";

export function Header() {
  return (
    <header className="sticky top-0 z-30 border-b border-line bg-bg/85 backdrop-blur">
      <nav className="mx-auto flex h-14 max-w-[1120px] items-center gap-2 px-4 sm:px-6" aria-label="Main">
        {/* The hawk is the app icon: it always leads to the results dashboard. */}
        <Link href="/results" aria-label="HawCrypt Community dashboard" title="Dashboard"
          className="mr-auto flex h-10 items-center rounded-lg px-1 text-text">
          <HawkMark className="h-7 w-auto" />
        </Link>
        <Link href="/assess" className="hidden rounded-lg px-3 py-2 text-[14px] text-text-2 hover:text-text sm:block">Assessment</Link>
        <Link href="/scan" className="hidden rounded-lg px-3 py-2 text-[14px] text-text-2 hover:text-text sm:block">Scan</Link>
        <Link href="/reports" className="hidden rounded-lg px-3 py-2 text-[14px] text-text-2 hover:text-text sm:block">Reports</Link>
        <Link href="/results" className="hidden rounded-lg px-3 py-2 text-[14px] text-text-2 hover:text-text sm:block">Results</Link>
        <Link href="/methodology" className="hidden rounded-lg px-3 py-2 text-[14px] text-text-2 hover:text-text sm:block">Methodology</Link>
        <ThemeToggle />
      </nav>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="border-t border-line">
      <div className="mx-auto flex max-w-[1120px] flex-col gap-2 px-4 py-6 text-[12px] leading-relaxed text-text-3 sm:flex-row sm:justify-between sm:px-6">
        <p>Readiness self-assessment and single-endpoint scan. Not a full audit, vulnerability assessment or certification.</p>
        <p className="flex gap-4">
          <Link href="/" className="hover:text-text-2">About</Link>
          <Link href="/scan" className="hover:text-text-2 sm:hidden">Scan</Link>
          <Link href="/reports" className="hover:text-text-2 sm:hidden">Reports</Link>
          <Link href="/methodology" className="hover:text-text-2 sm:hidden">Methodology</Link>
          <a href="https://github.com/ShoutingSkipper/hawcrypt-community" className="hover:text-text-2">Source code (Apache-2.0)</a>
        </p>
      </div>
    </footer>
  );
}
