"use client";

import { Download, Loader2 } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Loader } from "@/components/Brand";
import { BandScale, Distribution, DomainBars, Radar } from "@/components/Charts";
import { Button, Card, Notice, cx, inputCls } from "@/components/ui";
import { downloadReport, getJSON, payload, postJSON } from "@/lib/api";
import type { Methodology, ScoreResult } from "@/lib/methodology";
import { loadAnswers, type Answers } from "@/lib/store";

export default function Results() {
  const [answers, setAnswers] = useState<Answers | null>(null);
  const [m, setM] = useState<Methodology | null>(null);
  const [r, setR] = useState<ScoreResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const a = loadAnswers();
    setAnswers(a);
    getJSON<Methodology>("/methodology").then(setM).catch((e) => setError((e as Error).message));
    if (Object.keys(a).length) postJSON<ScoreResult>("/score", payload(a)).then(setR).catch((e) => setError((e as Error).message));
  }, []);

  if (error) return <Notice tone="error">Could not score the assessment: {error}</Notice>;
  if (answers && !Object.keys(answers).length) {
    return (
      <div className="mx-auto max-w-[560px] py-16 text-center">
        <h1 className="text-[26px] font-medium tracking-tight text-text">No answers yet</h1>
        <p className="mt-3 text-[15px] text-text-2">Answer the questionnaire first. Your answers stay in this browser.</p>
        <Link href="/assess" className="mt-8 inline-flex min-h-11 items-center rounded-xl bg-accent px-5 text-[15px] font-medium text-accent-ink">Start the assessment</Link>
      </div>
    );
  }
  if (!r || !m || !answers) return <Loader label="Scoring your answers" />;

  const scored = r.overall_score != null;
  const short = r.domains.filter((d) => d.coverage < m.coverage.domain_min);
  return (
    <div className="enter space-y-4">
      <header className="mb-4 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-[13px] text-text-3">Self-assessment · methodology {r.methodology_version} · answers not verified</p>
          <h1 className="mt-1 text-[26px] font-medium tracking-tight text-text sm:text-[30px]">Your PQC readiness</h1>
        </div>
        <Link href="/assess" className="text-[14px] text-text-2 underline-offset-4 hover:text-text hover:underline">Review answers</Link>
      </header>

      {!scored && (
        <Notice>
          <span className="font-medium text-text">Assessment incomplete.</span> A maturity band needs at least{" "}
          {Math.round(m.coverage.overall_min * 100)}% of questions answered overall and{" "}
          {Math.round(m.coverage.domain_min * 100)}% in every area. You are at {Math.round(r.coverage * 100)}%
          {short.length ? `, and ${short.map((d) => d.name).join(", ")} ${short.length > 1 ? "are" : "is"} below half` : ""}.
          Unknown answers count as unanswered. <Link href="/assess" className="text-accent underline">Continue the assessment</Link>
        </Notice>
      )}

      <section className="grid gap-4 lg:grid-cols-[1.25fr_1fr]">
        <Card>
          <div className="flex flex-wrap items-end gap-x-10 gap-y-6">
            <div>
              <p className="text-[13px] text-text-2">Readiness score</p>
              <p className="num mt-1 text-[56px] font-medium leading-none tracking-tight text-text">
                {scored ? r.overall_score!.toFixed(1) : "–"}<span className="ml-1 text-[18px] text-text-3">/ 100</span>
              </p>
            </div>
            <div>
              <p className="text-[13px] text-text-2">Maturity band</p>
              <p className={cx("mt-1 text-[24px] font-medium", scored ? "text-accent" : "text-text-3")}>{r.classification ?? "Not determined"}</p>
            </div>
          </div>
          <div className="mt-8"><BandScale score={r.overall_score} bands={m.bands} /></div>
          <dl className="mt-8 grid grid-cols-3 gap-4 border-t border-line pt-5">
            {[["Coverage", `${Math.round(r.coverage * 100)}%`], ["Answered", `${r.totals.answered} of ${r.totals.questions}`],
              ["Confidence", r.confidence[0].toUpperCase() + r.confidence.slice(1)]].map(([k, v]) => (
              <div key={k}><dt className="text-[12px] text-text-3">{k}</dt><dd className="num mt-1 text-[17px] text-text">{v}</dd></div>
            ))}
          </dl>
          <p className="mt-4 text-[12px] leading-relaxed text-text-3">
            {r.totals.unknown} unknown · {r.totals.not_applicable} not applicable · {r.totals.unanswered} unanswered.
            Confidence reflects coverage only.
          </p>
        </Card>
        <Card title="Domain maturity">
          <Radar domains={r.domains} />
        </Card>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <Card title="Scores by area" meta="Faint marks show the band thresholds at 20, 40, 60 and 80">
          <DomainBars domains={r.domains} />
        </Card>
        <Card title="How questions were answered" meta="Per area, strongest answers on the left">
          <Distribution rows={r.distribution} />
        </Card>
      </section>

      <section className="grid gap-4 lg:grid-cols-2">
        <Card title="Strengths" meta="Areas scoring 75 or more, and practices answered as implemented and evidenced">
          {r.strengths.length ? (
            <ul className="space-y-3">
              {r.strengths.slice(0, 7).map((s, i) => (
                <li key={i} className="flex gap-3">
                  <span className="mt-2 size-1.5 shrink-0 rounded-full bg-accent" />
                  <div><p className="text-[14px] text-text">{s.title}</p><p className="mt-0.5 text-[13px] text-text-3">{s.detail}</p></div>
                </li>
              ))}
            </ul>
          ) : <p className="text-[14px] text-text-3">No area scores 75 or more yet, and no practice is answered as implemented and evidenced.</p>}
        </Card>
        <Card title="Areas needing improvement" meta="Raised by specific answers, whatever the overall score">
          {r.gaps.length ? (
            <ul className="space-y-3">
              {r.gaps.map((g, i) => (
                <li key={i} className="flex gap-3">
                  <span className={cx("mt-2 size-1.5 shrink-0 rounded-full", g.severity === "high" ? "bg-high" : "bg-medium")} />
                  <div>
                    <p className="text-[14px] text-text">{g.title} <span className="text-[12px] text-text-3">{g.severity === "high" ? "High" : "Medium"}</span></p>
                    <p className="mt-0.5 text-[13px] leading-relaxed text-text-3">{g.detail}</p>
                  </div>
                </li>
              ))}
            </ul>
          ) : <p className="text-[14px] text-text-3">Your answers did not raise any specific gaps.</p>}
        </Card>
      </section>

      <Card title="Priority recommendations" meta="Lowest-scoring areas first. Areas at 75 or more are left out">
        {r.recommendations.length ? (
          <ol className="grid gap-4 sm:grid-cols-2">
            {r.recommendations.map((x, i) => (
              <li key={x.domain} className="flex gap-3">
                <span className="num flex size-7 shrink-0 items-center justify-center rounded-lg bg-accent-soft text-[13px] font-medium text-accent">{i + 1}</span>
                <div><p className="text-[14px] font-medium text-text">{x.name}</p><p className="mt-1 text-[14px] leading-relaxed text-text-2">{x.text}</p></div>
              </li>
            ))}
          </ol>
        ) : <p className="text-[14px] text-text-3">Every area scores 75 or more.</p>}
      </Card>

      <section className="grid gap-4 lg:grid-cols-[1fr_1fr]">
        <ReportCard answers={answers} />
        <Card title="What this score is, and is not">
          <ul className="space-y-2 text-[14px] leading-relaxed text-text-2">
            <li>It reflects <span className="text-text">self-reported</span> organisational preparation for the move to post-quantum cryptography.</li>
            <li>It is not a technical cryptographic inventory, a vulnerability assessment, a certification or a compliance attestation.</li>
            <li>It does not show that any system is quantum-safe. Maturity bands are HawCrypt levels, not NIST categories.</li>
            <li>Knowing what must change needs a technical inventory of the cryptography actually in use: certificates, protocols, libraries and keys.</li>
          </ul>
          <Link href="/methodology" className="mt-4 inline-block text-[14px] text-accent underline-offset-4 hover:underline">How the score is calculated</Link>
        </Card>
      </section>
    </div>
  );
}

function ReportCard({ answers }: { answers: Answers }) {
  const [org, setOrg] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  return (
    <Card title="Download the report" meta="A PDF with your scores, charts, strengths, gaps, recommendations and the scoring method. Generated on request and not stored">
      <form className="space-y-3" onSubmit={async (e) => {
        e.preventDefault();
        setBusy(true);
        setErr(null);
        try { await downloadReport(answers, org); } catch (x) { setErr((x as Error).message); } finally { setBusy(false); }
      }}>
        <label className="block text-[13px] text-text-2" htmlFor="org">Organisation name on the report <span className="text-text-3">(optional)</span></label>
        <input id="org" className={inputCls} maxLength={80} value={org} onChange={(e) => setOrg(e.target.value)} placeholder="Shown on the cover only" />
        {err && <Notice tone="error">{err}</Notice>}
        <Button type="submit" disabled={busy}>
          {busy ? <Loader2 className="size-4 animate-spin" strokeWidth={1.5} /> : <Download className="size-4" strokeWidth={1.5} />}
          {busy ? "Preparing PDF" : "Download PDF report"}
        </Button>
      </form>
    </Card>
  );
}
