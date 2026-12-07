/** Types for the API's methodology and score responses, and the answer scale order. */

export type AnswerKey = "full" | "substantial" | "partial" | "informal" | "none" | "unknown" | "na";
export const ANSWER_ORDER: AnswerKey[] = ["full", "substantial", "partial", "informal", "none", "unknown", "na"];
export const SCORED: AnswerKey[] = ["full", "substantial", "partial", "informal", "none"];

export interface Question { id: string; text: string; weight: number }
export interface Domain { id: string; name: string; weight: number; questions: Question[] }
export interface Methodology {
  version: string;
  answers: Record<AnswerKey, { label: string; score: number | null }>;
  domains: Domain[];
  bands: { upper: number; label: string }[];
  coverage: { overall_min: number; domain_min: number };
  na_min_justification: number;
}

export interface DomainResult {
  id: string; name: string; weight: number; score: number | null;
  applicable: number; answered: number; unknown: number; coverage: number;
}
export interface Insight { type: string; title: string; detail: string; severity?: string; domain?: string; question?: string }
export interface ScoreResult {
  methodology_version: string;
  overall_score: number | null;
  classification: string | null;
  message: string | null;
  coverage: number;
  coverage_sufficient: boolean;
  confidence: string;
  domains: DomainResult[];
  risk_flags: { id: string; title: string; severity: string; why: string }[];
  recommendations: { domain: string; name: string; text: string }[];
  distribution: { domain: string; name: string; counts: Record<string, number> }[];
  strengths: Insight[];
  gaps: Insight[];
  totals: { questions: number; answered: number; unknown: number; not_applicable: number; unanswered: number };
}

export const ANSWER_SHORT: Record<string, string> = {
  full: "Evidenced", substantial: "Substantial", partial: "Partial", informal: "Informal", none: "Not implemented",
  unknown: "Unknown", na: "Not applicable", unanswered: "Unanswered",
};

/** Same rule as the API: at least the minimum length and two real words. */
export function meaningful(text: string | undefined, min: number): boolean {
  const t = (text ?? "").trim();
  return t.length >= min && (t.match(/\p{L}{2,}/gu) ?? []).length >= 2;
}

export type Risk = "critical" | "high" | "medium" | "unknown" | "low" | "none";
export const RISK_LABEL: Record<Risk, string> = {
  critical: "Act now", high: "Plan replacement", medium: "Fix old setting", unknown: "Not determined",
  low: "Monitor", none: "Quantum-safe",
};
export interface ScanFinding {
  category: string; component: string; observation: string; algorithm: string; purpose: string;
  observation_type: string; confidence: string; quantum_risk: Risk; pqc_target: string | null;
  recommended_action: string; priority: string;
}
export interface ScanSummary {
  total: number; risk: Record<Risk, number>; quantum_vulnerable: number; pqc_key_exchange: boolean;
  headline: string; migration_targets?: string[];
}
export interface ScanResult {
  target: string; ip: string; port: number; protocol: "tls" | "ssh"; exposure: string; scanned_at: string;
  duration_seconds: number; reached: boolean; errors: string[]; summary: ScanSummary; findings: ScanFinding[];
  report_id: string;
}
export interface SavedReport { id: string; target: string; port: number; protocol: string; scanned_at: string; summary: ScanSummary }
