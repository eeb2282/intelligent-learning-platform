"""Deterministic answer checking and targeted feedback for maths items."""
from dataclasses import dataclass
from fractions import Fraction

from ilp_core.math_rules import score as engine_score

from .answers import fmt, is_simplest_fraction_text, parse
from .skills import MISCONCEPTIONS, MathItem

ENGINE_MESSAGES = MISCONCEPTIONS


@dataclass(frozen=True)
class Result:
    status: str  # correct | partial | incorrect | invalid
    code: str | None = None
    message: str = ""
    remediation: str | None = None
    engine_violations: tuple = ()

    @property
    def correct(self):
        return self.status == "correct"


def _from_code(status, code, extra=()):
    message, remediation = MISCONCEPTIONS.get(code, MISCONCEPTIONS["UNKNOWN_ERROR"])
    return Result(status, code, message, remediation, tuple(extra))


def check(item: MathItem, response: dict) -> Result:
    """``response`` keys: ``answer`` (text), ``path`` (list of ints), ``choice``, ``tick``."""
    if not isinstance(response, dict):
        return Result("invalid", message="Please give an answer.")
    if item.engine_item is not None:
        return _check_engine(item, response)
    raw = response.get("answer", "")
    value = parse(raw if isinstance(raw, str) else "", allow_percent=item.allow_percent)
    if value is None:
        return Result("invalid", message="I couldn't read that as a number. Try digits like 12, 3/4, 1 1/2 or 0.5.")
    if value == item.answer:
        if item.require_simplest and not is_simplest_fraction_text(raw):
            return _from_code("partial", "NOT_SIMPLEST")
        return Result("correct", message="Correct!")
    for wrong, code in item.misconceptions:
        if value == wrong:
            return _from_code("incorrect", code)
    return _from_code("incorrect", "UNKNOWN_ERROR")


def _check_engine(item, response):
    e = item.engine_item
    body = {}
    if "scalar" in e.components:
        if item.kind == "numberline_tick":
            tick = response.get("tick", response.get("answer", ""))
            body["scalar"] = str(tick).strip() if isinstance(tick, (str, int)) else ""
        else:
            raw = response.get("answer", "")
            body["scalar"] = raw if isinstance(raw, str) else ""
    if "path" in e.components:
        path = response.get("path")
        body["path"] = [int(x) for x in path] if isinstance(path, list) and all(
            isinstance(x, int) or (isinstance(x, str) and x.strip().isdigit()) for x in path) else None
    if "relation" in e.components:
        body["relation"] = response.get("choice")
    s = engine_score(e, body)
    if s.status == "invalid":
        what = "the jumps on the number line and a number answer" if "path" in e.components else (
            "one of the choices" if "relation" in e.components else "a whole number from 0 to 20")
        return Result("invalid", message=f"Please give {what}.")
    if s.status == "correct":
        return Result("correct", message="Correct!", engine_violations=s.violations)
    # Engine path/relation violations take priority; they are observed facts.
    for v in s.violations:
        if v != "UNKNOWN_ERROR":
            return _from_code("incorrect" if s.status == "incorrect" else "partial", v, s.violations)
    if "scalar" in body:
        value = parse(body["scalar"])
        for wrong, code in item.misconceptions:
            if value == wrong:
                return _from_code(s.status, code, s.violations)
    return _from_code(s.status, "UNKNOWN_ERROR", s.violations)


def answer_text(item: MathItem):
    if item.kind == "choice":
        return dict(item.choices).get(item.answer_choice, item.answer_choice)
    if item.display:
        return item.display
    return fmt(item.answer) if isinstance(item.answer, Fraction) else str(item.answer)
