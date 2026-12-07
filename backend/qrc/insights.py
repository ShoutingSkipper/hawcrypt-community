"""Presentation helpers derived from the answers. None of this changes the score.

The score, classification, coverage, risk flags and recommendations come only from
`scoring.score_assessment`. This module adds what the dashboard and report show next to it:
the answer distribution, strengths and the ordered list of areas to improve.
"""

from __future__ import annotations

from .methodology import METHODOLOGY
from .scoring import is_applicable, score_assessment

ANSWER_ORDER = ["full", "substantial", "partial", "informal", "none", "unknown", "na", "unanswered"]
STRONG_DOMAIN = 75.0
WEAK_DOMAIN = 50.0
# A domain is called a strength or a weakness only when enough of it was answered to say so.
MIN_COVERAGE = METHODOLOGY["coverage"]["domain_min"]


def distribution(answers: dict[str, str]) -> list[dict]:
    """Count of each answer per domain, including unanswered questions."""
    out = []
    for d in METHODOLOGY["domains"]:
        counts = dict.fromkeys(ANSWER_ORDER, 0)
        for q in d["questions"]:
            if not is_applicable(q, answers):
                continue
            counts[answers.get(q["id"], "unanswered")] += 1
        out.append({"domain": d["id"], "name": d["name"], "counts": counts})
    return out


def analyse(answers: dict[str, str]) -> dict:
    result = score_assessment(answers).to_dict()
    questions = {q["id"]: (q, d) for d in METHODOLOGY["domains"] for q in d["questions"]}
    strengths = [{"type": "domain", "domain": d["id"], "title": d["name"],
                  "detail": f"Scored {d['score']:.0f} of 100 from {d['answered']} answered questions."}
                 for d in sorted(result["domains"], key=lambda x: -(x["score"] or 0))
                 if d["score"] is not None and d["score"] >= STRONG_DOMAIN and d["coverage"] >= MIN_COVERAGE]
    strengths += [{"type": "question", "domain": questions[qid][1]["id"], "question": qid,
                   "title": questions[qid][0]["text"], "detail": "Answered as implemented and evidenced."}
                  for qid in sorted(questions) if answers.get(qid) == "full"][:6]
    gaps = [{"type": "flag", "severity": f["severity"], "title": f["title"], "detail": f["why"]}
            for f in sorted(result["risk_flags"], key=lambda f: f["severity"] != "high")]
    gaps += [{"type": "domain", "severity": "medium", "domain": d["id"], "title": d["name"],
              "detail": f"Scored {d['score']:.0f} of 100."}
             for d in sorted(result["domains"], key=lambda x: x["score"] if x["score"] is not None else -1)
             if d["score"] is not None and d["score"] < WEAK_DOMAIN and d["coverage"] >= MIN_COVERAGE]
    unknown = sum(1 for a in answers.values() if a == "unknown")
    answered = sum(1 for a in answers.values() if a in {"full", "substantial", "partial", "informal", "none"})
    return {**result, "distribution": distribution(answers), "strengths": strengths, "gaps": gaps,
            "totals": {"questions": len(questions), "answered": answered, "unknown": unknown,
                       "not_applicable": sum(1 for a in answers.values() if a == "na"),
                       "unanswered": len(questions) - len(answers)}}
