import { DIVIDER, HAWK, HAWK_EYE, HAWK_VIEWBOX, LOGO_VIEWBOX, WORD_CRYPT, WORD_HAW } from "@/lib/brand";
import { cx } from "./ui";

/** The hawk mark. Body follows the text colour, the eye is always brand green. */
export function HawkMark({ className, title }: { className?: string; title?: string }) {
  return (
    <svg viewBox={HAWK_VIEWBOX} className={className} role={title ? "img" : undefined} aria-hidden={title ? undefined : true}
      aria-label={title}>
      <path d={HAWK} fill="currentColor" fillRule="evenodd" />
      <path d={HAWK_EYE} fill="var(--brand-green)" />
    </svg>
  );
}

/** Full lockup: mark, divider and the HawCrypt wordmark. */
export function Logo({ className }: { className?: string }) {
  return (
    <svg viewBox={LOGO_VIEWBOX} className={className} role="img" aria-label="HawCrypt">
      <path d={HAWK} fill="currentColor" fillRule="evenodd" />
      <path d={HAWK_EYE} fill="var(--brand-green)" />
      <path d={DIVIDER} stroke="var(--line-strong)" strokeWidth={1.6} />
      <path d={WORD_HAW} fill="currentColor" fillRule="evenodd" />
      <path d={WORD_CRYPT} fill="var(--brand-green)" fillRule="evenodd" />
    </svg>
  );
}

/**
 * Loading screen: lines trace the outline of the hawk, then the mark fills in.
 * With reduced motion the mark simply shows, without tracing.
 */
export function Loader({ label = "Loading", fullscreen = false }: { label?: string; fullscreen?: boolean }) {
  return (
    <div role="status" aria-live="polite"
      className={cx("flex flex-col items-center justify-center gap-5 text-text", fullscreen ? "fixed inset-0 z-50 bg-bg" : "min-h-[50dvh]")}>
      <svg viewBox={HAWK_VIEWBOX} className="hawk-loader w-28 sm:w-32" aria-hidden>
        <path d={HAWK} className="hawk-fill" fill="currentColor" fillRule="evenodd" />
        <path d={HAWK} className="hawk-trace" fill="none" stroke="var(--brand-green)" strokeWidth={1.4}
          strokeLinejoin="round" strokeLinecap="round" pathLength={1} />
        <path d={HAWK_EYE} className="hawk-eye" fill="var(--brand-green)" />
      </svg>
      <span className="text-[13px] text-text-3">{label}</span>
    </div>
  );
}
