"""Request validation. Every request is checked against the methodology before scoring."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .methodology import METHODOLOGY

AnswerKey = Literal["full", "substantial", "partial", "informal", "none", "unknown", "na"]
QUESTION_IDS = {q["id"] for d in METHODOLOGY["domains"] for q in d["questions"]}
NA_MIN = METHODOLOGY["na_min_justification"]
_WORD = re.compile(r"[^\W\d_]{2,}")


def meaningful(text: str | None) -> bool:
    """A not-applicable justification must be at least NA_MIN characters and contain at least
    two real words, so placeholders such as "..........", "n/a n/a" or "1234567890" are refused."""
    t = (text or "").strip()
    return len(t) >= NA_MIN and len(_WORD.findall(t)) >= 2


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: AnswerKey
    justification: str | None = Field(None, max_length=500)


class Assessment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    methodology_version: Literal["2.0.0"] = "2.0.0"
    answers: dict[str, Answer] = Field(default_factory=dict, max_length=len(QUESTION_IDS))

    @field_validator("answers")
    @classmethod
    def check(cls, answers: dict[str, Answer]) -> dict[str, Answer]:
        unknown = sorted(set(answers) - QUESTION_IDS)
        if unknown:
            raise ValueError(f"unknown question ids: {', '.join(unknown[:5])}")
        weak = sorted(q for q, a in answers.items() if a.answer == "na" and not meaningful(a.justification))
        if weak:
            raise ValueError(f"not applicable needs a justification of at least {NA_MIN} characters and "
                             f"two words: {', '.join(weak)}")
        return answers

    def plain(self) -> dict[str, str]:
        return {q: a.answer for q, a in self.answers.items()}


class ReportRequest(Assessment):
    # Printed on the report only; never stored or logged.
    organisation: str | None = Field(None, max_length=80)

    @field_validator("organisation")
    @classmethod
    def clean(cls, v: str | None) -> str | None:
        v = re.sub(r"[\x00-\x1f\x7f]", "", v or "").strip()
        return v or None


class ScanRequest(BaseModel):
    """Exactly one endpoint: one host name or IP address and one port."""
    model_config = ConfigDict(extra="forbid")
    target: str = Field(min_length=1, max_length=253)
    port: int = Field(ge=1, le=65535)
    protocol: Literal["tls", "ssh"] | None = None
    data_sensitivity: Literal["low", "medium", "high"] = "medium"
    authorised: bool

    @field_validator("authorised")
    @classmethod
    def must_confirm(cls, v: bool) -> bool:
        if not v:
            raise ValueError("confirm that you own or are authorised to test this endpoint")
        return v
