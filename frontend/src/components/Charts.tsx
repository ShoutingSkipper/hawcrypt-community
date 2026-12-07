"use client";

import { useState } from "react";
import { ANSWER_SHORT, type DomainResult, type ScoreResult } from "@/lib/methodology";
import { cx } from "./ui";

const SHORT: Record<string, string> = { CV: "Visibility", IR: "Infrastructure", AR: "Applications", DR: "Data", GM: "Governance" };

/** Five-axis radar of domain scores. Hover or focus a point to read its value. */
export function Radar({ domains, size = 300 }: { domains: DomainResult[]; size?: number }) {
  const [focus, setFocus] = useState<string | null>(null);
  const c = size / 2;
  const r = size / 2 - 40;
  const pad = 80; // room for the axis labels on both sides
  const n = domains.length;
  const at = (i: number, k: number) => [c + k * r * Math.sin((2 * Math.PI * i) / n), c - k * r * Math.cos((2 * Math.PI * i) / n)];
  const ring = (k: number) => domains.map((_, i) => at(i, k).join(",")).join(" ");
  const pts = domains.map((d, i) => at(i, (d.score ?? 0) / 100));
  const f = domains.find((d) => d.id === focus);
  return (
    <figure className="flex flex-col items-center">
      <svg viewBox={`${-pad} -8 ${size + 2 * pad} ${size + 16}`} className="w-full max-w-[420px]" role="img"
        aria-label={`Domain scores: ${domains.map((d) => `${d.name} ${d.score ?? "not scored"}`).join(", ")}`}>
        {[0.25, 0.5, 0.75, 1].map((k) => <polygon key={k} points={ring(k)} fill="none" stroke="var(--line-strong)" strokeWidth={1} />)}
        {domains.map((_, i) => { const [x, y] = at(i, 1); return <line key={i} x1={c} y1={c} x2={x} y2={y} stroke="var(--line)" />; })}
        <polygon points={pts.map((p) => p.join(",")).join(" ")} fill="var(--accent)" fillOpacity={0.14} stroke="var(--accent)" strokeWidth={2} strokeLinejoin="round" />
        {domains.map((d, i) => {
          const [x, y] = pts[i];
          const [lx, ly] = at(i, 1.17);
          return (
            <g key={d.id} tabIndex={0} onMouseEnter={() => setFocus(d.id)} onMouseLeave={() => setFocus(null)}
              onFocus={() => setFocus(d.id)} onBlur={() => setFocus(null)} className="cursor-default outline-none">
              <circle cx={x} cy={y} r={14} fill="transparent" />
              <circle cx={x} cy={y} r={focus === d.id ? 6 : 4.5} fill="var(--accent)" stroke="var(--surface)" strokeWidth={2} />
              <text x={lx} y={ly} textAnchor={Math.abs(lx - c) < 4 ? "middle" : lx > c ? "start" : "end"}
                dominantBaseline="middle" className="fill-[var(--text-2)] text-[12px]">
                {SHORT[d.id] ?? d.id}
                <tspan className="fill-[var(--text)] font-medium" dx={5}>{d.score != null ? Math.round(d.score) : "–"}</tspan>
              </text>
            </g>
          );
        })}
      </svg>
      <figcaption className="mt-2 h-5 text-[13px] text-text-2" aria-live="polite">
        {f ? `${f.name}: ${f.score != null ? f.score.toFixed(1) : "not scored"} of 100` : "Hover a point for its exact score"}
      </figcaption>
    </figure>
  );
}

/** Horizontal bars, one per domain, with the band thresholds as faint guides. */
export function DomainBars({ domains }: { domains: DomainResult[] }) {
  return (
    <ul className="space-y-4">
      {domains.map((d) => (
        <li key={d.id}>
          <div className="mb-1.5 flex items-baseline justify-between gap-3 text-[14px]">
            <span className="text-text">{d.name}</span>
            <span className="num shrink-0 font-medium text-text">{d.score != null ? d.score.toFixed(1) : "–"}</span>
          </div>
          <div className="relative h-2 rounded-full bg-surface-2">
            {[20, 40, 60, 80].map((t) => <span key={t} className="absolute inset-y-0 w-px bg-line-strong" style={{ left: `${t}%` }} />)}
            <div className="relative h-2 rounded-full bg-accent" style={{ width: `${Math.max(d.score ?? 0, 1)}%` }} />
          </div>
          <p className="mt-1 text-[12px] text-text-3">
            Weight {Math.round(d.weight * 100)}% · {d.answered} of {d.applicable} answered{d.unknown ? ` · ${d.unknown} unknown` : ""}
          </p>
        </li>
      ))}
    </ul>
  );
}

const DIST_KEYS = ["full", "substantial", "partial", "informal", "none", "unknown", "na", "unanswered"];
const fill = (k: string) => (k === "na" || k === "unanswered" ? "transparent" : `var(--a-${k})`);

/** One stacked bar per domain showing how its questions were answered. */
export function Distribution({ rows }: { rows: ScoreResult["distribution"] }) {
  const [focus, setFocus] = useState<string | null>(null);
  return (
    <div>
      <ul className="space-y-3.5">
        {rows.map((row) => {
          const total = Object.values(row.counts).reduce((a, b) => a + b, 0) || 1;
          return (
            <li key={row.domain}>
              <p className="mb-1.5 text-[13px] text-text-2">{row.name}</p>
              <div className="flex h-6 gap-[2px] overflow-hidden rounded-md" role="img"
                aria-label={`${row.name}: ${DIST_KEYS.filter((k) => row.counts[k]).map((k) => `${row.counts[k]} ${ANSWER_SHORT[k]}`).join(", ")}`}>
                {DIST_KEYS.filter((k) => row.counts[k]).map((k) => (
                  <div key={k} title={`${ANSWER_SHORT[k]}: ${row.counts[k]}`}
                    className={cx("num flex items-center justify-center text-[11px] font-medium transition-opacity",
                      (k === "na" || k === "unanswered") && "border border-dashed border-line-strong text-text-3",
                      k === "full" || k === "substantial" ? "text-accent-ink" : "text-text",
                      focus && focus !== k && "opacity-30")}
                    style={{ width: `${(row.counts[k] / total) * 100}%`, background: fill(k) }}>
                    {row.counts[k]}
                  </div>
                ))}
              </div>
            </li>
          );
        })}
      </ul>
      <ul className="mt-5 flex flex-wrap gap-x-4 gap-y-2 text-[12px] text-text-2" aria-label="Legend">
        {DIST_KEYS.map((k) => (
          <li key={k} onMouseEnter={() => setFocus(k)} onMouseLeave={() => setFocus(null)} className="flex items-center gap-1.5">
            <span className={cx("size-3 rounded-[3px]", (k === "na" || k === "unanswered") && "border border-dashed border-line-strong")}
              style={{ background: fill(k) }} />
            {ANSWER_SHORT[k]}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** The five maturity bands as one scale, with the score marked on it. */
export function BandScale({ score, bands }: { score: number | null; bands: { upper: number; label: string }[] }) {
  let lo = 0;
  return (
    <div>
      <div className="relative">
        <div className="flex h-2 gap-[2px] overflow-hidden rounded-full">
          {bands.map((b) => {
            const w = b.upper - lo;
            const active = score != null && score > lo - (lo === 0 ? 1 : 0) && score <= b.upper;
            lo = b.upper;
            return <span key={b.label} className={active ? "bg-accent" : "bg-surface-2"} style={{ width: `${w}%` }} />;
          })}
        </div>
        {score != null && (
          <span className="absolute -top-1 h-4 w-[3px] -translate-x-1/2 rounded-full bg-text" style={{ left: `${score}%` }} aria-hidden />
        )}
      </div>
      <div className="mt-2 hidden text-[11px] text-text-3 sm:flex" aria-hidden>
        {bands.map((b, i) => (
          <span key={b.label} className="text-center" style={{ width: `${b.upper - (i ? bands[i - 1].upper : 0)}%` }}>{b.label}</span>
        ))}
      </div>
    </div>
  );
}
