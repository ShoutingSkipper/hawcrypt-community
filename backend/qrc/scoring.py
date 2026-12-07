"""Deterministic readiness scoring, copied unchanged from the QuantumReady product.

Domain score  D = sum(score_q * w_q) / sum(w_q for answered applicable q)
Overall score R = sum(D_d * W_d)

Unknown answers count against coverage but never as zero.
Not-applicable answers leave the denominator entirely.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

from .methodology import get_methodology

INSUFFICIENT = "Insufficient assessment coverage to determine readiness."


@dataclass
class DomainResult:
    id: str
    name: str
    weight: float
    score: float | None
    applicable: int
    answered: int
    unknown: int
    coverage: float


@dataclass
class ScoreResult:
    methodology_version: str
    overall_score: float | None
    classification: str | None
    message: str | None
    coverage: float
    coverage_sufficient: bool
    confidence: str
    domains: list[DomainResult] = field(default_factory=list)
    risk_flags: list[dict] = field(default_factory=list)
    recommendations: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def is_applicable(question: dict, answers: dict[str, str]) -> bool:
    """Conditional questions only apply when their parent answer allows it."""
    dep = question.get("depends_on")
    if not dep:
        return True
    parent = answers.get(dep["question"])
    if parent is None:
        return True
    return parent not in dep["not_in"]


def classify(score: float, bands: list) -> str:
    for upper, label in bands:
        if score <= upper:
            return label
    return bands[-1][1]


def _matches(cond: dict, answers: dict[str, str]) -> bool:
    if "any" in cond:
        return any(_matches(c, answers) for c in cond["any"])
    if "all" in cond:
        return all(_matches(c, answers) for c in cond["all"])
    if "q" in cond:
        return answers.get(cond["q"]) in cond["in"]
    # v1 format: {question_id: [answers]} combined with AND
    return all(answers.get(qid) in allowed for qid, allowed in cond.items())


def evaluate_flags(answers: dict[str, str], rules: list[dict]) -> list[dict]:
    fired = []
    for rule in rules:
        if _matches(rule["when"], answers):
            fired.append({"id": rule["id"], "title": rule["title"], "severity": rule["severity"],
                          "why": rule.get("why", "")})
    return fired


def score_assessment(answers: dict[str, str], version: str | None = None) -> ScoreResult:
    m = get_methodology(version) if version else get_methodology()
    answer_scores = {k: v["score"] for k, v in m["answers"].items()}
    unknown_answers = {k for k, v in m["answers"].items() if v["score"] is None and k != "na"}

    domains: list[DomainResult] = []
    total_applicable = total_answered = 0

    for d in m["domains"]:
        num = den = 0.0
        applicable = answered = unknown = 0
        for q in d["questions"]:
            if not is_applicable(q, answers):
                continue
            a = answers.get(q["id"])
            if a == "na":
                continue
            applicable += 1
            if a is None:
                continue
            if a in unknown_answers:
                unknown += 1
                continue
            if a not in answer_scores:
                raise ValueError(f"Invalid answer {a!r} for {q['id']}")
            answered += 1
            num += answer_scores[a] * q["weight"]
            den += q["weight"]
        coverage = answered / applicable if applicable else 1.0
        domains.append(
            DomainResult(
                id=d["id"], name=d["name"], weight=d["weight"],
                score=round(num / den, 1) if den else None,
                applicable=applicable, answered=answered, unknown=unknown,
                coverage=round(coverage, 3),
            )
        )
        total_applicable += applicable
        total_answered += answered

    coverage = total_answered / total_applicable if total_applicable else 0.0
    cov_rules = m["coverage"]
    sufficient = coverage >= cov_rules["overall_min"] and all(
        dr.coverage >= cov_rules["domain_min"] for dr in domains
    )

    overall = classification = message = None
    if sufficient:
        # Domains with nothing applicable redistribute their weight.
        scored = [dr for dr in domains if dr.score is not None]
        wsum = sum(dr.weight for dr in scored)
        overall = round(sum(dr.score * dr.weight for dr in scored) / wsum, 1) if wsum else None
        classification = classify(overall, m["bands"]) if overall is not None else None
    else:
        message = INSUFFICIENT

    confidence = "high" if coverage >= 0.95 else "medium" if coverage >= 0.8 else "low"

    recs = []
    for dr in sorted(domains, key=lambda x: (x.score if x.score is not None else -1)):
        if dr.score is None or dr.score < 75:
            recs.append({"domain": dr.id, "name": dr.name,
                         "text": m["recommendations"][dr.id]})

    return ScoreResult(
        methodology_version=m["version"], overall_score=overall,
        classification=classification, message=message,
        coverage=round(coverage, 3), coverage_sufficient=sufficient,
        confidence=confidence, domains=domains,
        risk_flags=evaluate_flags(answers, m["risk_flags"]),
        recommendations=recs,
    )
