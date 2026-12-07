"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Loader } from "@/components/Brand";
import { Button, Notice, cx } from "@/components/ui";
import { getJSON } from "@/lib/api";
import { ANSWER_ORDER, meaningful, type AnswerKey, type Methodology } from "@/lib/methodology";
import { clearAnswers, loadAnswers, saveAnswers, type Answers } from "@/lib/store";

export default function Assess() {
  const router = useRouter();
  const [m, setM] = useState<Methodology | null>(null);
  const [answers, setAnswers] = useState<Answers>({});
  const [step, setStep] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    setAnswers(loadAnswers());
    setLoaded(true);
    getJSON<Methodology>("/methodology").then(setM).catch((e) => setError((e as Error).message));
  }, []);
  useEffect(() => { if (loaded) saveAnswers(answers); }, [answers, loaded]);

  if (error) return <Notice tone="error">Could not load the questions: {error}. Is the API running?</Notice>;
  if (!m) return <Loader label="Loading questions" />;

  const domain = m.domains[step];
  const min = m.na_min_justification;
  const valid = (id: string) => {
    const a = answers[id];
    return !!a && (a.answer !== "na" || meaningful(a.justification, min));
  };
  const total = m.domains.reduce((s, d) => s + d.questions.length, 0);
  const done = m.domains.flatMap((d) => d.questions).filter((q) => valid(q.id)).length;
  const set = (id: string, answer: AnswerKey) =>
    setAnswers((a) => ({ ...a, [id]: { answer, justification: answer === "na" ? a[id]?.justification ?? "" : undefined } }));
  const justify = (id: string, justification: string) => setAnswers((a) => ({ ...a, [id]: { ...a[id], justification } }));
  const go = (i: number) => { setStep(i); window.scrollTo({ top: 0 }); };

  return (
    <div className="mx-auto max-w-[760px]">
      <div className="sticky top-14 z-20 -mx-4 border-b border-line bg-bg/90 px-4 pb-4 pt-2 backdrop-blur sm:-mx-6 sm:px-6">
        <div className="flex items-center justify-between text-[13px] text-text-3">
          <span>Area {step + 1} of {m.domains.length}</span>
          <span className="num">{done} of {total} responded · saved in this browser</span>
        </div>
        <ol className="mt-3 grid grid-cols-5 gap-1.5" aria-label="Assessment areas">
          {m.domains.map((d, i) => {
            const complete = d.questions.every((q) => valid(q.id));
            return (
              <li key={d.id}>
                <button onClick={() => go(i)} aria-current={i === step ? "step" : undefined}
                  aria-label={`${d.name}${complete ? ", complete" : ""}`}
                  className="group flex w-full flex-col gap-1.5 py-1 text-left">
                  <span className={cx("h-1.5 rounded-full transition-colors",
                    i === step ? "bg-text" : complete ? "bg-accent" : "bg-line-strong group-hover:bg-text-3")} />
                  <span className={cx("hidden truncate text-[11px] sm:block", i === step ? "text-text" : "text-text-3")}>{d.name}</span>
                </button>
              </li>
            );
          })}
        </ol>
      </div>

      <section className="enter mt-8" key={domain.id}>
        <p className="num text-[13px] text-text-3">Weight {Math.round(domain.weight * 100)}% of the overall score</p>
        <h1 className="mt-1 text-[26px] font-medium tracking-tight text-text">{domain.name}</h1>
        <div className="mt-6 space-y-4">
          {domain.questions.map((q, qi) => {
            const a = answers[q.id];
            const weak = a?.answer === "na" && !meaningful(a.justification, min);
            return (
              <fieldset key={q.id} className="rounded-2xl border border-line bg-surface p-5 sm:p-6">
                <legend className="sr-only">{q.text}</legend>
                <p className="num text-[12px] text-text-3">Question {step * 5 + qi + 1} · {q.id}</p>
                <p className="mt-1.5 text-[16px] leading-snug text-text" aria-hidden>{q.text}</p>
                <div className="mt-4 grid gap-1.5 sm:grid-cols-2">
                  {ANSWER_ORDER.map((k) => {
                    const on = a?.answer === k;
                    const neutral = k === "unknown" || k === "na";
                    return (
                      <label key={k} className={cx(
                        "flex min-h-11 cursor-pointer items-center gap-3 rounded-xl border px-3.5 py-2 text-[14px] transition-colors",
                        on ? "border-accent bg-accent-soft text-text" : "border-line text-text-2 hover:border-line-strong hover:text-text",
                        neutral && !on && "border-dashed")}>
                        <input type="radio" name={q.id} value={k} checked={on} onChange={() => set(q.id, k)}
                          className="size-4 shrink-0 accent-[var(--accent)]" />
                        <span className="flex-1">{m.answers[k].label}</span>
                        {m.answers[k].score != null && <span className="num text-[12px] text-text-3">{m.answers[k].score}</span>}
                      </label>
                    );
                  })}
                </div>
                {a?.answer === "na" && (
                  <div className="mt-3">
                    <label htmlFor={`${q.id}-why`} className="text-[13px] text-text-2">Why does this not apply?</label>
                    <textarea id={`${q.id}-why`} rows={2} maxLength={500} value={a.justification ?? ""}
                      onChange={(e) => justify(q.id, e.target.value)}
                      className="mt-1.5 w-full rounded-xl border border-line-strong bg-bg px-3 py-2 text-[14px] text-text placeholder:text-text-3"
                      placeholder="For example: we do not run any internal PKI or certificate authority" />
                    <p className={cx("mt-1 text-[12px]", weak ? "text-medium" : "text-text-3")}>
                      {weak ? `Write at least ${min} characters and two words. Until then this question counts as unanswered.`
                        : "Not applicable questions are left out of the score."}
                    </p>
                  </div>
                )}
              </fieldset>
            );
          })}
        </div>

        <div className="mt-8 flex flex-wrap items-center justify-between gap-3">
          <Button variant="ghost" disabled={step === 0} onClick={() => go(step - 1)}>Previous area</Button>
          {step < m.domains.length - 1
            ? <Button onClick={() => go(step + 1)}>Next area</Button>
            : <Button onClick={() => router.push("/results")} disabled={done === 0}>See my results</Button>}
        </div>
        <div className="mt-10 flex flex-wrap gap-x-6 gap-y-2 text-[13px] text-text-3">
          <Link href="/results" className="hover:text-text-2">Jump to results</Link>
          <button className="hover:text-text-2" onClick={() => {
            if (confirm("Clear all answers in this browser? This cannot be undone.")) { clearAnswers(); setAnswers({}); go(0); }
          }}>Clear all answers</button>
        </div>
      </section>
    </div>
  );
}
