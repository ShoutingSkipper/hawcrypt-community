import { RISK_LABEL, type Risk } from "@/lib/methodology";
import { cx } from "./ui";

const ORDER: Risk[] = ["critical", "high", "medium", "unknown", "low", "none"];

/** One bar, segments sized by count, 2px gaps. Counts are printed next to it by RiskCounts. */
export function RiskBar({ risk, className }: { risk: Record<Risk, number>; className?: string }) {
  const total = ORDER.reduce((s, k) => s + (risk[k] ?? 0), 0) || 1;
  return (
    <div className={cx("flex h-2.5 gap-[2px] overflow-hidden rounded-full bg-surface-2", className)} role="img"
      aria-label={ORDER.filter((k) => risk[k]).map((k) => `${risk[k]} ${RISK_LABEL[k]}`).join(", ")}>
      {ORDER.filter((k) => risk[k]).map((k) => (
        <span key={k} title={`${RISK_LABEL[k]}: ${risk[k]}`} style={{ width: `${(risk[k] / total) * 100}%`, background: `var(--${k})` }} />
      ))}
    </div>
  );
}

export function RiskCounts({ risk, className }: { risk: Record<Risk, number>; className?: string }) {
  return (
    <ul className={cx("flex flex-wrap gap-x-5 gap-y-2 text-[13px]", className)}>
      {ORDER.map((k) => (
        <li key={k} className="flex items-center gap-2 text-text-2">
          <span className="size-2 rounded-full" style={{ background: `var(--${k})` }} />
          <span className="num font-medium text-text">{risk[k] ?? 0}</span> {RISK_LABEL[k]}
        </li>
      ))}
    </ul>
  );
}
