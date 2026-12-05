"""Bounded, exact parsing of typed maths answers (no eval).

Accepted forms: integers, decimals, fractions ``a/b``, mixed numbers ``2 1/3``,
optional leading minus sign, optional trailing ``%`` when the item allows it,
and thousands separators like ``1,000``. Everything is converted to an exact
``Fraction`` so mathematically equivalent forms compare equal (Charter §10:
never silently mark an equivalent answer wrong).
"""
import re
from fractions import Fraction
from math import gcd

MAX_LEN = 32
_INT = r"\d{1,7}"
_RE_MIXED = re.compile(rf"^(-)?\s*({_INT})\s+({_INT})\s*/\s*({_INT})$")
_RE_FRAC = re.compile(rf"^(-)?\s*({_INT})\s*/\s*({_INT})$")
_RE_DEC = re.compile(rf"^(-)?\s*({_INT})?(?:\.(\d{{1,6}}))?$")


def parse(raw, allow_percent=False):
    """Return a Fraction, or None if the text is not a supported number."""
    if not isinstance(raw, str):
        return None
    s = raw.strip().replace("−", "-").replace(" ", " ")
    if not s or len(s) > MAX_LEN:
        return None
    percent = False
    if s.endswith("%"):
        if not allow_percent:
            return None
        percent = True
        s = s[:-1].strip()
    if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", s):
        s = s.replace(",", "")
    value = None
    m = _RE_MIXED.match(s)
    if m:
        sign, whole, num, den = m.groups()
        if int(den) == 0:
            return None
        value = int(whole) + Fraction(int(num), int(den))
        value = -value if sign else value
    else:
        m = _RE_FRAC.match(s)
        if m:
            sign, num, den = m.groups()
            if int(den) == 0:
                return None
            value = Fraction(int(num), int(den))
            value = -value if sign else value
        else:
            m = _RE_DEC.match(s)
            if m and (m.group(2) or m.group(3)):
                sign, whole, frac = m.groups()
                value = Fraction(int(whole or 0)) + (Fraction(int(frac), 10 ** len(frac)) if frac else 0)
                value = -value if sign else value
    if value is None:
        return None
    return value / 100 if percent else value


def is_simplest_fraction_text(raw):
    """True when a typed fraction is already in lowest terms (or is a whole number)."""
    s = raw.strip()
    m = _RE_MIXED.match(s)
    if m:
        num, den = int(m.group(3)), int(m.group(4))
        return gcd(num, den) == 1 and num < den
    m = _RE_FRAC.match(s)
    if m:
        num, den = int(m.group(2)), int(m.group(3))
        return gcd(num, den) == 1
    return True


def fmt(value):
    """Human display of an exact value: whole numbers, else a/b (or mixed)."""
    value = Fraction(value)
    if value.denominator == 1:
        return str(value.numerator)
    sign = "-" if value < 0 else ""
    v = abs(value)
    whole, rest = divmod(v.numerator, v.denominator)
    if whole:
        return f"{sign}{whole} {rest}/{v.denominator}"
    return f"{sign}{v.numerator}/{v.denominator}"


def fmt_decimal(value, places=2):
    value = Fraction(value)
    q = round(float(value), places)
    text = f"{q:.{places}f}".rstrip("0").rstrip(".")
    return text or "0"
