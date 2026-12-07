"""Methodology and scoring: every question, every answer type, weights, coverage and bands."""

import pytest

from hawcrypt_community.insights import analyse
from hawcrypt_community.methodology import METHODOLOGY
from hawcrypt_community.schemas import meaningful
from hawcrypt_community.scoring import INSUFFICIENT, classify, score_assessment

DOMAINS = METHODOLOGY["domains"]
ALL_IDS = [q["id"] for d in DOMAINS for q in d["questions"]]


def every(answer: str) -> dict[str, str]:
    return dict.fromkeys(ALL_IDS, answer)


def by_domain(**per_domain: str) -> dict[str, str]:
    return {q["id"]: per_domain[d["id"]] for d in DOMAINS for q in d["questions"]}


# ---------- the methodology is the one in the extraction brief ----------

def test_question_bank_and_weights_are_preserved():
    assert METHODOLOGY["version"] == "2.0.0"
    assert len(ALL_IDS) == 25 and len(set(ALL_IDS)) == 25
    assert [(d["name"], d["weight"]) for d in DOMAINS] == [
        ("Cryptographic visibility", 0.25), ("Infrastructure readiness", 0.25),
        ("Application and dependency readiness", 0.20), ("Data sensitivity and retention", 0.15),
        ("Governance and migration preparedness", 0.15)]
    assert sum(d["weight"] for d in DOMAINS) == pytest.approx(1.0)
    assert all(len(d["questions"]) == 5 and all(q["weight"] == 1.0 for q in d["questions"]) for d in DOMAINS)


def test_answer_scale_bands_and_coverage_rules_are_preserved():
    assert {k: v["score"] for k, v in METHODOLOGY["answers"].items()} == {
        "full": 100, "substantial": 75, "partial": 50, "informal": 25, "none": 0, "unknown": None, "na": None}
    assert METHODOLOGY["bands"] == [(20, "Initial"), (40, "Developing"), (60, "Intermediate"),
                                    (80, "Advanced"), (100, "Mature")]
    assert METHODOLOGY["coverage"] == {"overall_min": 0.80, "domain_min": 0.50}
    assert METHODOLOGY["na_min_justification"] == 10


# ---------- every question and every answer type ----------

@pytest.mark.parametrize("qid", ALL_IDS)
def test_every_question_moves_only_its_own_domain(qid):
    base = every("none")
    base[qid] = "full"
    r = score_assessment(base)
    domain = next(d for d in DOMAINS if any(q["id"] == qid for q in d["questions"]))
    for dr in r.domains:
        assert dr.score == (20.0 if dr.id == domain["id"] else 0.0)
    assert r.overall_score == pytest.approx(20.0 * domain["weight"], abs=0.05)


@pytest.mark.parametrize("answer,score,band", [
    ("full", 100.0, "Mature"), ("substantial", 75.0, "Advanced"), ("partial", 50.0, "Intermediate"),
    ("informal", 25.0, "Developing"), ("none", 0.0, "Initial")])
def test_each_scored_answer_type(answer, score, band):
    r = score_assessment(every(answer))
    assert r.overall_score == score and r.classification == band
    assert r.coverage == 1.0 and r.coverage_sufficient and r.confidence == "high"


def test_weighted_overall_score():
    r = score_assessment(by_domain(CV="full", IR="none", AR="partial", DR="substantial", GM="informal"))
    # 100*.25 + 0*.25 + 50*.20 + 75*.15 + 25*.15
    assert r.overall_score == 50.0 and r.classification == "Intermediate"
    assert [d.score for d in r.domains] == [100.0, 0.0, 50.0, 75.0, 25.0]


# ---------- unknown, unanswered and not applicable ----------

def test_unknown_lowers_coverage_not_score():
    answers = every("full")
    answers["CV01"] = "unknown"
    r = score_assessment(answers)
    cv = r.domains[0]
    assert cv.score == 100.0 and cv.answered == 4 and cv.unknown == 1 and cv.coverage == 0.8
    assert r.overall_score == 100.0 and r.coverage == 0.96


def test_unanswered_lowers_coverage_not_score():
    answers = every("partial")
    del answers["GM05"]
    r = score_assessment(answers)
    assert r.domains[4].score == 50.0 and r.domains[4].answered == 4 and r.coverage == 0.96


def test_not_applicable_is_left_out_of_the_denominator():
    answers = every("full")
    answers["IR02"] = "na"
    answers["IR03"] = "none"
    r = score_assessment(answers)
    ir = r.domains[1]
    assert ir.applicable == 4 and ir.answered == 4 and ir.score == 75.0  # (100*3 + 0) / 4


@pytest.mark.parametrize("text,ok", [
    ("We do not run any internal PKI", True),
    ("No HSMs in use", True),
    ("..........", False), ("1234567890", False), ("n/a", False), ("nope", False),
    ("aaaaaaaaaaaa", False), ("", False), ("   short  ", False)])
def test_not_applicable_needs_a_meaningful_justification(text, ok):
    assert meaningful(text) is ok


# ---------- coverage gate ----------

def test_insufficient_overall_coverage_shows_no_band():
    answers = {qid: "full" for qid in ALL_IDS[:19]}  # 19 of 25 = 76%
    r = score_assessment(answers)
    assert not r.coverage_sufficient and r.overall_score is None and r.classification is None
    assert r.message == INSUFFICIENT


def test_insufficient_domain_coverage_shows_no_band_even_above_80_percent():
    answers = every("full")
    for qid in ("GM01", "GM02", "GM03"):
        answers[qid] = "unknown"  # 22 of 25 = 88% overall, GM 2 of 5 = 40%
    r = score_assessment(answers)
    assert r.coverage == 0.88 and not r.coverage_sufficient and r.classification is None


def test_exactly_at_the_coverage_thresholds_is_enough():
    answers = every("full")
    for qid in ("CV01", "CV02", "IR01", "IR02", "AR01"):
        answers[qid] = "unknown"  # 20 of 25 = 80%; CV and IR at 60%
    assert score_assessment(answers).coverage_sufficient


# ---------- bands ----------

@pytest.mark.parametrize("score,band", [
    (0, "Initial"), (20, "Initial"), (20.1, "Developing"), (40, "Developing"), (40.1, "Intermediate"),
    (60, "Intermediate"), (60.1, "Advanced"), (80, "Advanced"), (80.1, "Mature"), (100, "Mature")])
def test_band_boundaries(score, band):
    assert classify(score, METHODOLOGY["bands"]) == band


# ---------- insights never contradict the score ----------

def test_insights_keep_the_engine_result_and_count_answers():
    answers = by_domain(CV="full", IR="none", AR="partial", DR="substantial", GM="informal")
    answers["AR01"] = "unknown"
    r = analyse(answers)
    assert r["overall_score"] == score_assessment(answers).overall_score
    assert r["totals"] == {"questions": 25, "answered": 24, "unknown": 1, "not_applicable": 0, "unanswered": 0}
    assert {s["title"] for s in r["strengths"] if s["type"] == "domain"} == {"Cryptographic visibility",
                                                                              "Data sensitivity and retention"}
    ar = next(d for d in r["distribution"] if d["domain"] == "AR")["counts"]
    assert ar["partial"] == 4 and ar["unknown"] == 1


def test_a_thinly_answered_domain_is_not_called_a_strength():
    r = analyse({"CV01": "full"})
    assert not [s for s in r["strengths"] if s["type"] == "domain"]
    assert not [g for g in r["gaps"] if g["type"] == "domain"]
