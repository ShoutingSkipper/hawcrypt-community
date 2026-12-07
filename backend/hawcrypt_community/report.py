"""PDF report of one self-assessment, built with fpdf2 drawing primitives (no browser needed).

Printed on white so it copies and prints cleanly; the dark band and lime accent carry the
HawCrypt identity. Every chart has its numbers printed next to it.
"""

from __future__ import annotations

import math
from datetime import datetime

from pathlib import Path

from fpdf import FPDF

from . import __version__
from .methodology import METHODOLOGY

LOGO = Path(__file__).with_name("assets") / "hawcrypt-logo.png"
INK = (17, 20, 26)
TEXT2 = (72, 80, 94)
MUTED = (120, 128, 142)
LINE = (224, 227, 233)
TINT = (245, 246, 248)
BAND = (6, 7, 8)  # matches the logo's black
BAND_TEXT = (196, 202, 212)
LIME = (154, 242, 89)  # logo green, used on the dark band
LIME_INK = (77, 124, 15)  # accent on white: 5.4:1 against white
WHITE = (255, 255, 255)
SEVERITY = {"high": (185, 74, 52), "medium": (176, 128, 20)}
# Ordinal ramp for answers, strongest to weakest, then neutral states.
ANSWER_RGB = {"full": (63, 98, 18), "substantial": (101, 163, 13), "partial": (163, 214, 84),
              "informal": (217, 236, 178), "none": (226, 229, 234), "unknown": (176, 182, 192),
              "na": (255, 255, 255), "unanswered": (255, 255, 255)}
ANSWER_SHORT = {"full": "Evidenced", "substantial": "Substantial", "partial": "Partial", "informal": "Informal",
                "none": "None", "unknown": "Unknown", "na": "N/A", "unanswered": "Unanswered"}

DISCLAIMER = (
    "This report summarises answers given by the organisation about itself. HawCrypt did not "
    "verify them. It is not a technical cryptographic inventory, a vulnerability assessment, a "
    "certification or a compliance attestation, and it does not show that any system is quantum-safe. "
    "Maturity bands are HawCrypt's own levels, not NIST categories."
)


def _t(text) -> str:
    """Core PDF fonts are latin-1; replace common typography with safe equivalents."""
    s = str(text)
    for a, b in {"–": "-", "—": "-", "‘": "'", "’": "'", "“": '"', "”": '"',
                 "…": "...", "•": "-", " ": " "}.items():
        s = s.replace(a, b)
    return s.encode("latin-1", "replace").decode("latin-1")


class _Doc(FPDF):
    stamp = ""

    def header(self):
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*MUTED)
        self.set_xy(16, 9)
        self.cell(120, 5, "HawCrypt Community  |  PQC readiness self-assessment")
        self.cell(0, 5, _t(self.stamp), align="R")
        self.set_draw_color(*LINE)
        self.line(16, 15, self.w - 16, 15)
        self.set_y(22)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(*MUTED)
        self.cell(0, 5, "Self-reported answers. Not a technical audit or certification.", align="L")
        self.set_x(16)
        self.cell(0, 5, f"Page {self.page_no()}", align="R")


class Report:
    L, W = 16, 178

    def __init__(self, when: datetime):
        self.pdf = _Doc(format="A4")
        self.pdf.stamp = when.strftime("%d %B %Y")
        self.pdf.set_auto_page_break(True, margin=18)
        self.pdf.set_margins(self.L, 22, self.L)
        self.when = when

    # ---------- primitives ----------

    def font(self, size, style="", color=INK):
        self.pdf.set_font("Helvetica", style, size)
        self.pdf.set_text_color(*color)

    def text(self, x, y, w, s, size=10, style="", color=INK, align="L", h=None):
        self.font(size, style, color)
        self.pdf.set_xy(x, y)
        self.pdf.multi_cell(w, h or size * 0.5, _t(s), align=align, new_x="LMARGIN", new_y="NEXT")
        return self.pdf.get_y()

    def box(self, x, y, w, h, fill=TINT, r=2.5, border=None):
        self.pdf.set_fill_color(*fill)
        if border:
            self.pdf.set_draw_color(*border)
            self.pdf.set_line_width(0.25)
        self.pdf.rect(x, y, w, h, style="DF" if border else "F", round_corners=True, corner_radius=r)

    def heading(self, title, sub=None):
        y = self.text(self.L, self.pdf.get_y(), self.W, title, 15, "B", h=7.5)
        if sub:
            y = self.text(self.L, y + 0.5, self.W, sub, 9.5, "", TEXT2, h=4.8)
        self.pdf.set_y(y + 5)

    def ensure(self, h):
        if self.pdf.get_y() + h > self.pdf.h - 20:
            self.pdf.add_page()

    # ---------- charts ----------

    def radar(self, cx, cy, r, domains):
        pdf = self.pdf
        n = len(domains)
        pts = lambda k: [(cx + k * r * math.sin(2 * math.pi * i / n), cy - k * r * math.cos(2 * math.pi * i / n))
                         for i in range(n)]
        pdf.set_line_width(0.2)
        pdf.set_draw_color(*LINE)
        for k in (0.25, 0.5, 0.75, 1.0):
            pdf.polygon(pts(k), style="D")
        for x, y in pts(1.0):
            pdf.line(cx, cy, x, y)
        values = [(d["score"] or 0) / 100 for d in domains]
        poly = [(cx + v * r * math.sin(2 * math.pi * i / n), cy - v * r * math.cos(2 * math.pi * i / n))
                for i, v in enumerate(values)]
        with pdf.local_context(fill_opacity=0.25):
            pdf.set_fill_color(*ANSWER_RGB["substantial"])
            pdf.polygon(poly, style="F")
        pdf.set_draw_color(*LIME_INK)
        pdf.set_line_width(0.6)
        pdf.polygon(poly, style="D")
        for (x, y), d in zip(pts(1.0), domains):
            pdf.set_fill_color(*LIME_INK)
            label = f"{d['id']}  {d['score']:.0f}" if d["score"] is not None else f"{d['id']}  -"
            dx = 0 if abs(x - cx) < 1 else (4 if x > cx else -30)
            dy = -6 if y < cy - r * 0.9 else 1
            self.text(x + dx - (13 if dx == 0 else 0), y + dy, 26, label, 8.5, "B", INK,
                      align="C" if dx == 0 else ("L" if dx > 0 else "R"))
        for x, y in poly:
            pdf.set_fill_color(*LIME_INK)
            pdf.ellipse(x - 0.9, y - 0.9, 1.8, 1.8, style="F")

    def bars(self, x, y, w, domains):
        """Domain name above a full-width bar, score at the right."""
        for d in domains:
            self.text(x, y, w - 14, d["name"], 8.5, "", INK)
            self.text(x + w - 14, y, 14, f"{d['score']:.0f}" if d["score"] is not None else "-", 9, "B", INK, "R")
            self.box(x, y + 5, w, 3, TINT, 1.5)
            if d["score"]:
                self.box(x, y + 5, max(1.5, w * d["score"] / 100), 3, ANSWER_RGB["substantial"], 1.5)
            y += 11
        return y

    def distribution(self, x, y, w, rows):
        for row in rows:
            total = sum(row["counts"].values()) or 1
            self.text(x, y, 62, row["name"], 9, "", INK)
            bx, bw = x + 64, w - 64
            cx = bx
            for k, n in row["counts"].items():
                if not n:
                    continue
                seg = bw * n / total
                self.pdf.set_fill_color(*ANSWER_RGB[k])
                self.pdf.set_draw_color(*LINE)
                self.pdf.set_line_width(0.2)
                self.pdf.rect(cx, y + 0.6, seg, 4, style="DF")
                if seg > 6:
                    self.text(cx, y + 0.9, seg, str(n), 7, "B", WHITE if k in {"full", "substantial"} else INK, "C")
                cx += seg
            y += 9
        keys = ["full", "substantial", "partial", "informal", "none", "unknown", "na", "unanswered"]
        step = w / len(keys)
        for i, k in enumerate(keys):
            lx = x + i * step
            self.pdf.set_fill_color(*ANSWER_RGB[k])
            self.pdf.set_draw_color(*LINE)
            self.pdf.rect(lx, y + 1, 3, 3, style="DF")
            self.text(lx + 4, y + 0.6, step - 4, ANSWER_SHORT[k], 7, "", TEXT2)
        return y + 8

    # ---------- pages ----------

    def cover(self, r, organisation):
        pdf = self.pdf
        pdf.add_page()
        pdf.set_fill_color(*BAND)
        pdf.rect(0, 0, pdf.w, 96, style="F")
        pdf.image(str(LOGO), x=self.L, y=14, h=13)  # 732 x 136 artwork, about 70 mm wide
        self.text(self.L + 73, 18.6, 40, "Community", 9, "", BAND_TEXT)
        self.text(self.L, 38, 170, "Post-quantum readiness self-assessment", 22, "B", WHITE, h=10)
        self.text(self.L, 52, 170, (organisation + "   |   " if organisation else "") +
                  f"Assessed {self.when:%d %B %Y}   |   Methodology {r['methodology_version']}", 10, "", BAND_TEXT)
        if r["overall_score"] is not None:
            line = (f"Overall readiness {r['overall_score']:.1f} of 100: {r['classification']}, "
                    f"based on {r['coverage'] * 100:.0f}% of questions answered.")
        else:
            line = ("Not enough questions were answered for a reliable score. Answer at least 80% of the "
                    "questions overall and half of each section.")
        self.text(self.L, 66, 170, line, 12, "", WHITE, h=6)

        y, gap = 106, 4
        w = (self.W - 3 * gap) / 4
        tiles = [("Readiness score", f"{r['overall_score']:.1f}" if r["overall_score"] is not None else "-", "out of 100"),
                 ("Maturity band", r["classification"] or "Incomplete", "HawCrypt level"),
                 ("Coverage", f"{r['coverage'] * 100:.0f}%", f"{r['totals']['answered']} of {r['totals']['questions']} answered"),
                 ("Confidence", r["confidence"].capitalize(), "from coverage")]
        for i, (label, value, sub) in enumerate(tiles):
            x = self.L + i * (w + gap)
            self.box(x, y, w, 30, WHITE, 2.5, LINE)
            self.text(x + 4, y + 4, w - 8, label, 8, "", TEXT2)
            self.text(x + 4, y + 10.5, w - 8, value, 16 if len(value) < 9 else 12, "B", INK, h=8)
            self.text(x + 4, y + 22, w - 8, sub, 7.5, "", MUTED)

        y = 146
        self.text(self.L, y, 90, "Domain maturity", 11, "B")
        self.radar(self.L + 44, y + 50, 32, r["domains"])
        self.text(self.L + 96, y, 82, "Domain scores", 11, "B")
        self.bars(self.L + 96, y + 9, 82, r["domains"])
        self.text(self.L + 96, y + 66, 82, "Weights: " + ", ".join(
            f"{d['id']} {d['weight'] * 100:.0f}%" for d in r["domains"]), 7.5, "", MUTED)
        self.text(self.L, 262, self.W, DISCLAIMER, 7.5, "", MUTED, h=3.8)

    def details(self, r):
        pdf = self.pdf
        pdf.add_page()
        self.heading("Results by domain", "Score, coverage and how each question was answered")
        y = pdf.get_y()
        self.box(self.L, y, self.W, 8, TINT, 2)
        for x, w, h in ((self.L + 3, 80, "Domain"), (self.L + 86, 20, "Weight"), (self.L + 108, 20, "Score"),
                        (self.L + 130, 46, "Answered / applicable")):
            self.text(x, y + 2.2, w, h, 8.5, "B", TEXT2)
        y += 10
        for d in r["domains"]:
            self.text(self.L + 3, y, 80, d["name"], 9.5)
            self.text(self.L + 86, y, 20, f"{d['weight'] * 100:.0f}%", 9.5, "", TEXT2)
            self.text(self.L + 108, y, 20, f"{d['score']:.1f}" if d["score"] is not None else "-", 9.5, "B")
            unk = f", {d['unknown']} unknown" if d["unknown"] else ""
            self.text(self.L + 130, y, 46, f"{d['answered']} / {d['applicable']}{unk}", 9.5, "", TEXT2)
            y += 7
            pdf.set_draw_color(*LINE)
            pdf.line(self.L, y - 1.5, self.L + self.W, y - 1.5)
        pdf.set_y(y + 6)
        self.text(self.L, pdf.get_y(), self.W, "Answer distribution", 11, "B")
        y = self.distribution(self.L, pdf.get_y() + 3, self.W, r["distribution"])
        pdf.set_y(y + 4)

    def findings(self, r):
        pdf = self.pdf
        self.ensure(60)
        self.heading("Strengths and gaps")
        if r["strengths"]:
            self.text(self.L, pdf.get_y(), self.W, "Strengths", 10.5, "B", LIME_INK)
            for s in r["strengths"][:8]:
                self.ensure(10)
                y = self.text(self.L + 3, pdf.get_y() + 1.5, self.W - 3, "- " + s["title"], 9.5, "", INK, h=4.6)
                pdf.set_y(self.text(self.L + 6, y, self.W - 6, s["detail"], 8.5, "", TEXT2, h=4.2))
        else:
            self.text(self.L, pdf.get_y(), self.W, "No domain scored 75 or more yet.", 9.5, "", TEXT2)
        pdf.set_y(pdf.get_y() + 4)
        self.text(self.L, pdf.get_y(), self.W, "Gaps", 10.5, "B", SEVERITY["high"])
        if not r["gaps"]:
            self.text(self.L, pdf.get_y() + 1, self.W, "No gaps were flagged by your answers.", 9.5, "", TEXT2)
        for g in r["gaps"]:
            self.ensure(14)
            y = pdf.get_y() + 1.5
            color = SEVERITY.get(g["severity"], MUTED)
            pdf.set_fill_color(*color)
            pdf.ellipse(self.L + 3, y + 1.4, 2, 2, style="F")
            y = self.text(self.L + 7, y, self.W - 7, f"{g['title']}  ({g['severity']})", 9.5, "B", INK, h=4.6)
            pdf.set_y(self.text(self.L + 7, y, self.W - 7, g["detail"], 8.5, "", TEXT2, h=4.2))
        pdf.set_y(pdf.get_y() + 6)

        self.ensure(40)
        self.heading("Prioritised recommendations", "Lowest-scoring domains first")
        if not r["recommendations"]:
            self.text(self.L, pdf.get_y(), self.W, "Every domain scored 75 or more.", 9.5, "", TEXT2)
        for i, rec in enumerate(r["recommendations"], 1):
            self.ensure(14)
            y = pdf.get_y()
            self.box(self.L, y, 7, 7, (236, 246, 220), 3.5)
            self.text(self.L, y + 1.4, 7, str(i), 9, "B", LIME_INK, "C")
            yy = self.text(self.L + 11, y, self.W - 11, rec["name"], 10, "B")
            pdf.set_y(self.text(self.L + 11, yy + 0.5, self.W - 11, rec["text"], 9, "", TEXT2, h=4.6) + 3)

    def method(self, r):
        pdf = self.pdf
        pdf.add_page()
        self.heading("How the score is calculated")
        m = METHODOLOGY
        scale = ", ".join(f"{v['label']} {v['score']}" for v in m["answers"].values() if v["score"] is not None)
        bands, lo = [], 0
        for upper, label in m["bands"]:
            bands.append(f"{label} {'0' if lo == 0 else 'above ' + str(lo)} to {upper}")
            lo = upper
        paras = [
            ("Answer scale", f"{scale}. 'Unknown' counts as unanswered: it lowers coverage, never the score. "
             f"'Not applicable' removes the question from the calculation and needs a written reason."),
            ("Domain score", "The weighted average of the answered, applicable questions in the domain."),
            ("Overall score", "The weighted average of the domain scores: " + ", ".join(
                f"{d['name']} {d['weight'] * 100:.0f}%" for d in m["domains"]) + "."),
            ("Coverage", f"A score is shown only when at least {m['coverage']['overall_min'] * 100:.0f}% of applicable "
             f"questions are answered overall and at least {m['coverage']['domain_min'] * 100:.0f}% in every domain."),
            ("Maturity bands", "; ".join(bands) + "."),
            ("Gaps", "Raised by specific answer combinations, whatever the overall score, for example no "
             "cryptographic inventory or no accountable owner."),
            ("What this is not", DISCLAIMER),
        ]
        for head, body in paras:
            self.ensure(16)
            y = self.text(self.L, pdf.get_y(), self.W, head, 10, "B")
            pdf.set_y(self.text(self.L, y + 0.5, self.W, body, 9, "", TEXT2, h=4.6) + 4)
        self.ensure(30)
        y = pdf.get_y() + 2
        self.box(self.L, y, self.W, 24, TINT, 2.5)
        self.text(self.L + 5, y + 4, self.W - 10, "Next step", 10, "B")
        self.text(self.L + 5, y + 10, self.W - 10, "A self-assessment shows how prepared the organisation is to "
                  "change its cryptography. To know what has to change, the next step is a technical inventory "
                  "of the cryptography in use: certificates, protocols, libraries and keys.", 9, "", TEXT2, h=4.6)
        self.text(self.L, pdf.h - 30, self.W, f"Generated by HawCrypt Community {__version__}. Methodology "
                  f"{m['version']}. Answers were not stored.", 7.5, "", MUTED)

    def output(self) -> bytes:
        return bytes(self.pdf.output())


def build_report(result: dict, answers: dict[str, str], organisation: str | None, when: datetime) -> bytes:
    r = Report(when)
    r.cover(result, organisation)
    r.details(result)
    r.findings(result)
    r.method(result)
    return r.output()
