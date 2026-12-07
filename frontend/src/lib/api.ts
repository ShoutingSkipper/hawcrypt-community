"use client";

import { meaningful } from "./methodology";
import type { Answers } from "./store";

const NA_MIN = 10; // methodology 2.0.0; the API enforces the same rule

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function request(path: string, init?: RequestInit): Promise<Response> {
  const res = await fetch(`/api${path}`, init);
  if (!res.ok) {
    let message = res.status === 429 ? "Too many requests. Wait a minute and try again." : res.statusText;
    try {
      const body = await res.json();
      message = body.error?.message ?? body.detail ?? message;
    } catch {
      /* not JSON */
    }
    throw new ApiError(res.status, message);
  }
  return res;
}

export async function getJSON<T>(path: string): Promise<T> {
  return (await request(path)).json();
}

export async function postJSON<T>(path: string, body: unknown): Promise<T> {
  return (await request(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json();
}

/** Only answered questions are sent; justifications only for not applicable. A not-applicable
 *  answer without a meaningful reason is left out, so it counts as unanswered. */
export function payload(answers: Answers) {
  const usable = Object.entries(answers).filter(([, e]) => e?.answer && (e.answer !== "na" || meaningful(e.justification, NA_MIN)));
  return {
    answers: Object.fromEntries(usable.map(([id, e]) => [id, e.answer === "na"
      ? { answer: e.answer, justification: e.justification ?? "" } : { answer: e.answer }])),
  };
}

export async function downloadReport(answers: Answers, organisation: string) {
  const res = await request("/report", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...payload(answers), organisation: organisation.trim() || null }),
  });
  const url = URL.createObjectURL(await res.blob());
  const a = Object.assign(document.createElement("a"), { href: url, download: "pqc-readiness-assessment.pdf" });
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
