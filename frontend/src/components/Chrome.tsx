import Link from "next/link";
import { ThemeToggle } from "./ThemeToggle";

/** Five-sided outline: the shape of a readiness profile across the five domains. */
export function Mark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden>
      <path d="M12 3 21 9.5 17.5 20h-11L3 9.5Z" strokeOpacity=".4" />
      <path d="M12 7 17 10.5 15 16.5H9.5L7.5 11Z" fill="currentColor" fillOpacity=".2" />
    </svg>
  );
}

export function Header() {
  return (
    <header className="sticky top-0 z-30 border-b border-line bg-bg/85 backdrop-blur">
      <nav className="mx-auto flex h-14 max-w-[1120px] items-center gap-2 px-4 sm:px-6" aria-label="Main">
        <Link href="/" className="mr-auto flex items-center gap-2 rounded-lg py-1 text-text">
          <Mark className="size-6 text-accent" />
          <span className="text-[15px] font-medium tracking-tight">QuantumReady <span className="text-text-3">Community</span></span>
        </Link>
        <Link href="/methodology" className="hidden rounded-lg px-3 py-2 text-[14px] text-text-2 hover:text-text sm:block">Methodology</Link>
        <Link href="/results" className="hidden rounded-lg px-3 py-2 text-[14px] text-text-2 hover:text-text sm:block">Results</Link>
        <ThemeToggle />
      </nav>
    </header>
  );
}

export function Footer() {
  return (
    <footer className="border-t border-line">
      <div className="mx-auto flex max-w-[1120px] flex-col gap-2 px-4 py-6 text-[12px] leading-relaxed text-text-3 sm:flex-row sm:justify-between sm:px-6">
        <p>Self-assessment of organisational readiness. Not a technical audit, vulnerability assessment or certification.</p>
        <p className="flex gap-4">
          <Link href="/methodology" className="hover:text-text-2 sm:hidden">Methodology</Link>
          <a href="https://github.com/ShoutingSkipper/quantumready-community" className="hover:text-text-2">Source code (Apache-2.0)</a>
        </p>
      </div>
    </footer>
  );
}
