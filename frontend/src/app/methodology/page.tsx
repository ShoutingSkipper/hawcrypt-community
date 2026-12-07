"use client";

import { useEffect, useState } from "react";
import { Loader } from "@/components/Brand";
import { Card, Notice } from "@/components/ui";
import { getJSON } from "@/lib/api";
import { ANSWER_ORDER, type Methodology } from "@/lib/methodology";

export default function MethodologyPage() {
  const [m, setM] = useState<Methodology | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { getJSON<Methodology>("/methodology").then(setM).catch((e) => setError((e as Error).message)); }, []);
  if (error) return <Notice tone="error">Could not load the methodology: {error}</Notice>;
  if (!m) return <Loader label="Loading the methodology" />;
  let lo = 0;
  return (
    <div className="enter mx-auto max-w-[820px] space-y-4">
      <header className="mb-6">
        <p className="text-[13px] text-text-3">Methodology {m.version}</p>
        <h1 className="mt-1 text-[28px] font-medium tracking-tight text-text">How the score is calculated</h1>
        <p className="mt-3 text-[15px] leading-relaxed text-text-2">
          The same answers always give the same score. Nothing is estimated, weighted by hidden factors or adjusted after the fact.
        </p>
      </header>

      <Card title="1. Each answer has a value">
        <table className="w-full text-[14px]">
          <tbody className="divide-y divide-line">
            {ANSWER_ORDER.map((k) => (
              <tr key={k}>
                <td className="py-2.5 text-text">{m.answers[k].label}</td>
                <td className="num py-2.5 text-right text-text-2">
                  {m.answers[k].score ?? (k === "unknown" ? "unanswered" : "left out")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="mt-4 text-[13px] leading-relaxed text-text-3">
          Unknown counts as unanswered: it lowers coverage, never the score. Not applicable removes the question only with a
          written reason of at least {m.na_min_justification} characters and two words; without one it counts as unanswered.
        </p>
      </Card>

      <Card title="2. Area scores are weighted averages">
        <p className="text-[14px] leading-relaxed text-text-2">
          Each area score is the average of its answered, applicable questions (all questions currently weigh the same). The overall score is the
          weighted average of the area scores. An area with nothing applicable passes its weight to the others.
        </p>
        <ul className="mt-4 divide-y divide-line text-[14px]">
          {m.domains.map((d) => (
            <li key={d.id} className="flex justify-between py-2.5"><span className="text-text">{d.name}</span><span className="num text-text-2">{Math.round(d.weight * 100)}%</span></li>
          ))}
        </ul>
      </Card>

      <Card title="3. A score needs enough answers">
        <p className="text-[14px] leading-relaxed text-text-2">
          A score and maturity band are shown only when at least {Math.round(m.coverage.overall_min * 100)}% of applicable questions are
          answered overall and at least {Math.round(m.coverage.domain_min * 100)}% in every area. Below that the assessment is marked
          incomplete instead of showing a misleading band. Confidence is high from 95% coverage, medium from 80%, low below.
        </p>
      </Card>

      <Card title="4. The score falls in a maturity band">
        <ul className="divide-y divide-line text-[14px]">
          {m.bands.map((b) => {
            const range = `${lo === 0 ? "0" : `above ${lo}`} to ${b.upper}`;
            lo = b.upper;
            return <li key={b.label} className="flex justify-between py-2.5"><span className="text-text">{b.label}</span><span className="num text-text-2">{range}</span></li>;
          })}
        </ul>
        <p className="mt-4 text-[13px] text-text-3">Bands are HawCrypt maturity levels, not NIST categories or a compliance status.</p>
      </Card>

      <Card title="5. Gaps come from specific answers">
        <p className="text-[14px] leading-relaxed text-text-2">
          Some answer combinations raise a gap whatever the overall score, for example no cryptographic inventory, long-lived sensitive data
          without a transition plan, or no accountable owner. Recommendations list the areas scoring below 75, lowest first.
        </p>
      </Card>

      <Card title="The questions">
        <div className="space-y-6">
          {m.domains.map((d) => (
            <div key={d.id}>
              <h3 className="text-[14px] font-medium text-text">{d.name}</h3>
              <ol className="mt-2 space-y-2">
                {d.questions.map((q) => (
                  <li key={q.id} className="flex gap-3 text-[14px] leading-relaxed text-text-2"><span className="num w-11 shrink-0 text-text-3">{q.id}</span>{q.text}</li>
                ))}
              </ol>
            </div>
          ))}
        </div>
      </Card>

      <Card title="What this is not">
        <p className="text-[14px] leading-relaxed text-text-2">
          A self-assessment of organisational readiness. It is not a technical cryptographic inventory, a vulnerability assessment, a
          certification or a compliance attestation, and it does not show that any system is quantum-safe. Answers are not verified.
        </p>
      </Card>
    </div>
  );
}
