"use client";

import type { AnswerKey } from "./methodology";

/**
 * Answers live only in this browser (localStorage). They are sent to the API to be scored or
 * turned into a PDF, and the API keeps nothing.
 */
export type Entry = { answer: AnswerKey; justification?: string };
export type Answers = Record<string, Entry>;
const KEY = "hawcrypt.assessment.v2";

export function loadAnswers(): Answers {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw).answers ?? {}) : {};
  } catch {
    return {};
  }
}

export function saveAnswers(answers: Answers) {
  try {
    localStorage.setItem(KEY, JSON.stringify({ answers, updatedAt: new Date().toISOString() }));
  } catch {
    /* storage disabled: answers last for this page only */
  }
}

export function clearAnswers() {
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* nothing stored */
  }
}
