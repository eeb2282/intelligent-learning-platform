"""Number and calculation strand, Grades 1 to 6 (academy MA).

New skills extend the existing number skills in ``skills.py`` (M20-*, NB10, PV3,
MUL, DIV, FR_*, DEC_ADD, PCT, RATIO, ORD_OPS) so the strand is complete from
counting to 100 up to percentages and proportion.

Status: UNREVIEWED original content. Outcomes and sequence are aligned in intent
with Jordanian and international primary mathematics curricula; no textbook
questions are copied. Every answer key is computed, never typed by hand.

Exports
-------
* ``NUMBER_SKILLS``: tuple of new ``Skill`` objects (merge into ``skills.SKILLS``).
* ``NUMBER_MISCONCEPTIONS``: new codes -> (child-facing message, remediation skill or None).
  Items also use some existing codes from ``skills.MISCONCEPTIONS`` (e.g. ADDED_INSTEAD).
* ``NUMBER_CURRICULUM``: units (contract v0.3, ids ``MA-G<g>-N<nn>``) covering the new
  skills and the existing number skills of ``skills.py``.

Integration: ``skills.py`` imports this module at its very end, so this module
only imports names that ``skills.py`` defines before that point. Suggested::

    from .skills_number import NUMBER_SKILLS, NUMBER_MISCONCEPTIONS  # noqa: E402
    MISCONCEPTIONS.update(NUMBER_MISCONCEPTIONS)
    SKILLS.update({s.code: s for s in NUMBER_SKILLS})

All items are ``kind="number"`` built with ``skills._wrap`` (checker.py scores
non-engine items by parsing the typed answer); comparisons ask the learner to
type the larger or smaller value. Visual support is only attached in lesson and
practice modes.
"""
from fractions import Fraction
from math import floor, gcd

from .answers import fmt, parse
from .skills import NAMES, Skill, _wrap

STATUS = "unreviewed-original"
F = Fraction
SRC = ("Original item (number strand, Grades 1-6); outcomes and sequence aligned in intent with "
       "Jordanian and international primary mathematics curricula (unreviewed)")
PLACES = ("ones", "tens", "hundreds", "thousands", "ten thousands", "hundred thousands", "millions")
PLACE_VALUES = {1: "ones", 10: "tens", 100: "hundreds", 1000: "thousands", 10_000: "ten thousands",
                100_000: "hundred thousands", 1_000_000: "millions"}


# ------------------------------------------------------------------ helpers
def _mis(answer, *pairs):
    """Misconception pairs, dropping None, duplicates and anything equal to the answer."""
    ans, out = F(answer), {}
    for value, code in pairs:
        if value is None:
            continue
        value = F(value)
        if value == ans or value in out or parse(fmt(value)) != value:  # must be typeable to be detected
            continue
        out[value] = code
    return tuple(out.items())


def _vis(mode, visual):
    """Visual support only while learning (lesson/practice)."""
    return visual if mode in ("lesson", "practice") else None


def _nl(n, width=10):
    lo = max(0, n - width // 2)
    return {"type": "numberline", "min": lo, "max": lo + width, "mark": [n]}


def _neg(n):
    return f"−{-n}" if n < 0 else str(n)


def _dp(value):
    value, k = F(value), 0
    while (value * 10 ** k).denominator != 1 and k < 8:
        k += 1
    return k


def _fixed(value, dp):
    """Exact decimal text with exactly ``dp`` places (value must terminate within dp)."""
    q = F(value) * 10 ** dp
    q = int(q)
    s = str(abs(q)).rjust(dp + 1, "0")
    body = s[:-dp] + "." + s[-dp:] if dp else s
    return ("−" if q < 0 else "") + body


def _dec(value):
    return _fixed(value, _dp(value))


def _cols(n, w):
    return [int(c) for c in str(n).rjust(w, "0")]


def _no_carry_add(a, b):
    """Column addition with every carry dropped (leftmost column written in full)."""
    w = max(len(str(a)), len(str(b)))
    sums = [x + y for x, y in zip(_cols(a, w), _cols(b, w))]
    return int(str(sums[0]) + "".join(str(v % 10) for v in sums[1:]))


def _smaller_from_larger(a, b):
    w = len(str(a))
    return int("".join(str(abs(x - y)) for x, y in zip(_cols(a, w), _cols(b, w))))


def _borrow_not_reduced(a, b):
    w = len(str(a))
    return int("".join(str(x - y if x >= y else x + 10 - y) for x, y in zip(_cols(a, w), _cols(b, w))))


def _mul_forgot_carry(a, m):
    ds = [int(c) for c in str(a)]
    return int(str(ds[0] * m) + "".join(str(d * m % 10) for d in ds[1:]))


def _div_no_carry(n, d):
    s = "".join(str(int(c) // d) for c in str(n)).lstrip("0")
    return int(s) if s else 0


def _drop_zeros(n):
    s = str(n).replace("0", "")
    return int(s) if s else None


def _add_steps(a, b):
    w = max(len(str(a)), len(str(b)))
    da, db = _cols(a, w)[::-1], _cols(b, w)[::-1]
    carry, steps = 0, ["Line up the ones under the ones, then add each column from the right."]
    for i in range(w):
        s = da[i] + db[i] + carry
        extra = " + 1 carried" if carry else ""
        if s >= 10:
            steps.append(f"{PLACES[i].capitalize()}: {da[i]} + {db[i]}{extra} = {s}. Write {s % 10}, carry 1.")
        else:
            steps.append(f"{PLACES[i].capitalize()}: {da[i]} + {db[i]}{extra} = {s}. Write {s}.")
        carry = s // 10
    if carry:
        steps.append(f"Write the carried 1 in the {PLACES[w]} place.")
    steps.append(f"So {a} + {b} = {a + b}.")
    return tuple(steps)


def _sub_steps(a, b):
    w = len(str(a))
    top, db = _cols(a, w)[::-1], _cols(b, w)[::-1]
    steps = ["Line up the ones under the ones, then subtract each column from the right."]
    for i in range(w):
        name = PLACES[i].capitalize()
        if top[i] < db[i]:
            j = i + 1
            while top[j] == 0:
                j += 1
            top[j] -= 1
            for k in range(i + 1, j):
                top[k] = 9
            before = top[i]
            top[i] += 10
            note = f"exchange 1 from the {PLACES[j]}" + (" (the zeros on the way become 9s)" if j > i + 1 else "")
            steps.append(f"{name}: {before} is less than {db[i]}, so {note}: {top[i]} − {db[i]} = {top[i] - db[i]}.")
        else:
            steps.append(f"{name}: {top[i]} − {db[i]} = {top[i] - db[i]}.")
    steps.append(f"So {a} − {b} = {a - b}.")
    return tuple(steps)


def _div_steps(n, d):
    r, steps = 0, []
    for ch in str(n):
        cur = r * 10 + int(ch)
        q, r = divmod(cur, d)
        steps.append(f"{cur} ÷ {d} = {q}" + (f" remainder {r}; carry the {r} to the next digit." if r else "."))
    steps.append(f"So {n} ÷ {d} = {n // d}.")
    return tuple(steps)


def _round_int(n, place):
    return (n + place // 2) // place * place


def _round_frac(x, step):
    return F(floor(F(x) / step + F(1, 2))) * step


def _ordinal(n):
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _is_prime(n):
    return n > 1 and all(n % p for p in range(2, int(n ** 0.5) + 1))


def _factors(n):
    return [k for k in range(1, n + 1) if n % k == 0]


_ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
         "sixteen seventeen eighteen nineteen").split()
_TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")


def _words_below_100(n):
    if n < 20:
        return _ONES[n]
    return _TENS[n // 10] + (f"-{_ONES[n % 10]}" if n % 10 else "")


def _words_below_1000(n):
    h, r = divmod(n, 100)
    if not h:
        return _words_below_100(r)
    return f"{_ONES[h]} hundred" + (f" and {_words_below_100(r)}" if r else "")


def _words(n):
    m, rest = divmod(n, 1_000_000)
    t, r = divmod(rest, 1000)
    parts = []
    if m:
        parts.append(f"{_words_below_1000(m)} million")
    if t:
        parts.append(f"{_words_below_1000(t)} thousand")
    if r:
        parts.append(("and " if parts and r < 100 else "") + _words_below_1000(r))
    return " ".join(parts)


def _d(family, prompt, answer, hints, solution, mis=(), visual=None, display=None, simplest=False):
    assert len(hints) == 3
    return dict(family=family, prompt=prompt, answer=F(answer), hints=tuple(hints), solution=tuple(solution),
                misconceptions=mis, visual=visual, display=display, require_simplest=simplest)


# ============================================================ GRADE 1 (early)
def _count100(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("after", "before", "ten_more", "ten_less", "skip", "between"))
    if form == "after":
        n = rng.randint(9, 99)
        ans = n + 1
        prompt = (f"{nm} has just read page {n} of a story book. Which page comes next?" if t
                  else f"What number comes just after {n}?")
        mis = _mis(ans, (n - 1, "BEFORE_AFTER_SWAP"))
        hints = ("'Just after' means one more.", f"Start at {n} and count on one.",
                 "The ones digit is 9, so the next number starts a new ten." if n % 10 == 9
                 else f"Only the ones digit of {n} changes.")
        sol = (f"Start at {n}.", f"One more than {n} is {ans}.")
        fam, vis = f"CNT:after:{n}", _nl(n)
    elif form == "before":
        n = rng.randint(11, 100)
        ans = n - 1
        prompt = (f"{nm} counts down for a race: {n + 2}, {n + 1}, {n}, ... What number comes next?" if t
                  else f"What number comes just before {n}?")
        mis = _mis(ans, (n + 1, "BEFORE_AFTER_SWAP"))
        hints = ("'Just before' means one less.", f"Start at {n} and count back one.",
                 "The ones digit is 0, so you go back into the ten before." if n % 10 == 0
                 else f"Only the ones digit of {n} changes.")
        sol = (f"Start at {n}.", f"One less than {n} is {ans}.")
        fam, vis = f"CNT:before:{n}", _nl(n)
    elif form == "ten_more":
        n = rng.randint(1, 89)
        ans = n + 10
        prompt = (f"{nm} has {n} marbles and is given a bag of 10 more. How many marbles now?" if t
                  else f"What is 10 more than {n}?")
        mis = _mis(ans, (n + 1, "ONE_NOT_TEN"))
        hints = ("10 more means one more ten.", "The tens digit goes up by one.", "The ones digit stays the same.")
        sol = (f"{n} has {n // 10} tens and {n % 10} ones.", f"One more ten: {ans // 10} tens and {n % 10} ones = {ans}.")
        fam, vis = f"CNT:ten_more:{n}", None
    elif form == "ten_less":
        n = rng.randint(11, 99)
        ans = n - 10
        prompt = (f"A bus has {n} passengers. 10 get off. How many passengers are still on the bus?" if t
                  else f"What is 10 less than {n}?")
        mis = _mis(ans, (n - 1, "ONE_NOT_TEN"))
        hints = ("10 less means one ten fewer.", "The tens digit goes down by one.", "The ones digit stays the same.")
        sol = (f"{n} has {n // 10} tens and {n % 10} ones.", f"One ten fewer: {ans // 10} tens and {n % 10} ones = {ans}.")
        fam, vis = f"CNT:ten_less:{n}", None
    elif form == "skip":
        k = rng.choice((2, 5, 10))
        s = k * rng.randint(0, 100 // k - 3)
        seq = (s, s + k, s + 2 * k)
        ans = s + 3 * k
        prompt = (f"{nm} counts coins in {k}s: {seq[0]}, {seq[1]}, {seq[2]}. What does {nm} say next?" if t
                  else f"Count in {k}s: {seq[0]}, {seq[1]}, {seq[2]}, ? What comes next?")
        mis = _mis(ans, (seq[2] + 1, "SKIP_BY_ONE"))
        hints = ("Look at how much the numbers grow each time.", f"Each number is {k} more than the one before.",
                 f"Add {k} to {seq[2]}.")
        sol = (f"The numbers go up by {k}.", f"{seq[2]} + {k} = {ans}.")
        fam, vis = f"CNT:skip{k}:{s}", None
    else:
        a = rng.randint(10, 97)
        ans = a + 1
        prompt = (f"Two houses on a street are numbered {a} and {a + 2}. What number is the house between them?" if t
                  else f"Which number is between {a} and {a + 2}?")
        mis = ()
        hints = ("There is only one whole number in the gap.", f"It is one more than {a}.", f"It is one less than {a + 2}.")
        sol = (f"{a}, {ans}, {a + 2}: the number between is {ans}.",)
        fam, vis = f"CNT:between:{a}", _nl(a + 1)
    return _d(fam, prompt, ans, hints, sol, mis, _vis(mode, vis))


def _pv100(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("tens", "ones", "value", "compose", "partition"))
    n = rng.randint(11, 99) if form != "partition" else rng.choice([x for x in range(11, 100) if x % 10])
    tens, ones = divmod(n, 10)
    vis = {"type": "array", "rows": tens, "cols": 10}
    if form == "tens":
        ans = tens
        prompt = (f"{nm} has {n} dates and packs them in bags of 10. How many full bags can {nm} make?" if t
                  else f"How many tens are in {n}?")
        mis = _mis(ans, (ones, "PLACE_SWAP"))
        hints = ("A two-digit number is made of tens and ones.", "The first digit tells you the tens.",
                 f"{n} = {tens * 10} + {ones}.")
        sol = (f"{n} = {tens} tens and {ones} ones.", f"So there are {tens} tens.")
    elif form == "ones":
        ans = ones
        prompt = (f"{nm} has {n} dates and packs them in bags of 10. How many dates are left over?" if t
                  else f"{n} = ? tens and ? ones. How many ones?")
        mis = _mis(ans, (tens, "PLACE_SWAP"))
        hints = ("The last digit tells you the ones.", f"Take away the full tens: {n} − {tens * 10}.",
                 f"{n} = {tens * 10} + ?")
        sol = (f"{n} = {tens} tens and {ones} ones.", f"So there are {ones} ones left over.")
    elif form == "value":
        ans = tens * 10
        prompt = (f"A bus is number {n}. What is the tens digit of {n} worth?" if t
                  else f"In {n}, what is the tens digit worth?")
        mis = _mis(ans, (tens, "DIGIT_NOT_VALUE"))
        hints = ("The tens digit is the first digit.", "Each ten is worth 10.", f"{tens} tens = {tens} × 10.")
        sol = (f"The tens digit of {n} is {tens}.", f"{tens} tens are worth {ans}.")
    elif form == "compose":
        ans = n
        prompt = (f"{nm} has {tens} bags of 10 olives and {ones} loose olives. How many olives altogether?" if t
                  else f"{tens} tens and {ones} ones make what number?")
        mis = _mis(ans, (ones * 10 + tens if ones else None, "PLACE_SWAP"), (tens + ones, "PV_ADDED_DIGITS"))
        hints = ("Tens are written first, then ones.", f"{tens} tens = {tens * 10}.", f"{tens * 10} + {ones} = ?")
        sol = (f"{tens} tens = {tens * 10}.", f"{tens * 10} + {ones} = {n}.")
    else:
        ans = tens * 10
        prompt = (f"There are {n} pencils. Some are in full boxes of ten and {ones} are loose. How many pencils are in the boxes?"
                  if t else f"{n} = ? + {ones}")
        mis = _mis(ans, (tens, "DIGIT_NOT_VALUE"))
        hints = ("Split the number into tens and ones.", f"The ones part is {ones}.", f"{n} − {ones} = ?")
        sol = (f"{n} = {tens} tens and {ones} ones.", f"{tens} tens = {ans}, so {n} = {ans} + {ones}.")
    return _d(f"PV2:{form}:{n}", prompt, ans, hints, sol, mis,
              _vis(mode, vis if form in ("tens", "compose", "value") else None))


def _two_digit_pair(rng):
    a = rng.randint(12, 98)
    if rng.random() < 0.4 and a % 10 and a % 10 != a // 10:
        return a, (a % 10) * 10 + a // 10
    b = rng.randint(10, 99)
    while b == a:
        b = rng.randint(10, 99)
    return a, b


def _compare100(item_id, mode, rng):
    t = mode == "transfer"
    n1, n2 = rng.sample(NAMES, 2)
    form = rng.choice(("larger", "smaller", "largest3", "smallest3", "middle3"))
    hints = ("Compare the tens digits first.", "If the tens digits are the same, compare the ones.", "")
    if form in ("larger", "smaller"):
        a, b = _two_digit_pair(rng)
        big = form == "larger"
        ans, other = (max(a, b), min(a, b)) if big else (min(a, b), max(a, b))
        ones_choice = other if ((other % 10 > ans % 10) if big else (other % 10 < ans % 10)) else None
        mis = _mis(ans, (ones_choice, "COMPARED_ONES"), (other, "COMPARE_REVERSED"))
        word = "higher" if big else "lower"
        prompt = (f"{n1} scored {a} points and {n2} scored {b} points. Type the {word} score." if t
                  else f"Which is {'larger' if big else 'smaller'}: {a} or {b}? Type it.")
        hints = (hints[0], hints[1], f"{a} has {a // 10} tens; {b} has {b // 10} tens.")
        sol = (f"{a} has {a // 10} tens and {a % 10} ones; {b} has {b // 10} tens and {b % 10} ones.",
               f"So {max(a, b)} > {min(a, b)}, and the {'larger' if big else 'smaller'} number is {ans}.")
        nums = (a, b)
    else:
        nums = tuple(rng.sample(range(10, 100), 3))
        srt = sorted(nums)
        listed = ", ".join(str(x) for x in nums)
        if form == "middle3":
            ans = srt[1]
            mis = ()
            prompt = (f"Three classes collected {listed} bottle tops. Put them in order. Which number is in the middle?" if t
                      else f"Order {listed} from smallest to largest. Which number is in the middle?")
        else:
            big = form == "largest3"
            ans = srt[-1] if big else srt[0]
            by_ones = sorted(nums, key=lambda x: x % 10)
            ones_choice = by_ones[-1] if big else by_ones[0]
            mis = _mis(ans, (ones_choice, "COMPARED_ONES"), (srt[0] if big else srt[-1], "COMPARE_REVERSED"))
            prompt = (f"Three classes collected {listed} bottle tops. Type the {'largest' if big else 'smallest'} number." if t
                      else f"Which is the {'largest' if big else 'smallest'}: {listed}? Type it.")
        hints = (hints[0], hints[1], "Write them in order: " + " < ".join(["?"] * 3) + ".")
        sol = (f"Compare tens first: {', '.join(f'{x} has {x // 10} tens' for x in nums)}.",
               "In order: " + " < ".join(str(x) for x in srt) + ".", f"The answer is {ans}.")
    return _d(f"CMP:{form}:{'-'.join(str(x) for x in nums)}", prompt, ans, hints, sol, mis)


def _doubles(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("double", "half", "near_plus", "near_minus"))
    if form == "double":
        n = rng.randint(2, 20)
        ans = 2 * n
        prompt = (f"{nm} has {n} dates in each hand. How many dates altogether?" if t else f"Double {n} = ?")
        mis = _mis(ans, (n + 2, "DOUBLE_HALF_TWO"), (F(n, 2), "HALF_DOUBLE_SWAP"))
        hints = ("Double means two lots of the same number.", f"Double {n} = {n} + {n}.",
                 f"Double the tens and the ones: {n // 10 * 10} and {n % 10}." if n >= 10 else f"Count on {n} from {n}.")
        sol = (f"Double {n} = {n} + {n}.", f"{n} + {n} = {ans}.")
        vis = {"type": "array", "rows": 2, "cols": n}
    elif form == "half":
        n = rng.randint(2, 20)
        ans = n
        prompt = (f"{nm} shares {2 * n} grapes equally with a brother. How many grapes does each get?" if t
                  else f"Half of {2 * n} = ?")
        mis = _mis(ans, (4 * n, "HALF_DOUBLE_SWAP"), (2 * n - 2, "DOUBLE_HALF_TWO"))
        hints = ("Half means two equal parts.", f"Which number doubled makes {2 * n}?", f"? + ? = {2 * n}, with both the same.")
        sol = (f"{n} + {n} = {2 * n}.", f"So half of {2 * n} is {n}.")
        vis = {"type": "array", "rows": 2, "cols": n}
    else:
        n = rng.randint(3, 15)
        step = 1 if form == "near_plus" else -1
        m = n + step
        ans = n + m
        prompt = (f"{nm} reads {n} pages on Saturday and {m} pages on Sunday. How many pages altogether?" if t
                  else f"{n} + {m} = ?")
        mis = _mis(ans, (2 * n, "NEAR_DOUBLE_SLIP"), (2 * m, "NEAR_DOUBLE_SLIP"))
        hints = ("The two numbers are next to each other: use a double.", f"Double {n} = {2 * n}.",
                 f"{m} is one {'more' if step > 0 else 'less'} than {n}, so {'add' if step > 0 else 'take away'} 1.")
        sol = (f"Double {n} = {2 * n}.", f"{n} + {m} = {2 * n} {'+' if step > 0 else '−'} 1 = {ans}.")
        vis = None
    return _d(f"DBL:{form}:{n}", prompt, ans, hints, sol, mis, _vis(mode, vis))


_THINGS = ("stickers", "olives", "marbles", "shells", "beads", "dates", "pencils", "cards")


def _story_add(nm, a, b, thing):
    return f"{nm} has {a} {thing} and gets {b} more. How many {thing} does {nm} have now?"


def _story_sub(nm, a, b, thing):
    return f"{nm} has {a} {thing} and gives away {b}. How many {thing} are left?"


def _add_sub_tens(item_id, mode, rng):
    t, nm, thing = mode == "transfer", rng.choice(NAMES), rng.choice(_THINGS)
    form = rng.choice(("tens_add", "tens_sub", "add_ones", "sub_ones", "add_tens", "sub_tens"))
    if form == "tens_add":
        x = rng.randint(1, 8)
        y = rng.randint(1, 9 - x)
        a, b, op = 10 * x, 10 * y, "+"
        mis = ((F(x + y), "TENS_DROPPED_ZERO"),)
        hints = ("Count in tens.", f"{a} is {x} tens and {b} is {y} tens.", f"{x} tens + {y} tens = ? tens.")
    elif form == "tens_sub":
        x = rng.randint(2, 9)
        y = rng.randint(1, x - 1)
        a, b, op = 10 * x, 10 * y, "−"
        mis = ((F(x - y), "TENS_DROPPED_ZERO"), (F(a + b), "ADDED_INSTEAD"))
        hints = ("Count back in tens.", f"{a} is {x} tens and {b} is {y} tens.", f"{x} tens − {y} tens = ? tens.")
    elif form == "add_ones":
        a = rng.choice([v for v in range(11, 99) if v % 10 <= 8])
        b = rng.randint(1, 9 - a % 10)
        op = "+"
        mis = ((F(a + 10 * b), "ONES_AS_TENS"),)
        hints = ("Add the ones to the ones.", f"The tens digit of {a} stays the same.", f"{a % 10} + {b} = ?")
    elif form == "sub_ones":
        a = rng.choice([v for v in range(11, 100) if v % 10 >= 1])
        b = rng.randint(1, a % 10)
        op = "−"
        mis = ((F(a - 10 * b), "ONES_AS_TENS"), (F(a + b), "ADDED_INSTEAD"))
        hints = ("Take the ones from the ones.", f"The tens digit of {a} stays the same.", f"{a % 10} − {b} = ?")
    elif form == "add_tens":
        a = rng.randint(11, 79)
        b = 10 * rng.randint(1, (99 - a) // 10)
        op = "+"
        mis = ((F(a + b // 10), "TENS_AS_ONES"),)
        hints = ("Add the tens to the tens.", f"{b} is {b // 10} tens.", f"The ones digit of {a} stays the same.")
    else:
        a = rng.randint(21, 99)
        b = 10 * rng.randint(1, a // 10 - 1)
        op = "−"
        mis = ((F(a - b // 10), "TENS_AS_ONES"), (F(a + b), "ADDED_INSTEAD"))
        hints = ("Take the tens from the tens.", f"{b} is {b // 10} tens.", f"The ones digit of {a} stays the same.")
    ans = a + b if op == "+" else a - b
    prompt = (_story_add(nm, a, b, thing) if op == "+" else _story_sub(nm, a, b, thing)) if t else f"{a} {op} {b} = ?"
    sol = (f"{a} = {a // 10} tens and {a % 10} ones; {b} = {b // 10} tens and {b % 10} ones.",
           f"Tens: {a // 10} {op} {b // 10} = {ans // 10}. Ones: {a % 10} {op} {b % 10} = {ans % 10}.",
           f"So {a} {op} {b} = {ans}.")
    return _d(f"AST:{form}:{a}{op}{b}", prompt, ans, hints, sol, _mis(ans, *mis))


# ============================================================ GRADE 2 (early)
def _bridge10(item_id, mode, rng):
    t, nm, thing = mode == "transfer", rng.choice(NAMES), rng.choice(_THINGS)
    if rng.random() < 0.5:
        a = rng.choice([v for v in range(12, 92) if v % 10 >= 2])
        b = rng.randint(11 - a % 10, 9)
        nt = (a // 10 + 1) * 10
        k = nt - a
        ans = a + b
        prompt = _story_add(nm, a, b, thing) if t else f"{a} + {b} = ?"
        mis = _mis(ans, ((a // 10) * 10 + (a % 10 + b) % 10, "NO_CARRY"), (ans - 1, "OFF_BY_ONE_COUNT"),
                   (ans + 1, "OFF_BY_ONE_COUNT"))
        hints = ("Make the next ten first.", f"{a} needs {k} more to reach {nt}. Split {b} into {k} and {b - k}.",
                 f"{a} + {k} = {nt}, then {nt} + {b - k}.")
        sol = (f"Split {b} into {k} + {b - k}.", f"{a} + {k} = {nt}.", f"{nt} + {b - k} = {ans}.")
        lo = (a // 10) * 10
        vis = {"type": "numberline", "min": lo, "max": lo + 20, "mark": [a, nt]}
        fam = f"BR:{a}+{b}"
    else:
        a = rng.choice([v for v in range(21, 100) if v % 10 <= 7])
        b = rng.randint(a % 10 + 1, 9)
        pt = (a // 10) * 10
        k = a - pt
        ans = a - b
        prompt = _story_sub(nm, a, b, thing) if t else f"{a} − {b} = ?"
        mis = _mis(ans, (pt + (b - a % 10), "SMALLER_FROM_LARGER"), (a + b, "ADDED_INSTEAD"),
                   (ans - 1, "OFF_BY_ONE_COUNT"), (ans + 1, "OFF_BY_ONE_COUNT"))
        hints = ("Go back to the ten first.", f"{a} − {k} = {pt}. Split {b} into {k} and {b - k}.",
                 f"{pt} − {b - k} = ?")
        sol = (f"Split {b} into {k} + {b - k}.", f"{a} − {k} = {pt}.", f"{pt} − {b - k} = {ans}.")
        vis = {"type": "numberline", "min": pt - 10, "max": pt + 10, "mark": [a, pt]}
        fam = f"BR:{a}-{b}"
    return _d(fam, prompt, ans, hints, sol, mis, _vis(mode, vis))


def _add2d(item_id, mode, rng):
    t, nm, thing = mode == "transfer", rng.choice(NAMES), rng.choice(_THINGS)
    at = rng.randint(1, 7)
    bt = rng.randint(1, 8 - at)
    if rng.random() < 0.75:
        ao = rng.randint(1, 9)
        bo = rng.randint(10 - ao, 9)
    else:
        ao = rng.randint(0, 8)
        bo = rng.randint(0, 9 - ao)
    a, b = 10 * at + ao, 10 * bt + bo
    ans = a + b
    prompt = (f"On a trip to Petra there are {a} children and {b} adults. How many people altogether?" if t and rng.random() < 0.5
              else _story_add(nm, a, b, thing) if t else f"{a} + {b} = ?")
    carry = ao + bo >= 10
    mis = _mis(ans, (_no_carry_add(a, b), "NO_CARRY"),
               (int(f"{at + bt}{ao + bo}") if carry else None, "WROTE_BOTH_DIGITS"))
    hints = ("Add the ones first, then the tens.", f"Ones: {ao} + {bo} = {ao + bo}." +
             (" That is 10 or more, so carry a ten." if carry else ""), f"Tens: {at} + {bt}" + (" + 1 carried." if carry else "."))
    sol = _add_steps(a, b)
    return _d(f"A2:{min(a, b)}+{max(a, b)}", prompt, ans, hints, sol, mis)


def _sub2d(item_id, mode, rng):
    t, nm, thing = mode == "transfer", rng.choice(NAMES), rng.choice(_THINGS)
    at = rng.randint(2, 9)
    bt = rng.randint(1, at - 1)
    if rng.random() < 0.75:
        ao = rng.randint(0, 8)
        bo = rng.randint(ao + 1, 9)
    else:
        ao = rng.randint(1, 9)
        bo = rng.randint(0, ao)
    a, b = 10 * at + ao, 10 * bt + bo
    ans = a - b
    prompt = _story_sub(nm, a, b, thing) if t else f"{a} − {b} = ?"
    mis = _mis(ans, (_smaller_from_larger(a, b), "SMALLER_FROM_LARGER"),
               (_borrow_not_reduced(a, b), "BORROW_NOT_REDUCED"), (a + b, "ADDED_INSTEAD"))
    ex = ao < bo
    hints = ("Subtract the ones first, then the tens.",
             f"Can you take {bo} from {ao}? " + ("No, so exchange 1 ten for 10 ones." if ex else "Yes."),
             f"Ones: {ao + 10 if ex else ao} − {bo}. Tens: {at - 1 if ex else at} − {bt}.")
    return _d(f"S2:{a}-{b}", prompt, ans, hints, _sub_steps(a, b), mis)


def _mul2510(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    k = rng.choice((2, 5, 10))
    n = rng.randint(1, 12)
    form = rng.choice(("times", "groups", "missing"))
    if form == "missing":
        ans = n
        prompt = (f"{nm} puts {n * k} pencils into boxes of {k}. How many boxes are filled?" if t
                  else f"? × {k} = {n * k}")
        mis = _mis(ans, (n * k - k, "DIV_SUBTRACTED"), (n * k * k, "DIV_MULTIPLIED"))
        hints = (f"Count in {k}s until you reach {n * k}.", "Count how many jumps you made.", f"How many {k}s make {n * k}?")
        sol = (f"Counting in {k}s: " + ", ".join(str(k * i) for i in range(1, n + 1)) + ".", f"That is {n} jumps, so {n} × {k} = {n * k}.")
        vis = None
    else:
        ans = n * k
        prompt = (f"There are {n} plates with {k} dates on each plate. How many dates altogether?" if t
                  else (f"{n} × {k} = ?" if form == "times" else f"{n} groups of {k}: how many altogether?"))
        mis = _mis(ans, (n + k, "MUL_ADDED"), (ans - k, "MUL_GROUP_SLIP"), (ans + k, "MUL_GROUP_SLIP"))
        hints = (f"{n} × {k} means {n} groups of {k}.", f"Count in {k}s, {n} times.",
                 f"Count in {k}s: {k}, {2 * k}, {3 * k}, ...")
        sol = (f"{n} groups of {k}.", "Counting in " + f"{k}s: " + ", ".join(str(k * i) for i in range(1, n + 1)) + ".",
               f"{n} × {k} = {ans}.")
        vis = {"type": "array", "rows": n, "cols": k}
    return _d(f"M2510:{form}:{n}x{k}", prompt, ans, hints, sol, mis, _vis(mode, vis))


_FR_NAME = {2: "half", 3: "a third", 4: "a quarter"}


def _fr_parts(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    if rng.random() < 0.5:
        d = rng.randint(2, 8)
        s = rng.randint(1, d - 1)
        ans = F(s, d)
        prompt = (f"A pizza is cut into {d} equal slices. {nm} eats {s}. What fraction of the pizza did {nm} eat?" if t
                  else f"A bar has {d} equal parts and {s} are shaded. What fraction is shaded?")
        mis = _mis(ans, (F(s, d - s), "SHADED_OVER_UNSHADED"), (F(d - s, d), "COUNTED_UNSHADED"))
        hints = ("The bottom number is how many equal parts there are in all.", f"There are {d} equal parts.",
                 f"The top number is how many parts are {'eaten' if t else 'shaded'}.")
        sol = (f"{d} equal parts in all, so the bottom number is {d}.", f"{s} of them, so the top number is {s}: {s}/{d}.")
        vis, fam = {"type": "fraction_bars", "bars": [[s, d]]}, f"FRP:shade:{s}/{d}"
    else:
        d = rng.choice((2, 3, 4))
        m = rng.randint(1, 10)
        n = d * m
        ans = m
        what = {2: "half", 3: "one third", 4: "one quarter"}[d]
        prompt = (f"{nm} has {n} sweets and gives {what} of them to a friend. How many sweets does the friend get?" if t
                  else f"What is {_FR_NAME[d]} (1/{d}) of {n}?")
        mis = _mis(ans, (n - d if n > d else None, "UNIT_FRACTION_SUBTRACTED"))
        hints = (f"1/{d} means share into {d} equal groups.", f"Share {n} into {d} equal groups.",
                 f"? × {d} = {n}.")
        sol = (f"Share {n} into {d} equal groups.", f"Each group has {m}, because {m} × {d} = {n}.", f"1/{d} of {n} = {m}.")
        vis, fam = {"type": "array", "rows": d, "cols": m}, f"FRP:of:1/{d}:{n}"
    return _d(fam, prompt, ans, hints, sol, mis, _vis(mode, vis))


_NUMWORD = {1: "one", 2: "two", 3: "three"}


def _money(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("coins", "change", "jd", "total"))
    if form == "coins":
        while True:
            counts = {50: rng.randint(0, 2), 25: rng.randint(0, 2), 10: rng.randint(0, 3), 5: rng.randint(0, 3)}
            if sum(counts.values()) >= 2:
                break
        ans = sum(v * c for v, c in counts.items())
        listed = ", ".join(f"{_NUMWORD[c]} {v}-piastre coin{'s' if c > 1 else ''}" for v, c in counts.items() if c)
        prompt = (f"{nm} finds {listed} in a coat pocket. How many piastres is that?" if t
                  else f"How many piastres altogether: {listed}?")
        mis = _mis(ans, (sum(counts.values()), "COINS_NOT_VALUED"))
        hints = ("Each coin has its own value.", "Start with the biggest coins and count on.",
                 " + ".join(f"{v}" for v, c in counts.items() for _ in range(c)) + " = ?")
        sol = (" + ".join(f"{v}" for v, c in counts.items() for _ in range(c)) + f" = {ans}.", f"That is {ans} piastres.")
        fam = "MON:coins:" + "-".join(str(c) for c in counts.values())
    elif form == "change":
        p = 5 * rng.randint(1, 19)
        ans = 100 - p
        prompt = (f"{nm} pays with a 1-dinar coin (100 piastres) for a juice that costs {p} piastres. How much change, in piastres?"
                  if t else f"1 JD = 100 piastres. 100 − {p} = ? piastres")
        mis = _mis(ans, (_smaller_from_larger(100, p), "SMALLER_FROM_LARGER"), (100 + p, "ADDED_INSTEAD"))
        hints = ("Change = what you pay − the price.", f"Count on from {p} to 100.",
                 f"{p} + ? = 100. Count on to the next ten first.")
        sol = (f"1 JD = 100 piastres.", f"100 − {p} = {ans}.", f"Check: {p} + {ans} = 100.")
        fam = f"MON:change:{p}"
    elif form == "jd":
        j = rng.randint(1, 9)
        p = rng.choice((0, 5, 10, 25, 50, 75))
        ans = 100 * j + p
        amount = f"{j} JD" + (f" and {p} piastres" if p else "")
        prompt = (f"{nm} has {amount} in a money box. How many piastres is that?" if t
                  else f"{amount} = ? piastres")
        mis = _mis(ans, (10 * j + p, "MONEY_UNITS"), (j + p if p else None, "MONEY_UNITS"))
        hints = ("1 dinar (JD) = 100 piastres.", f"{j} JD = {j} × 100 piastres.", f"Then add the {p} piastres." if p else "Multiply by 100.")
        sol = (f"{j} JD = {100 * j} piastres.",) + ((f"{100 * j} + {p} = {ans} piastres.",) if p else ())
        fam = f"MON:jd:{j}:{p}"
    else:
        a = 5 * rng.randint(2, 15)
        b = 5 * rng.randint(2, 19 - a // 5)
        ans = a + b
        prompt = (f"In a shop in Amman, a pencil costs {a} piastres and a notebook costs {b} piastres. How much for both, in piastres?"
                  if t else f"{a} piastres + {b} piastres = ? piastres")
        mis = _mis(ans, (_no_carry_add(a, b), "NO_CARRY"))
        hints = ("Add the two prices.", "Add the tens, then the ones.", f"{a} + {b} = ?")
        sol = _add_steps(a, b)[1:-1] + (f"Total: {ans} piastres.",)
        fam = f"MON:total:{min(a, b)}+{max(a, b)}"
    return _d(fam, prompt, ans, hints, sol, mis)


# ============================================================ GRADE 3 (core)
def _pv10k(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("value", "compose", "more_less", "partition"))
    if form == "value":
        n = rng.randint(1000, 9999)
        ds = str(n)
        options = [i for i, c in enumerate(ds) if c != "0" and ds.count(c) == 1]
        while not options:
            n = rng.randint(1000, 9999)
            ds = str(n)
            options = [i for i, c in enumerate(ds) if c != "0" and ds.count(c) == 1]
        i = rng.choice(options)
        d, p = int(ds[i]), 10 ** (3 - i)
        ans = d * p
        prompt = (f"A school library has {n} books. What is the digit {d} worth in {n}?" if t
                  else f"What is the value of the digit {d} in {n}?")
        mis = _mis(ans, (d, "DIGIT_NOT_VALUE"))
        hints = ("From the left the places are thousands, hundreds, tens, ones.", f"Which place is the {d} in?",
                 f"The {d} is in the {PLACE_VALUES[p]} place.")
        sol = (f"In {n} the {d} is in the {PLACE_VALUES[p]} place.", f"So it is worth {d} × {p} = {ans}.")
        fam = f"PV4:value:{n}:{i}"
    elif form == "compose":
        ds = [rng.randint(1, 9)] + [rng.choice((0, 0, rng.randint(1, 9))) for _ in range(3)]
        n = int("".join(map(str, ds)))
        parts = [f"{d} {PLACES[3 - i]}" for i, d in enumerate(ds) if d]
        listed = ", ".join(parts[:-1]) + " and " + parts[-1] if len(parts) > 1 else parts[0]
        ans = n
        prompt = (f"{nm} counts bundles of sticks: {listed}. How many sticks altogether?" if t
                  else f"Write the number: {listed}.")
        mis = _mis(ans, (_drop_zeros(n), "MISSING_ZERO_PLACE"))
        hints = ("Write one digit for every place: thousands, hundreds, tens, ones.",
                 "A place with nothing in it still needs a 0.", "Which places are missing from the list?")
        sol = (" + ".join(str(d * 10 ** (3 - i)) for i, d in enumerate(ds) if d) + f" = {n}.",
               f"Places: {ds[0]} thousands, {ds[1]} hundreds, {ds[2]} tens, {ds[3]} ones → {n}.")
        fam = f"PV4:compose:{n}"
    elif form == "more_less":
        step = rng.choice((10, 100, 1000))
        up = rng.random() < 0.5
        n = rng.randint(1000, 8999) if up else rng.randint(2000, 9999)
        ans = n + step if up else n - step
        word = "more" if up else "less"
        prompt = (f"{nm}'s school collected {n} bottle tops. They collect {step} more. How many now?" if t and up else
                  f"A farm had {n} chickens and sold {step}. How many chickens are left?" if t else
                  f"What is {step} {word} than {n}?")
        others = [s for s in (10, 100, 1000) if s != step]
        mis = _mis(ans, *[((n + s if up else n - s), "WRONG_PLACE_CHANGED") for s in others])
        hints = (f"{step} {word} changes the {PLACE_VALUES[step]} digit.", "The other digits usually stay the same.",
                 "If that digit is 9 (or 0), you cross into the next place.")
        sol = (f"{n} {'+' if up else '−'} {step} = {ans}.",)
        fam = f"PV4:{'more' if up else 'less'}{step}:{n}"
    else:
        th, h, te, o = rng.randint(1, 9), rng.randint(1, 9), rng.randint(0, 9), rng.randint(0, 9)
        n = 1000 * th + 100 * h + 10 * te + o
        ans = 100 * h
        prompt = (f"{nm} splits {n} into place-value parts: {th * 1000} + ? + {te * 10} + {o}. What is the missing part?" if t
                  else f"{n} = {th * 1000} + ? + {te * 10} + {o}")
        mis = _mis(ans, (h, "DIGIT_NOT_VALUE"))
        hints = ("Split the number into thousands, hundreds, tens and ones.", f"Which place is missing?",
                 f"The hundreds digit of {n} is {h}.")
        sol = (f"{n} = {th * 1000} + {h * 100} + {te * 10} + {o}.", f"The missing part is {ans}.")
        fam = f"PV4:part:{n}"
    return _d(fam, prompt, ans, hints, sol, mis)


def _round(item_id, mode, rng):
    t = mode == "transfer"
    place = rng.choice((10, 100, 1000))
    lo_n = {10: 11, 100: 101, 1000: 1001}[place]
    hi_n = {10: 999, 100: 9999, 1000: 9999}[place]
    n = rng.randint(lo_n, hi_n)
    while n % place == 0:
        n = rng.randint(lo_n, hi_n)
    if rng.random() < 0.2:  # make exact halfway cases appear
        n = n // place * place + place // 2
    ans = _round_int(n, place)
    lo, hi = n // place * place, n // place * place + place
    other = hi if ans == lo else lo
    wrong_place = [(_round_int(n, p), "ROUND_WRONG_PLACE") for p in (place // 10, place * 10) if p >= 10 and n % p]
    mis = _mis(ans, (other, "ROUND_WRONG_WAY"), *wrong_place)
    decider = place // 10 if place > 1 else 1
    digit = n // decider % 10
    prompt = (f"A school library has {n} books. Round {n} to the nearest {place}." if t
              else f"Round {n} to the nearest {place}.")
    hints = (f"Find the two multiples of {place} that {n} is between.", f"{n} is between {lo} and {hi}.",
             f"Look at the {PLACE_VALUES[decider]} digit: 5 or more rounds up, 4 or less rounds down.")
    sol = (f"{n} is between {lo} and {hi}.", f"The {PLACE_VALUES[decider]} digit is {digit}, so round {'up' if digit >= 5 else 'down'}.",
           f"{n} rounds to {ans}.")
    vis = {"type": "numberline", "min": lo, "max": hi, "mark": [n]} if place == 10 else None
    return _d(f"RND:{place}:{n}", prompt, ans, hints, sol, mis, _vis(mode, vis))


def _add_col(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("3+3", "4+3", "4+4"))
    if form == "3+3":
        a, b = rng.randint(105, 989), rng.randint(105, 989)
    elif form == "4+3":
        a, b = rng.randint(1005, 8989), rng.randint(105, 989)
    else:
        a = rng.randint(1005, 4989)
        b = rng.randint(1005, 4989)
    ans = a + b
    prompt = (f"A ferry in Aqaba carried {a} passengers on Monday and {b} on Tuesday. How many passengers altogether?" if t
              else f"{a} + {b} = ?")
    mis = _mis(ans, (_no_carry_add(a, b), "NO_CARRY"), (a + 10 * b if form == "4+3" else None, "COLUMN_MISALIGNED"))
    hints = ("Line up the ones under the ones.", "Add each column, starting with the ones.",
             f"Ones: {a % 10} + {b % 10} = {a % 10 + b % 10}." + (" Carry 1 ten." if a % 10 + b % 10 >= 10 else ""))
    return _d(f"ADC:{min(a, b)}+{max(a, b)}", prompt, ans, hints, _add_steps(a, b), mis)


def _with_zero(rng, lo, hi):
    n = rng.randint(lo, hi)
    ds = list(str(n))
    for i in range(1, len(ds) - 1):
        if rng.random() < 0.5:
            ds[i] = "0"
    return int("".join(ds))


def _sub_col(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("3-3", "3-2", "4-3", "4-4", "zero"))
    if form == "3-3":
        a = rng.randint(300, 999)
        b = rng.randint(101, a - 50)
    elif form == "3-2":
        a, b = rng.randint(200, 999), rng.randint(12, 99)
    elif form == "4-3":
        a, b = rng.randint(1100, 9999), rng.randint(101, 999)
    elif form == "4-4":
        a = rng.randint(3000, 9999)
        b = rng.randint(1001, a - 500)
    else:
        a = _with_zero(rng, 2001, 9009) if rng.random() < 0.6 else _with_zero(rng, 201, 909)
        a = a if a % 10 else a + rng.randint(1, 4)
        b = rng.randint(a // 4, a - 11)
        if str(a).count("0") == 0:
            a = (a // 100) * 100 + rng.randint(1, 9)
            b = min(b, a - 11)
    ans = a - b
    prompt = (f"A ferry had {a} seats. {b} seats were booked. How many seats were still free?" if t
              else f"{a} − {b} = ?")
    mis = _mis(ans, (_smaller_from_larger(a, b), "SMALLER_FROM_LARGER"),
               (_borrow_not_reduced(a, b), "BORROW_NOT_REDUCED"), (a + b, "ADDED_INSTEAD"))
    hints = ("Line up the ones under the ones and start from the right.",
             "If the top digit is smaller, exchange 1 from the next place to the left.",
             "If the next place is 0, go further left; the zeros you pass become 9.")
    return _d(f"SBC:{a}-{b}", prompt, ans, hints, _sub_steps(a, b), mis)


def _mul_2d1d(item_id, mode, rng):
    t = mode == "transfer"
    a = rng.randint(12, 99) if rng.random() < 0.6 else rng.randint(102, 999)
    m = rng.randint(2, 9)
    ans = a * m
    prompt = (f"A bus carries {a} children. {m} buses go on a school trip to Wadi Rum. How many children go?" if t and a < 100
              else f"A factory packs {a} bottles in each crate. How many bottles are in {m} crates?" if t
              else f"{a} × {m} = ?")
    ds = [int(c) for c in str(a)]
    w = len(ds)
    parts = [d * 10 ** (w - 1 - i) for i, d in enumerate(ds) if d]
    ones_only = a - a % 10 + (a % 10) * m
    mis = _mis(ans, (_mul_forgot_carry(a, m), "MUL_FORGOT_CARRY"), (ones_only, "PARTIAL_PRODUCT_MISSING"),
               (a + m, "MUL_ADDED"))
    hints = (f"Split {a} into " + " + ".join(map(str, parts)) + ".", f"Multiply each part by {m}.",
             "Add the answers together.")
    sol = (f"{a} = " + " + ".join(map(str, parts)) + ".",) + tuple(f"{p} × {m} = {p * m}." for p in parts) + (
        " + ".join(str(p * m) for p in parts) + f" = {ans}.",)
    return _d(f"M21:{a}x{m}", prompt, ans, hints, sol, mis)


def _div_rem(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    b = rng.randint(2, 9)
    q = rng.randint(2, 12)
    r = rng.randint(1, b - 1)
    n = b * q + r
    form = rng.choice(("up", "down", "left")) if t else rng.choice(("rem", "quot"))
    base_sol = (f"{q} × {b} = {q * b}, and {n} − {q * b} = {r}.", f"So {n} ÷ {b} = {q} remainder {r}.")
    hints = (f"Count in {b}s without going past {n}.", f"{q} × {b} = {q * b}. How many are left?",
             f"The remainder must be smaller than {b}.")
    if form in ("rem", "left"):
        ans = r
        prompt = (f"{n} dates are packed into boxes of {b}. How many dates are left over?" if t
                  else f"What is the remainder when {n} is divided by {b}?")
        mis = _mis(ans, (q, "QUOTIENT_REMAINDER_MIX"), (r + b, "REMAINDER_TOO_BIG"))
        sol = base_sol + (f"The remainder is {r}.",)
    elif form == "quot":
        ans = q
        prompt = f"{n} ÷ {b} = ? remainder {r}. What is the missing number?"
        mis = _mis(ans, (r, "QUOTIENT_REMAINDER_MIX"), (q - 1, "REMAINDER_TOO_BIG"), (q + 1, "ROUNDED_UP_WRONG"))
        sol = base_sol
    elif form == "down":
        ans = q
        prompt = f"{nm} has {n} JD. A book costs {b} JD. How many books can {nm} buy?"
        mis = _mis(ans, (q + 1, "ROUNDED_UP_WRONG"), (r, "QUOTIENT_REMAINDER_MIX"))
        sol = base_sol + (f"The {r} JD left over is not enough for another book, so {nm} can buy {q}.",)
    else:
        ans = q + 1
        prompt = f"{n} children are going on a trip. Each car carries {b} children. How many cars are needed?"
        mis = _mis(ans, (q, "REMAINDER_IGNORED"), (r, "QUOTIENT_REMAINDER_MIX"))
        sol = base_sol + (f"{q} cars are full and {r} children still need a car, so {q + 1} cars are needed.",)
    return _d(f"DREM:{form}:{n}/{b}", prompt, ans, hints, sol, mis)


def _fr_of_amount(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    b = rng.randint(2, 10)
    a = rng.randint(1, b - 1)
    m = rng.randint(2, 12)
    n = b * m
    ans = a * m
    prompt = (f"{nm}'s family picked {n} kg of olives. {a}/{b} of them went to the olive press. How many kilograms went to the press?"
              if t else f"What is {a}/{b} of {n}?")
    mis = _mis(ans, (m if a != 1 else None, "FORGOT_NUMERATOR"), (a * n, "FORGOT_DENOMINATOR"),
               (n - ans, "FRACTION_OTHER_PART"))
    hints = (f"First find 1/{b} of {n}: share into {b} equal groups.", f"1/{b} of {n} = {n} ÷ {b} = {m}.",
             f"You need {a} of those groups: {a} × {m}.")
    sol = (f"1/{b} of {n} = {n} ÷ {b} = {m}.", f"{a}/{b} of {n} = {a} × {m} = {ans}.")
    vis = {"type": "array", "rows": b, "cols": m} if n <= 60 else {"type": "fraction_bars", "bars": [[a, b]]}
    return _d(f"FOA:{a}/{b}:{n}", prompt, ans, hints, sol, mis, _vis(mode, vis))


# ============================================================ GRADE 4 (core)
def _neg_num(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    town = rng.choice(("Ajloun", "Amman", "Petra", "Karak", "Tafila", "Madaba"))
    form = rng.choice(("rise", "fall", "diff", "colder"))
    vis = {"type": "numberline", "min": -10, "max": 10, "mark": []}
    if form == "rise":
        s = rng.randint(-9, -1)
        c = rng.randint(2, 10 + s if 10 + s >= 2 else 2)
        c = min(c, 10 - s)
        ans = s + c
        prompt = (f"Early one winter morning in {town} it was {_neg(s)} °C. By noon the temperature rose by {c} degrees. "
                  f"What was the temperature at noon?" if t else f"{_neg(s)} + {c} = ?")
        mis = _mis(ans, (s - c, "NEG_WRONG_DIRECTION"), (-s + c, "NEG_IGNORED_SIGN"))
        hints = ("Rising means moving up the scale, to the right on a number line.", f"Start at {_neg(s)} and count up {c}.",
                 f"From {_neg(s)} it takes {-s} steps to reach 0.")
        sol = (f"Start at {_neg(s)}.", f"{-s} steps up reaches 0; {c - (-s)} more steps." if c > -s else f"Count up {c} steps.",
               f"The answer is {_neg(ans)}.")
        vis["mark"] = [s]
        fam = f"NEG:rise:{s}:{c}"
    elif form == "fall":
        s = rng.randint(-3, 9)
        c = rng.randint(max(2, s + 1), s + 10)
        ans = s - c
        prompt = (f"In the evening in {town} it was {_neg(s)} °C. Overnight the temperature fell by {c} degrees. "
                  f"What was the temperature in the morning?" if t else f"{_neg(s)} − {c} = ?")
        mis = _mis(ans, (s + c, "NEG_WRONG_DIRECTION"), (-ans, "NEG_IGNORED_SIGN"))
        hints = ("Falling means moving down the scale, to the left on a number line.", f"Start at {_neg(s)} and count down {c}.",
                 "Below 0 the numbers are negative: −1, −2, −3, ...")
        sol = (f"Start at {_neg(s)} and count down {c} steps.", f"You land on {_neg(ans)}.")
        vis["mark"] = [s]
        fam = f"NEG:fall:{s}:{c}"
    elif form == "diff":
        lo, hi = rng.randint(-9, -1), rng.randint(1, 9)
        ans = hi - lo
        prompt = (f"In {town} the night temperature was {_neg(lo)} °C and the afternoon temperature was {hi} °C. "
                  f"How many degrees warmer was the afternoon?" if t
                  else f"How many steps apart are {_neg(lo)} and {hi} on a number line?")
        mis = _mis(ans, (hi + lo, "NEG_IGNORED_SIGN"))
        hints = ("Count the steps from one number to the other.", f"From {_neg(lo)} up to 0 is {-lo} steps.",
                 f"From 0 up to {hi} is {hi} steps.")
        sol = (f"{_neg(lo)} to 0: {-lo} steps.", f"0 to {hi}: {hi} steps.", f"{-lo} + {hi} = {ans}.")
        vis["mark"] = [lo, hi]
        fam = f"NEG:diff:{lo}:{hi}"
    else:
        x, y = rng.sample(range(-10, 0), 2)
        ans = min(x, y)
        prompt = (f"One night it was {_neg(x)} °C in {town} and {_neg(y)} °C in Wadi Rum. Type the colder temperature." if t
                  else f"Which number is smaller: {_neg(x)} or {_neg(y)}? Type it.")
        mis = _mis(ans, (max(x, y), "NEG_COMPARE"), (-ans, "NEG_IGNORED_SIGN"))
        hints = ("On a number line, smaller numbers are further left.", "Negative numbers further from 0 are smaller.",
                 f"Which is further below 0: {_neg(x)} or {_neg(y)}?")
        sol = (f"{_neg(ans)} is further below 0 than {_neg(max(x, y))}.", f"So {_neg(ans)} is smaller (colder).")
        vis["mark"] = [x, y]
        fam = f"NEG:cold:{min(x, y)}:{max(x, y)}"
    return _d(fam, prompt, ans, hints, sol, mis, _vis(mode, vis), display=_neg(ans).replace("−", "-"))


def _fact_mult(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("count", "nth", "above", "pair"))
    if form == "count":
        n = rng.randint(6, 60)
        fs = _factors(n)
        ans = len(fs)
        prompt = (f"{nm} wants to put {n} chairs in equal rows with none left over. Counting 1 chair per row and all {n} in one row, "
                  f"how many different row sizes are possible?" if t else f"How many factors does {n} have?")
        mis = _mis(ans, (ans - 2, "FACTORS_MISSED_ENDS"), ((ans + 1) // 2, "FACTORS_HALF_PAIRS"))
        pairs = [(f, n // f) for f in fs if f <= n // f]
        hints = ("A factor divides the number exactly.", f"Find factor pairs: 1 × {n}, then try 2, 3, 4, ...",
                 "Each pair gives two factors (a square number's middle pair gives one).")
        sol = ("Factor pairs: " + ", ".join(f"{p} × {q}" for p, q in pairs) + ".",
               "Factors: " + ", ".join(map(str, fs)) + ".", f"{n} has {ans} factors.")
        fam = f"FM:count:{n}"
    elif form == "nth":
        k, i = rng.randint(2, 12), rng.randint(3, 12)
        ans = k * i
        prompt = (f"The first bus leaves {k} minutes after 8:00 and then one every {k} minutes. How many minutes after 8:00 does the "
                  f"{_ordinal(i)} bus leave?" if t else f"What is the {_ordinal(i)} multiple of {k}?")
        mis = _mis(ans, (k + i, "MUL_ADDED"), (k * (i - 1), "MUL_GROUP_SLIP"), (k * (i + 1), "MUL_GROUP_SLIP"))
        hints = (f"Multiples of {k}: {k}, {2 * k}, {3 * k}, ...", f"The {_ordinal(i)} multiple is {i} × {k}.", f"{i} × {k} = ?")
        sol = (f"The {_ordinal(i)} multiple of {k} is {i} × {k}.", f"{i} × {k} = {ans}.")
        fam = f"FM:nth:{k}:{i}"
    elif form == "above":
        k = rng.randint(3, 12)
        m = rng.randint(20, 95)
        while m % k == 0:
            m += 1
        ans = (m // k + 1) * k
        prompt = (f"Eggs come in boxes of {k}. {nm} needs more than {m} eggs and buys full boxes. What is the smallest number of eggs "
                  f"{nm} can buy?" if t else f"What is the first multiple of {k} that is greater than {m}?")
        mis = _mis(ans, (ans - k, "MULTIPLE_BELOW"))
        hints = (f"Count in {k}s up towards {m}.", f"{m // k} × {k} = {m // k * k}. Is that bigger than {m}?",
                 f"Try {m // k + 1} × {k}.")
        sol = (f"{m // k} × {k} = {m // k * k}, which is not more than {m}.", f"{m // k + 1} × {k} = {ans}, which is.")
        fam = f"FM:above:{k}:{m}"
    else:
        a, b = rng.randint(2, 12), rng.randint(2, 12)
        n = a * b
        ans = b
        prompt = (f"{n} children stand in {a} equal lines. How many children are in each line?" if t
                  else f"{n} = {a} × ?. What is the other factor?")
        mis = _mis(ans, (n - a, "DIV_SUBTRACTED"), (n * a, "DIV_MULTIPLIED"))
        hints = (f"Factor pairs multiply to {n}.", f"Think: {a} × ? = {n}.", f"Use division: {n} ÷ {a}.")
        sol = (f"{n} ÷ {a} = {b}.", f"So {n} = {a} × {b}.")
        fam = f"FM:pair:{n}:{a}"
    return _d(fam, prompt, ans, hints, sol, mis)


def _short_div(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    d = rng.randint(2, 9)
    if rng.random() < 0.3:
        q = rng.randint(1, 9) * 100 + rng.randint(1, 9) * rng.choice((1, 10))
    else:
        q = rng.randint(-(-100 // d), 9999 // d)
    q = max(q, 13)
    n = q * d
    ans = q
    prompt = (f"A farm in the Jordan Valley packs {n} tomatoes into boxes of {d}. How many boxes are filled?" if t
              else f"{n} ÷ {d} = ?")
    mis = _mis(ans, (_div_no_carry(n, d) or None, "DIV_NO_CARRY"), (_drop_zeros(q), "MISSING_ZERO_PLACE"))
    hints = ("Divide one digit at a time, from the left.", "If a digit doesn't divide exactly, carry the remainder to the next digit.",
             f"Start with {str(n)[0]} ÷ {d}" + (f", or {str(n)[:2]} ÷ {d} if {str(n)[0]} is too small." if int(str(n)[0]) < d else "."))
    return _d(f"SDIV:{n}/{d}", prompt, ans, hints, _div_steps(n, d), mis)


def _fr_compare(item_id, mode, rng):
    t = mode == "transfer"
    n1, n2 = rng.sample(NAMES, 2)
    form = rng.choice(("same_den", "same_num", "unlike"))
    if form == "same_den":
        d = rng.randint(3, 12)
        a, c = rng.sample(range(1, d), 2)
        b = dd = d
    elif form == "same_num":
        a = c = rng.randint(1, 4)
        b, dd = rng.sample(range(a + 1, 13), 2)
    else:
        while True:
            b, dd = rng.sample((2, 3, 4, 5, 6, 8, 10, 12), 2)
            a, c = rng.randint(1, b - 1), rng.randint(1, dd - 1)
            if F(a, b) != F(c, dd) and a != c:
                break
    x, y = F(a, b), F(c, dd)
    big = rng.random() < 0.6
    ans, other = (max(x, y), min(x, y)) if big else (min(x, y), max(x, y))
    ans_txt, oth_txt = (f"{a}/{b}", f"{c}/{dd}") if ans == x else (f"{c}/{dd}", f"{a}/{b}")
    code = {"same_den": "COMPARE_REVERSED", "same_num": "FRACTION_BIGGER_DENOM", "unlike": "FRACTION_PARTS_COMPARED"}[form]
    mis = _mis(ans, (other, code))
    prompt = (f"{n1} ate {a}/{b} of a pizza and {n2} ate {c}/{dd} of a pizza the same size. Who ate {'more' if big else 'less'}? "
              f"Type the fraction that person ate." if t
              else f"Which fraction is {'larger' if big else 'smaller'}: {a}/{b} or {c}/{dd}? Type it.")
    if form == "same_den":
        hints = ("The pieces are the same size.", "Compare the top numbers.",
                 f"{a} pieces of 1/{b} or {c} pieces of 1/{b}: which is {'more' if big else 'less'}?")
        sol = (f"Both are in {b}ths, so compare {a} and {c}.", f"The {'larger' if big else 'smaller'} fraction is {ans_txt}.")
    elif form == "same_num":
        hints = ("The top numbers are the same.", "A bigger bottom number means smaller pieces.",
                 f"Is 1/{b} or 1/{dd} the bigger piece?")
        sol = (f"Both have {a} piece(s). 1/{min(b, dd)} is bigger than 1/{max(b, dd)}.",
               f"So {a}/{min(b, dd)} > {a}/{max(b, dd)}; the answer is {ans_txt}.")
    else:
        L = b * dd // gcd(b, dd)
        hints = ("The pieces are different sizes, so rename them.", f"Use a common denominator: {L}.",
                 f"{a}/{b} = {a * L // b}/{L} and {c}/{dd} = {c * L // dd}/{L}.")
        sol = (f"{a}/{b} = {a * L // b}/{L}; {c}/{dd} = {c * L // dd}/{L}.",
               f"Compare {a * L // b} and {c * L // dd}: the {'larger' if big else 'smaller'} fraction is {ans_txt}.")
    vis = {"type": "fraction_bars", "bars": [[a, b], [c, dd]]}
    return _d(f"FCMP:{'max' if big else 'min'}:{a}/{b}:{c}/{dd}", prompt, ans, hints, sol, mis, _vis(mode, vis))


def _fr_sub(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("same", "from_one", "from_whole"))
    d = rng.randint(3, 12)
    if form == "same":
        a = rng.randint(2, d - 1)
        b = rng.randint(1, a - 1)
        ans = F(a - b, d)
        prompt = (f"{nm} had {a}/{d} of a bottle of water and drank {b}/{d} of the bottle. What fraction of the bottle is left?" if t
                  else f"{a}/{d} − {b}/{d} = ?")
        mis = _mis(ans, (F(a + b, d), "ADDED_INSTEAD"))
        hints = ("The pieces are the same size, so the bottom number stays.", "Subtract the top numbers.", f"{a} − {b} = ?")
        sol = (f"Both are {d}ths.", f"{a} − {b} = {a - b}, so the answer is {a - b}/{d}" +
               (f" = {fmt(ans)}." if fmt(ans) != f"{a - b}/{d}" else "."))
        vis, fam = {"type": "fraction_bars", "bars": [[a, d], [b, d]]}, f"FSUB:same:{a}-{b}/{d}"
    else:
        w = 1 if form == "from_one" else rng.randint(2, 4)
        a = rng.randint(1, d - 1)
        ans = w - F(a, d)
        prompt = ((f"{nm} has painted {a}/{d} of a fence. What fraction of the fence is still to paint?" if w == 1
                   else f"{nm} has {w} cakes. The family eats {a}/{d} of one cake. How many cakes are left?") if t
                  else f"{w} − {a}/{d} = ?")
        mis = _mis(ans, (w - 1 + F(a, d), "WHOLE_FRACTION_SLIP"), (w + F(a, d), "ADDED_INSTEAD"))
        hints = (f"Write one whole as {d}/{d}.", f"{d}/{d} − {a}/{d} = {d - a}/{d}.",
                 f"Keep the other {w - 1} whole{'s' if w - 1 != 1 else ''}." if w > 1 else "That is the answer.")
        sol = (f"1 = {d}/{d}.", f"{d}/{d} − {a}/{d} = {d - a}/{d}.") + (
            (f"{w - 1} + {d - a}/{d} = {fmt(ans)}.",) if w > 1 else ())
        vis, fam = {"type": "fraction_bars", "bars": [[d, d], [a, d]]}, f"FSUB:{w}-{a}/{d}"
    return _d(fam, prompt, ans, hints, sol, mis, _vis(mode, vis))


def _dec_pv(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("frac10", "frac100", "digit", "compose"))
    if form in ("frac10", "frac100"):
        den = 10 if form == "frac10" else 100
        a = rng.randint(1, 9) if den == 10 else rng.choice([v for v in range(1, 100) if v % 10])
        ans = F(a, den)
        other = F(a, 100) if den == 10 else F(a, 10)
        prompt = (f"{nm} has walked {a}/{den} of a kilometre. Write this as a decimal." if t
                  else f"Write {a}/{den} as a decimal.")
        mis = _mis(ans, (other, "DECIMAL_PLACE_SHIFT"), (a, "DECIMAL_PLACE_SHIFT"))
        hints = ("The first place after the point is tenths; the second is hundredths.",
                 f"{a}/{den} means {a} {'tenths' if den == 10 else 'hundredths'}.",
                 "Hundredths need two digits after the point, so 7/100 = 0.07." if den == 100 else "So the digit goes straight after the point.")
        sol = (f"{a}/{den} = {a} {'tenths' if den == 10 else 'hundredths'}.", f"Written as a decimal: {_fixed(ans, 1 if den == 10 else 2)}.")
        vis = {"type": "fraction_bars", "bars": [[a, 10]]} if den == 10 else None
        fam = f"DPV:{form}:{a}"
    else:
        w = rng.randint(0, 9)
        te, h = rng.sample([v for v in range(1, 10) if v != w], 2)
        x = w + F(te, 10) + F(h, 100)
        xs = _fixed(x, 2)
        vis = None
        if form == "digit":
            pick = rng.choice(("t", "h"))
            d = te if pick == "t" else h
            ans = F(d, 10) if pick == "t" else F(d, 100)
            other = F(d, 100) if pick == "t" else F(d, 10)
            prompt = (f"A runner's time includes {xs} seconds. What is the digit {d} worth?" if t
                      else f"What is the digit {d} worth in {xs}?")
            mis = _mis(ans, (d, "DIGIT_NOT_VALUE"), (other, "DECIMAL_PLACE_SHIFT"))
            hints = ("After the point: tenths, then hundredths.", f"Which place is the {d} in?",
                     f"The {d} is in the {'tenths' if pick == 't' else 'hundredths'} place.")
            sol = (f"In {xs}, the {d} is in the {'tenths' if pick == 't' else 'hundredths'} place.",
                   f"So it is worth {d}/{10 if pick == 't' else 100} = {_fixed(ans, 1 if pick == 't' else 2)}.")
            fam = f"DPV:digit:{xs}:{pick}"
        else:
            ans = x
            prompt = (f"A scale shows {w} ones, {te} tenths and {h} hundredths of a kilogram. Write the mass as a decimal." if t
                      else f"Write as a decimal: {w} ones, {te} tenths and {h} hundredths.")
            mis = _mis(ans, (w + F(h, 10) + F(te, 100), "PLACE_SWAP"))
            hints = ("Ones go before the point.", "Tenths are the first digit after the point.", "Hundredths are the second digit after the point.")
            sol = (f"{w} + {te}/10 + {h}/100 = {xs}.",)
            fam = f"DPV:compose:{xs}"
    return _d(fam, prompt, ans, hints, sol, mis, _vis(mode, vis), display=_dec(ans))


def _dec_compare(item_id, mode, rng):
    t = mode == "transfer"
    n1, n2 = rng.sample(NAMES, 2)
    w = rng.randint(0, 9)
    form = rng.choice(("larger", "smaller", "largest3", "smallest3"))
    def one_dp():
        return w + F(rng.randint(1, 9), 10)
    def two_dp():
        v = rng.randint(1, 99)
        while v % 10 == 0:
            v = rng.randint(1, 99)
        return w + F(v, 100)
    if form in ("larger", "smaller"):
        x = one_dp()
        y = two_dp()
        while y == x:
            y = two_dp()
        nums = [x, y]
        rng.shuffle(nums)
    else:
        nums = []
        while len(nums) < 3:
            v = one_dp() if not nums else two_dp()
            if v not in nums:
                nums.append(v)
        rng.shuffle(nums)
    big = form in ("larger", "largest3")
    ans = max(nums) if big else min(nums)
    # Pattern: "more digits means bigger" picks the longest (largest) or shortest (smallest).
    by_len = sorted(nums, key=lambda v: (_dp(v), v))
    length_choice = by_len[-1] if big else by_len[0]
    mis = _mis(ans, (length_choice, "DECIMAL_LENGTH"), (min(nums) if big else max(nums), "COMPARE_REVERSED"))
    listed = " or ".join(_dec(v) for v in nums) if len(nums) == 2 else ", ".join(_dec(v) for v in nums)
    word = {"larger": "larger", "smaller": "smaller", "largest3": "largest", "smallest3": "smallest"}[form]
    prompt = ((f"{n1} jumped {_dec(nums[0])} m and {n2} jumped {_dec(nums[1])} m. Type the {'longer' if big else 'shorter'} jump in metres."
               if len(nums) == 2 else
               f"Three bottles hold {listed} litres. Type the {word} amount.") if t
              else f"Which is {word}: {listed}? Type it.")
    hints = ("Compare the ones first, then the tenths, then the hundredths.",
             "Write every number with two decimal places, e.g. 0.5 = 0.50.",
             "Now compare: " + ", ".join(_fixed(v, 2) for v in nums) + ".")
    sol = ("With two decimal places: " + ", ".join(_fixed(v, 2) for v in nums) + ".",
           f"The {word} is {_dec(ans)}.")
    return _d(f"DCMP:{form}:{'|'.join(_dec(v) for v in sorted(nums))}", prompt, ans, hints, sol, mis, display=_dec(ans))


# ============================================================ GRADE 5 (advanced)
def _pv_million(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("value", "words", "round", "more_less"))
    if form == "value":
        while True:
            n = rng.randint(1_000_000, 8_999_999)
            ds = str(n)
            options = [i for i, c in enumerate(ds) if c != "0" and ds.count(c) == 1]
            if options:
                break
        i = rng.choice(options)
        d, p = int(ds[i]), 10 ** (6 - i)
        ans = d * p
        prompt = (f"A museum counted {n:,} visitors over many years. What is the digit {d} worth?" if t
                  else f"What is the value of the digit {d} in {n:,}?")
        mis = _mis(ans, (d, "DIGIT_NOT_VALUE"), (d * p * 10, "WRONG_PLACE_CHANGED"),
                   (d * p // 10 if p >= 10 else None, "WRONG_PLACE_CHANGED"))
        hints = ("Places from the right: ones, tens, hundreds, thousands, ten thousands, hundred thousands, millions.",
                 "The commas split millions, thousands and ones.", f"The {d} is in the {PLACE_VALUES[p]} place.")
        sol = (f"In {n:,} the {d} is in the {PLACE_VALUES[p]} place.", f"It is worth {d} × {p:,} = {ans:,}.")
        fam = f"PVM:value:{n}:{i}"
    elif form == "words":
        m = rng.randint(1, 8)
        th = rng.choice((0, rng.randint(1, 9), 10 * rng.randint(1, 9), rng.randint(100, 999)))
        r = rng.choice((0, rng.randint(1, 9), rng.randint(10, 99), rng.randint(100, 999)))
        n = m * 1_000_000 + th * 1000 + r
        ans = n
        joined = int(f"{m}{th if th else ''}{r if r else ''}")
        prompt = (f"A charity's total in a story is written as '{_words(n)}' fils. Write this number in digits." if t
                  else f"Write in digits: {_words(n)}.")
        mis = _mis(ans, (joined if joined != n else None, "MISSING_ZERO_PLACE"))
        hints = ("Write the millions, then three digits for thousands, then three digits for the rest.",
                 "Each group after the millions needs exactly three digits.", "Fill empty places with 0.")
        sol = (f"Millions: {m}. Thousands: {th:03d}. Ones group: {r:03d}.", f"So the number is {n:,}.")
        fam = f"PVM:words:{n}"
    elif form == "round":
        place = rng.choice((10_000, 100_000, 1_000_000))
        n = rng.randint(1_000_001, 8_999_999)
        while n % place == 0:
            n += 1
        ans = _round_int(n, place)
        lo = n // place * place
        other = lo + place if ans == lo else lo
        mis = _mis(ans, (other, "ROUND_WRONG_WAY"),
                   *[(_round_int(n, p), "ROUND_WRONG_PLACE") for p in (place // 10, place * 10) if p <= 1_000_000 and p >= 1000])
        dec = place // 10
        prompt = (f"A made-up country has {n:,} trees in its forests. Round this to the nearest {place:,}." if t
                  else f"Round {n:,} to the nearest {place:,}.")
        hints = (f"Find the two multiples of {place:,} that {n:,} is between.", f"{n:,} is between {lo:,} and {lo + place:,}.",
                 f"Look at the {PLACE_VALUES[dec]} digit: 5 or more rounds up.")
        sol = (f"{n:,} is between {lo:,} and {lo + place:,}.",
               f"The {PLACE_VALUES[dec]} digit is {n // dec % 10}, so round {'up' if n // dec % 10 >= 5 else 'down'}.",
               f"Answer: {ans:,}.")
        fam = f"PVM:round:{place}:{n}"
    else:
        step = rng.choice((10_000, 100_000, 1_000_000))
        up = rng.random() < 0.5
        n = rng.randint(1_000_000, 7_999_999) if up else rng.randint(2_000_000, 8_999_999)
        ans = n + step if up else n - step
        prompt = (f"A charity has collected {n:,} fils. It receives {step:,} fils more. How many fils now?" if t and up
                  else f"A water tank held {n:,} litres. {step:,} litres were used. How many litres are left?" if t
                  else f"What is {step:,} {'more' if up else 'less'} than {n:,}?")
        mis = _mis(ans, *[((n + s if up else n - s), "WRONG_PLACE_CHANGED") for s in (10_000, 100_000, 1_000_000) if s != step])
        hints = (f"{step:,} changes the {PLACE_VALUES[step]} digit.", "The other digits usually stay the same.",
                 "Watch out for a 9 (adding) or a 0 (subtracting) in that place.")
        sol = (f"{n:,} {'+' if up else '−'} {step:,} = {ans:,}.",)
        fam = f"PVM:{'more' if up else 'less'}{step}:{n}"
    return _d(fam, prompt, ans, hints, sol, mis, display=f"{ans:,}")


def _prime_sq(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("square", "root", "next_prime", "count_primes", "hcf", "lcm", "cube"))
    if form == "square":
        n = rng.randint(2, 15)
        ans = n * n
        prompt = (f"A square patio has {n} tiles along each side. How many tiles altogether?" if t else f"{n}² = ?")
        mis = _mis(ans, (2 * n, "SQUARE_DOUBLED"))
        hints = ("A square number is a number times itself.", f"{n}² means {n} × {n}.", f"{n} × {n} = ?")
        sol = (f"{n}² = {n} × {n} = {ans}.",)
        fam = f"PS:sq:{n}"
    elif form == "root":
        n = rng.randint(2, 15)
        ans = n
        prompt = (f"{n * n} chairs are set out in a square, with the same number of rows and columns. How many chairs are in each row?" if t
                  else f"What is the square root of {n * n}?")
        mis = _mis(ans, (F(n * n, 2) if n * n % 2 == 0 else None, "ROOT_HALVED"))
        hints = ("The square root asks: which number times itself makes this?", f"? × ? = {n * n}.",
                 f"Try numbers near {round((n * n) ** 0.5)}.")
        sol = (f"{n} × {n} = {n * n}.", f"So the square root of {n * n} is {n}.")
        fam = f"PS:root:{n}"
    elif form == "next_prime":
        m = rng.randint(10, 95)
        ans = m + 1
        while not _is_prime(ans):
            ans += 1
        trap = next((v for v in range(m + 1, ans) if v % 2 and not _is_prime(v)), None)
        prompt = (f"A locker number must be a prime number greater than {m}. What is the smallest locker number allowed?" if t
                  else f"What is the smallest prime number greater than {m}?")
        mis = _mis(ans, (trap, "ODD_NOT_PRIME"))
        hints = ("A prime has exactly two factors: 1 and itself.", "Even numbers above 2 are not prime. Check odd numbers in turn.",
                 "Test each one by dividing by 3, 5 and 7.")
        sol = tuple(f"{v} = {next(p for p in range(2, v) if v % p == 0)} × {v // next(p for p in range(2, v) if v % p == 0)}, not prime."
                    for v in range(m + 1, ans) if v % 2) + (f"{ans} is prime.",)
        fam = f"PS:next:{m}"
    elif form == "count_primes":
        a = 10 * rng.randint(1, 8)
        span = rng.choice((10, 20))
        rng_vals = range(a + 1, a + span)
        primes = [v for v in rng_vals if _is_prime(v)]
        ans = len(primes)
        odds = len([v for v in rng_vals if v % 2])
        prompt = (f"A book has pages {a + 1} to {a + span - 1}. How many of those page numbers are prime?" if t
                  else f"How many prime numbers are there between {a} and {a + span}?")
        mis = _mis(ans, (odds, "ODD_NOT_PRIME"))
        hints = ("Only odd numbers can be prime here.", "Check each odd number: does 3, 5 or 7 divide it?",
                 "Cross out multiples of 3, 5 and 7.")
        sol = (f"Primes between {a} and {a + span}: " + (", ".join(map(str, primes)) if primes else "none") + ".", f"That is {ans}.")
        fam = f"PS:count:{a}:{span}"
    elif form == "hcf":
        g = rng.randint(2, 12)
        x, y = rng.sample(range(1, 10), 2)
        while gcd(x, y) != 1:
            x, y = rng.sample(range(1, 10), 2)
        a, b = g * x, g * y
        ans = g
        small = min(p for p in range(2, g + 1) if g % p == 0)
        lcm = a * b // g
        prompt = (f"{nm} has {a} dates and {b} apricots and makes identical plates, using all the fruit. What is the greatest number "
                  f"of plates {nm} can make?" if t else f"What is the highest common factor of {a} and {b}?")
        mis = _mis(ans, (small, "HCF_NOT_HIGHEST"), (lcm, "HCF_LCM_SWAP"))
        hints = ("A common factor divides both numbers.", f"List the factors of {min(a, b)} and test them on {max(a, b)}.",
                 "Choose the highest one that works.")
        sol = (f"Factors of {a}: {', '.join(map(str, _factors(a)))}.", f"Factors of {b}: {', '.join(map(str, _factors(b)))}.",
               f"The highest common factor is {g}.")
        fam = f"PS:hcf:{min(a, b)}:{max(a, b)}"
    elif form == "lcm":
        while True:
            a, b = rng.sample(range(2, 16), 2)
            lcm = a * b // gcd(a, b)
            if lcm <= 150 and gcd(a, b) > 1 or (lcm <= 60 and rng.random() < 0.3):
                break
        ans = lcm
        prompt = (f"One bus leaves every {a} minutes and another every {b} minutes. Both leave at 7:00. After how many minutes do they "
                  f"next leave together?" if t else f"What is the lowest common multiple of {a} and {b}?")
        mis = _mis(ans, (a * b, "LCM_PRODUCT"), (gcd(a, b), "HCF_LCM_SWAP"))
        hints = ("A common multiple is in both times tables.", f"List multiples of {max(a, b)}: {max(a, b)}, {2 * max(a, b)}, ...",
                 f"Stop at the first one that {min(a, b)} also divides.")
        sol = (f"Multiples of {max(a, b)}: " + ", ".join(str(max(a, b) * i) for i in range(1, ans // max(a, b) + 1)) + ".",
               f"The first that is also a multiple of {min(a, b)} is {ans}.")
        fam = f"PS:lcm:{min(a, b)}:{max(a, b)}"
    else:
        n = rng.randint(2, 6)
        ans = n ** 3
        prompt = (f"A big cube is built from small cubes, {n} along each edge. How many small cubes?" if t else f"{n}³ = ?")
        mis = _mis(ans, (3 * n, "CUBE_TRIPLED"), (n * n, "CUBE_TRIPLED"))
        hints = ("A cube number is a number times itself, three times.", f"{n}³ = {n} × {n} × {n}.", f"{n} × {n} = {n * n}; now × {n}.")
        sol = (f"{n} × {n} = {n * n}.", f"{n * n} × {n} = {ans}.")
        fam = f"PS:cube:{n}"
    return _d(fam, prompt, ans, hints, sol, mis)


def _mul_long(item_id, mode, rng):
    t = mode == "transfer"
    a = rng.randint(12, 99) if rng.random() < 0.55 else rng.randint(102, 999)
    b = rng.randint(12, 99)
    while b % 10 == 0:
        b = rng.randint(12, 99)
    ans = a * b
    bo, bt = b % 10, b // 10 * 10
    p1, p2 = a * bo, a * bt
    prompt = (f"A juice factory fills {b} crates with {a} bottles in each. How many bottles is that?" if t
              else f"{a} × {b} = ?")
    partial = (a // 10 * 10) * bt + (a % 10) * bo if a < 100 else None
    mis = _mis(ans, (p1 + a * (b // 10), "PLACEHOLDER_ZERO"), (partial, "PARTIAL_PRODUCT_MISSING"),
               (p1, "PARTIAL_PRODUCT_MISSING"))
    hints = (f"Split {b} into {bt} + {bo}.", f"Work out {a} × {bo} and {a} × {bt}.",
             f"When multiplying by {bt}, put a 0 in the ones place first ({a} × {b // 10}, then × 10).")
    sol = (f"{a} × {bo} = {p1}.", f"{a} × {bt} = {p2}.", f"{p1} + {p2} = {ans}.")
    return _d(f"ML:{a}x{b}", prompt, ans, hints, sol, mis)


def _div_2d(item_id, mode, rng):
    t = mode == "transfer"
    d = rng.choice(list(range(11, 26)) + [30, 32, 35, 40, 45])
    q = rng.randint(3, min(99, 9999 // d))
    n = d * q
    ans = q
    prompt = (f"{n} pupils travel to Jerash in buses with {d} seats. Every bus is full. How many buses are there?" if t
              else f"{n} ÷ {d} = ?")
    mis = _mis(ans, (q - 1, "DIV_ESTIMATE_SLIP"), (q + 1, "DIV_ESTIMATE_SLIP"), (n - d, "DIV_SUBTRACTED"))
    r10 = max(10, round(d, -1))
    hints = (f"Estimate first: {d} is close to {r10}.", f"How many {d}s are in the first part of {n}?",
             f"Check by multiplying your answer by {d}.")
    steps, r = [], 0
    for ch in str(n):
        cur = r * 10 + int(ch)
        qd, r = divmod(cur, d)
        if qd or steps:
            steps.append(f"{cur} ÷ {d} = {qd} ({qd} × {d} = {qd * d}), remainder {r}.")
    sol = tuple(steps) + (f"So {n} ÷ {d} = {q}. Check: {q} × {d} = {n}.",)
    return _d(f"D2:{n}/{d}", prompt, ans, hints, sol, mis)


def _mixed(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("to_improper", "whole_part", "num_part"))
    w, d = rng.randint(1, 5), rng.randint(2, 10)
    a = rng.randint(1, d - 1)
    N = w * d + a
    vis = {"type": "fraction_bars", "bars": [[d, d]] * w + [[a, d]]}
    if form == "to_improper":
        ans = N
        prompt = (f"{nm} has {w} {a}/{d} pizzas, all cut into {d} equal slices. How many slices is that?" if t
                  else f"{w} {a}/{d} = ?/{d}")
        mis = _mis(ans, (w * a + d, "MIXED_WRONG_MULTIPLY"), (w + a, "MIXED_ADDED_PARTS"))
        hints = (f"Each whole is {d}/{d}.", f"{w} wholes = {w} × {d} = {w * d} pieces.", f"Add the extra {a} pieces.")
        sol = (f"{w} wholes = {w * d}/{d}.", f"{w * d} + {a} = {N}, so {w} {a}/{d} = {N}/{d}.")
    elif form == "whole_part":
        ans = w
        prompt = (f"A baker has {N} pieces of cake, each 1/{d} of a cake. How many whole cakes can these pieces make?" if t
                  else f"Write {N}/{d} as a mixed number. How many whole ones are there?")
        mis = _mis(ans, (a, "QUOTIENT_REMAINDER_MIX"), (N - d if w >= 2 else None, "MIXED_ONE_WHOLE"))
        hints = (f"Each whole needs {d} pieces.", f"How many {d}s fit into {N}?", f"{N} ÷ {d} = ? remainder ?")
        sol = (f"{N} ÷ {d} = {w} remainder {a}.", f"So {N}/{d} = {w} {a}/{d}: {w} whole ones.")
    else:
        ans = a
        prompt = (f"A baker has {N} pieces of cake, each 1/{d} of a cake, and makes {w} whole cakes. How many pieces are left over?" if t
                  else f"{N}/{d} = {w} ?/{d}. What is the missing number?")
        mis = _mis(ans, (w, "QUOTIENT_REMAINDER_MIX"), (N - d if w >= 2 else None, "MIXED_ONE_WHOLE"))
        hints = (f"{w} wholes use {w} × {d} pieces.", f"{w} × {d} = {w * d}.", f"{N} − {w * d} = ?")
        sol = (f"{w} wholes = {w * d} pieces.", f"{N} − {w * d} = {a}, so {N}/{d} = {w} {a}/{d}.")
    return _d(f"MIX:{form}:{w}:{a}/{d}", prompt, ans, hints, sol, mis, _vis(mode, vis))


def _fr_sub_unlike(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    if rng.random() < 0.6:
        while True:
            b, d = rng.sample((2, 3, 4, 5, 6, 8, 10, 12), 2)
            a, c = rng.randint(1, b - 1), rng.randint(1, d - 1)
            if F(a, b) > F(c, d):
                break
        ans = F(a, b) - F(c, d)
        L = b * d // gcd(b, d)
        prompt = (f"A water tank is {a}/{b} full. {nm}'s family uses {c}/{d} of the tank. What fraction of the tank is left?" if t
                  else f"{a}/{b} − {c}/{d} = ?")
        across = F(a - c, b - d) if b - d > 0 and a - c >= 0 else None
        mis = _mis(ans, (across, "SUB_ACROSS"), (F(a, b) + F(c, d), "ADDED_INSTEAD"))
        hints = ("You can only subtract pieces of the same size.", f"Use a common denominator: {L}.",
                 f"{a}/{b} = {a * L // b}/{L} and {c}/{d} = {c * L // d}/{L}.")
        sol = (f"{a}/{b} − {c}/{d} = {a * L // b}/{L} − {c * L // d}/{L}.", f"= {a * L // b - c * L // d}/{L}" +
               (f" = {fmt(ans)}." if fmt(ans) != f"{a * L // b - c * L // d}/{L}" else "."))
        fam, vis = f"FSU:{a}/{b}-{c}/{d}", {"type": "fraction_bars", "bars": [[a, b], [c, d]]}
    else:
        d = rng.randint(3, 10)
        a = rng.randint(1, d - 2)
        c = rng.randint(a + 1, d - 1)
        w = rng.randint(2, 4)
        ans = w + F(a, d) - F(c, d)
        prompt = (f"{nm} has {w} {a}/{d} metres of ribbon and uses {c}/{d} of a metre. How much ribbon is left?" if t
                  else f"{w} {a}/{d} − {c}/{d} = ?")
        mis = _mis(ans, (w + F(c - a, d), "SMALLER_FROM_LARGER"), (w + F(a + c, d), "ADDED_INSTEAD"))
        hints = (f"You can't take {c}/{d} from {a}/{d}, so exchange one whole.", f"{w} {a}/{d} = {w - 1} {d + a}/{d}.",
                 f"{d + a}/{d} − {c}/{d} = {d + a - c}/{d}.")
        sol = (f"{w} {a}/{d} = {w - 1} {d + a}/{d}.", f"{d + a}/{d} − {c}/{d} = {d + a - c}/{d}.", f"Answer: {fmt(ans)}.")
        fam, vis = f"FSU:{w} {a}/{d}-{c}/{d}", None
    return _d(fam, prompt, ans, hints, sol, mis, _vis(mode, vis))


def _dec_x10(item_id, mode, rng):
    t = mode == "transfer"
    dp = rng.choice((0, 1, 2, 2))
    n = F(rng.randint(1, 9999 if dp == 0 else 999 if dp == 1 else 9999), 10 ** dp)
    while dp and _dp(n) != dp:
        n = F(rng.randint(1, 999 if dp == 1 else 9999), 10 ** dp)
    p = rng.choice((10, 100, 1000))
    mul = rng.random() < 0.5
    ans = n * p if mul else n / p
    ns = _dec(n)
    k = len(str(p)) - 1
    others = [q for q in (10, 100, 1000) if q != p]
    mis = _mis(ans, *[((n * q if mul else n / q), "PLACES_SHIFT_COUNT") for q in others],
               ((n / p if mul else n * p), "X10_WRONG_DIRECTION"))
    if t and mul and p == 1000 and dp <= 2 and n < 100:
        prompt = f"1 JD = 1000 fils. How many fils are in {_fixed(n, 3)} JD?"
    elif t and mul and n < 10:
        prompt = f"One notebook costs {ns} JD. How much do {p} notebooks cost, in JD?"
    elif t and mul:
        prompt = f"One sack holds {ns} kg of rice. How many kilograms are in {p} sacks?"
    elif t:
        prompt = f"{p} identical marbles have a total mass of {ns} g. What is the mass of one marble, in grams?"
    else:
        prompt = f"{ns} {'×' if mul else '÷'} {p} = ?"
    hints = (f"{'Multiplying' if mul else 'Dividing'} by {p} moves every digit {k} place{'s' if k > 1 else ''} to the "
             f"{'left' if mul else 'right'}.", f"{p} has {k} zero{'s' if k > 1 else ''}, so move {k} place{'s' if k > 1 else ''}.",
             "Fill empty places with zeros." if mul else "Put a 0 before the point if there are no ones.")
    sol = (f"Move the digits of {ns} {k} place{'s' if k > 1 else ''} to the {'left' if mul else 'right'}.",
           f"{ns} {'×' if mul else '÷'} {p} = {_dec(ans)}.")
    return _d(f"X10:{ns}{'x' if mul else '/'}{p}", prompt, ans, hints, sol, mis, display=_dec(ans))


def _dec_round(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    target = rng.choice(("whole", "tenth", "hundredth"))
    step = {"whole": F(1), "tenth": F(1, 10), "hundredth": F(1, 100)}[target]
    dp = {"whole": rng.choice((1, 2)), "tenth": 2, "hundredth": 3}[target]
    while True:
        x = F(rng.randint(10 ** dp, 50 * 10 ** dp), 10 ** dp)
        if (x / step).denominator != 1:
            break
    if rng.random() < 0.15:  # exact halfway case
        x = floor(x / step) * step + step / 2
    ans = _round_frac(x, step)
    lo = floor(x / step) * step
    other = lo + step if ans == lo else lo
    wrong_places = [(_round_frac(x, s), "ROUND_WRONG_PLACE") for s in (F(1), F(1, 10), F(1, 100)) if s != step]
    mis = _mis(ans, (other, "ROUND_WRONG_WAY"), *wrong_places)
    xs = _dec(x)
    out_dp = {"whole": 0, "tenth": 1, "hundredth": 2}[target]
    prompt = ({"whole": f"A bag of rice has a mass of {xs} kg. Round the mass to the nearest whole kilogram.",
               "tenth": f"{nm} ran 100 m in {xs} seconds. Round the time to the nearest tenth of a second.",
               "hundredth": f"A price works out at {xs} JD. Round it to the nearest hundredth of a dinar."}[target] if t
              else f"Round {xs} to the nearest {target}.")
    nxt = {"whole": "tenths", "tenth": "hundredths", "hundredth": "thousandths"}[target]
    digit = int((x * 10 ** (out_dp + 1)) % 10)
    hints = (f"Find the two numbers with {out_dp} decimal place{'s' if out_dp != 1 else ''} that {xs} is between.",
             f"{xs} is between {_fixed(lo, out_dp)} and {_fixed(lo + step, out_dp)}.",
             f"Look at the {nxt} digit: 5 or more rounds up.")
    sol = (f"{xs} is between {_fixed(lo, out_dp)} and {_fixed(lo + step, out_dp)}.",
           f"The {nxt} digit is {digit}, so round {'up' if digit >= 5 else 'down'}.", f"Answer: {_fixed(ans, out_dp)}.")
    return _d(f"DRND:{target}:{xs}", prompt, ans, hints, sol, mis, display=_fixed(ans, out_dp))


def _dec_sub(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("1-2", "2-1", "w-2", "jd"))
    # Amounts are held in thousandths (fils for JD) so every form is exact.
    while True:
        if form == "1-2":
            a, b, da, db = rng.randint(21, 99) * 100, rng.randint(101, 1999) * 10, 1, 2
        elif form == "2-1":
            a, b, da, db = rng.randint(201, 999) * 10, rng.randint(11, 99) * 100, 2, 1
        elif form == "w-2":
            a, b, da, db = rng.randint(2, 20) * 1000, rng.randint(101, 1999) * 10, 0, 2
        else:  # whole dinars minus a price in JD and fils (multiples of 50 fils)
            a, b, da, db = rng.randint(2, 20) * 1000, rng.randint(21, 399) * 50, 0, 3
        # Keep each number's written decimal places honest (no 3.0 or 2.50).
        if form == "jd":
            ok = b % 1000 != 0
        else:
            ok = all(v % (10 ** (3 - k)) == 0 and (k == 0 or v % (10 ** (4 - k))) for v, k in ((a, da), (b, db)))
        if b < a and ok:
            break
    x, y = F(a, 1000), F(b, 1000)
    ans = x - y
    xs, ys = _fixed(x, da), _fixed(y, db)
    if form == "jd":
        prompt = (f"{nm} pays for a book costing {ys} JD with {xs} JD. How much change, in JD?" if t
                  else f"{xs} JD − {ys} JD = ? JD")
    elif t:
        prompt = f"A ribbon is {xs} m long. {nm} cuts off {ys} m. How long is the ribbon now, in metres?"
    else:
        prompt = f"{xs} − {ys} = ?"
    mis = _mis(ans, (F(_smaller_from_larger(a, b), 1000), "SMALLER_FROM_LARGER"), (x + y, "ADDED_INSTEAD"))
    places = max(_dp(x), _dp(y), 1)
    hints = ("Line up the decimal points.", f"Give both numbers the same number of decimal places: {_fixed(x, places)} and {_fixed(y, places)}.",
             "Subtract from the right, exchanging when the top digit is smaller.")
    sol = (f"{_fixed(x, places)} − {_fixed(y, places)}.", f"= {_fixed(ans, places)}.")
    return _d(f"DSUB:{xs}-{ys}", prompt, ans, hints, sol, mis, display=_dec(ans))


# ============================================================ GRADE 6 (advanced)
def _dec_mul(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    if rng.random() < 0.5:
        dx = rng.choice((1, 2))
        xi = rng.randint(11, 99) if dx == 1 else rng.randint(101, 999)
        while xi % 10 == 0:
            xi += 1
        m = rng.randint(2, 9)
        x = F(xi, 10 ** dx)
        ans = x * m
        prompt = (f"A litre of olive oil costs {_dec(x)} JD in a story shop. How much do {m} litres cost, in JD?" if t
                  else f"{_dec(x)} × {m} = ?")
        mis = _mis(ans, (xi * m, "DEC_MUL_PLACES"), (F(xi * m, 10 ** (dx - 1)) if dx > 1 else None, "DEC_MUL_PLACES"),
                   (F(xi * m, 10 ** (dx + 1)), "DEC_MUL_PLACES"))
        hints = (f"Ignore the point and work out {xi} × {m}.", f"{_dec(x)} has {dx} decimal place{'s' if dx > 1 else ''}.",
                 f"Put {dx} decimal place{'s' if dx > 1 else ''} in the answer.")
        sol = (f"{xi} × {m} = {xi * m}.", f"{_dec(x)} has {dx} decimal place{'s' if dx > 1 else ''}, so the answer is {_dec(ans)}.")
        fam = f"DMUL:{_dec(x)}x{m}"
    else:
        dx, dy = rng.choice(((1, 1), (2, 1), (1, 1)))
        xi = rng.randint(2, 99) if dx == 1 else rng.randint(101, 499)
        yi = rng.randint(2, 9)
        while xi % 10 == 0:
            xi += 1
        x, y = F(xi, 10 ** dx), F(yi, 10)
        ans = x * y
        total = dx + dy
        prompt = (f"A rope is {_dec(x)} m long. {nm} uses {_dec(y)} of it. How many metres is that?" if t
                  else f"{_dec(x)} × {_dec(y)} = ?")
        mis = _mis(ans, (F(xi * yi, 10 ** max(dx, dy)), "DEC_MUL_PLACES"), (F(xi * yi, 10 ** (total - 1)), "DEC_MUL_PLACES"))
        hints = (f"Ignore the points and work out {xi} × {yi}.", "Count the decimal places in both numbers altogether.",
                 f"The answer needs {total} decimal places.")
        sol = (f"{xi} × {yi} = {xi * yi}.", f"{dx} + {dy} = {total} decimal places.", f"So the answer is {_dec(ans)}.")
        fam = f"DMUL:{_dec(x)}x{_dec(y)}"
    return _d(fam, prompt, ans, hints, sol, mis, display=_dec(ans))


def _fr_div_whole(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    b = rng.randint(2, 9)
    a = rng.randint(1, b - 1)
    n = rng.randint(2, 6)
    ans = F(a, b * n)
    prompt = ((f"{a}/{b} of a cake is shared equally among {n} friends. What fraction of the whole cake does each friend get?"
               if rng.random() < 0.5 else
               f"{nm} pours {a}/{b} of a litre of juice equally into {n} cups. How many litres are in each cup?") if t
              else f"{a}/{b} ÷ {n} = ?")
    mis = _mis(ans, (F(a * n, b), "FR_DIV_MULTIPLIED"), (F(b * n, a), "FR_DIV_FLIPPED_WRONG"))
    hints = (f"Dividing by {n} means sharing into {n} equal parts, so the answer is smaller.",
             f"Dividing by {n} is the same as multiplying by 1/{n}.", f"{a}/{b} × 1/{n} = {a}/{b * n}.")
    sol = (f"{a}/{b} ÷ {n} = {a}/{b} × 1/{n}.", f"= {a}/{b * n}" + (f" = {fmt(ans)}." if fmt(ans) != f"{a}/{b * n}" else "."))
    return _d(f"FDW:{a}/{b}:{n}", prompt, ans, hints, sol, mis, _vis(mode, {"type": "fraction_bars", "bars": [[a, b]]}))


def _simplest(num, den):
    f = F(num, den)
    return f.numerator, f.denominator


def _fdp(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("frac_pct", "pct_dec", "dec_pct", "dec_frac", "pct_frac"))
    vis = None
    if form == "frac_pct":
        b = rng.choice((2, 4, 5, 10, 20, 25, 50))
        a = rng.randint(1, b - 1)
        ans = F(100 * a, b)
        k = rng.randint(1, 3)
        prompt = (f"{nm} answered {a * k} out of {b * k} quiz questions correctly. What percentage is that? (Type the number only.)" if t
                  else f"{a}/{b} = ?%  (type the number only)")
        mis = _mis(ans, (int(f"{a}{b}"), "FRACTION_DIGITS_AS_PERCENT"), (F(a, b), "PERCENT_NO_MULTIPLY"))
        hints = ("Percent means 'out of 100'.", f"Make the bottom number 100: {b} × {100 // b} = 100.",
                 f"Do the same to the top: {a} × {100 // b}.")
        sol = (f"{a}/{b} = {a * (100 // b)}/100.", f"That is {fmt(ans)}%.")
        vis, fam = {"type": "fraction_bars", "bars": [[a, b]]}, f"FDP:fp:{a}/{b}"
    elif form == "pct_dec":
        p = rng.randint(1, 99)
        ans = F(p, 100)
        prompt = (f"A drink is {p}% orange juice. Write {p}% as a decimal." if t else f"Write {p}% as a decimal.")
        mis = _mis(ans, (p, "PERCENT_NO_DIVIDE"), (F(p, 10), "PLACES_SHIFT_COUNT"))
        hints = ("Percent means 'out of 100'.", f"{p}% = {p}/100.", "Dividing by 100 moves the digits two places to the right.")
        sol = (f"{p}% = {p}/100.", f"{p} ÷ 100 = {_dec(ans)}.")
        fam = f"FDP:pd:{p}"
    elif form == "dec_pct":
        k = rng.randint(1, 99)
        x = F(k, 100)
        ans = k
        prompt = (f"{_dec(x)} of the pupils in a class walk to school. What percentage is that? (Type the number only.)" if t
                  else f"{_dec(x)} = ?%  (type the number only)")
        mis = _mis(ans, (F(k, 10), "PLACES_SHIFT_COUNT"), (x, "PERCENT_NO_MULTIPLY"))
        hints = ("Percent means 'out of 100'.", "Multiply by 100 to change a decimal to a percentage.",
                 "Multiplying by 100 moves the digits two places to the left.")
        sol = (f"{_dec(x)} × 100 = {k}.", f"So {_dec(x)} = {k}%.")
        fam = f"FDP:dp:{k}"
    else:
        k = 5 * rng.randint(1, 19)
        num, den = _simplest(k, 100)
        ans = num
        if form == "dec_frac":
            src = _dec(F(k, 100))
            prompt = (f"{nm} has read {src} of a book. As a fraction in its simplest form that is ?/{den}. What is the missing number?" if t
                      else f"{src} = ?/{den}  (simplest form)")
        else:
            src = f"{k}%"
            prompt = (f"{k}% of the trees in an orchard are olive trees. As a fraction in its simplest form that is ?/{den}. "
                      f"What is the missing number?" if t else f"{k}% = ?/{den}  (simplest form)")
        mis = _mis(ans, (k, "PERCENT_NO_DIVIDE"))
        g = 100 // den
        hints = (f"Write {src} as hundredths: {k}/100.", f"Divide top and bottom by the same number to get {den} at the bottom.",
                 f"100 ÷ {g} = {den}, so divide {k} by {g} too.")
        sol = (f"{src} = {k}/100.", f"{k} ÷ {g} = {num} and 100 ÷ {g} = {den}.", f"So {src} = {num}/{den}.")
        fam = f"FDP:{form}:{k}"
    return _d(fam, prompt, ans, hints, sol, mis, _vis(mode, vis), display=_dec(ans))


def _pct_change(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("sale", "increase", "find_pct"))
    if form in ("sale", "increase"):
        P = rng.randint(4, 120) * 5
        p = rng.choice((5, 10, 15, 20, 25, 30, 40, 50) if form == "sale" else (5, 10, 15, 20, 25, 50))
        change = F(P * p, 100)
        down = form == "sale"
        ans = P - change if down else P + change
        thing = "book" if P <= 30 else "school bag" if P <= 100 else "bicycle"
        if t:
            prompt = (f"In a shop in Amman a {thing} costs {P} JD. In a sale it is {p}% off. What is the sale price in JD?" if down
                      else f"A {thing} cost {P} JD. The price goes up by {p}%. What is the new price in JD?")
        else:
            prompt = f"{'Decrease' if down else 'Increase'} {P} JD by {p}%."
        mis = _mis(ans, (change, "PCT_CHANGE_ONLY"), ((P - p) if down else (P + p), "PERCENT_AS_NUMBER"),
                   ((P + change) if down else (P - change), "PCT_WRONG_DIRECTION"))
        hints = (f"First find {p}% of {P}.", f"{p}% of {P} = {p}/100 × {P} = {_dec(change)}.",
                 f"Then {'take it away from' if down else 'add it to'} {P}.")
        sol = (f"{p}% of {P} = {_dec(change)} JD.", f"{P} {'−' if down else '+'} {_dec(change)} = {_dec(ans)} JD.")
        fam = f"PCH:{form}:{P}:{p}"
    else:
        P = 20 * rng.randint(1, 20)
        p = rng.choice((5, 10, 15, 20, 25, 50))
        P2 = P * (100 + p) // 100
        ans = p
        prompt = (f"The price of a {('book' if P <= 30 else 'school bag' if P <= 100 else 'bicycle')} went up from {P} JD to {P2} JD. "
                  f"What is the percentage increase? (Type the number only.)" if t
                  else f"{P} increases to {P2}. What is the percentage increase? (Type the number only.)")
        mis = _mis(ans, (P2 - P, "PCT_CHANGE_ONLY"), (F(100 * (P2 - P), P2), "PCT_WRONG_BASE"))
        hints = ("Find the change first.", f"Change = {P2} − {P} = {P2 - P}.", f"Compare the change with the ORIGINAL: {P2 - P}/{P} × 100.")
        sol = (f"Change = {P2 - P}.", f"{P2 - P}/{P} = {fmt(F(P2 - P, P))}.", f"× 100 = {p}%.")
        fam = f"PCH:pct:{P}:{p}"
    return _d(fam, prompt, ans, hints, sol, mis, display=_dec(ans))


def _proportion(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("unit_price", "recipe", "ratio_missing"))
    if form == "unit_price":
        n = rng.randint(2, 8)
        u = 50 * rng.randint(2, 40)  # fils per item
        m = rng.randint(2, 12)
        while m == n:
            m = rng.randint(2, 12)
        C = F(n * u, 1000)
        ans = F(m * u, 1000)
        thing = rng.choice(("pens", "notebooks", "bottles of water", "bread rolls"))
        prompt = (f"At a shop in Irbid, {n} {thing} cost {_fixed(C, 3)} JD. How much do {m} {thing} cost, in JD?" if t
                  else f"{n} pens cost {_fixed(C, 3)} JD. What do {m} pens cost, in JD?")
        mis = _mis(ans, (C + (m - n), "PROPORTION_ADDITIVE"), (C * m, "UNIT_NOT_FOUND"))
        hints = ("Find the cost of ONE first.", f"1 costs {_fixed(C, 3)} ÷ {n} = {_fixed(F(u, 1000), 3)} JD.",
                 f"Then multiply by {m}.")
        sol = (f"1 item: {_fixed(C, 3)} ÷ {n} = {_fixed(F(u, 1000), 3)} JD.", f"{m} items: {m} × {_fixed(F(u, 1000), 3)} = {_fixed(ans, 3)} JD.")
        fam, disp = f"PRO:unit:{n}:{u}:{m}", _fixed(ans, 3)
    elif form == "recipe":
        p = rng.randint(2, 6)
        g = 10 * rng.randint(5, 15)
        tgt = rng.randint(2, 12)
        while tgt == p:
            tgt = rng.randint(2, 12)
        q = p * g
        ans = tgt * g
        prompt = (f"{nm}'s family recipe for mansaf uses {q} g of rice for {p} people. How many grams of rice are needed for {tgt} people?" if t
                  else f"A recipe uses {q} g of rice for {p} people. How much rice for {tgt} people, in grams?")
        mis = _mis(ans, (q + (tgt - p), "PROPORTION_ADDITIVE"), (q * tgt, "UNIT_NOT_FOUND"))
        hints = ("Find the amount for ONE person first.", f"{q} ÷ {p} = {g} g per person.", f"Multiply by {tgt}.")
        sol = (f"1 person: {q} ÷ {p} = {g} g.", f"{tgt} people: {tgt} × {g} = {ans} g.")
        fam, disp = f"PRO:recipe:{p}:{g}:{tgt}", None
    else:
        a, b = rng.randint(1, 9), rng.randint(1, 9)
        while a == b:
            b = rng.randint(1, 9)
        k = rng.randint(2, 9)
        ans = b * k
        prompt = (f"A paint colour uses red and white paint in the ratio {a} : {b}. {nm} uses {a * k} tins of red. "
                  f"How many tins of white are needed?" if t else f"{a} : {b} = {a * k} : ?")
        mis = _mis(ans, (b + (a * k - a), "PROPORTION_ADDITIVE"))
        hints = ("Equal ratios are made by multiplying both parts by the same number.", f"{a} × ? = {a * k}.",
                 f"Multiply {b} by {k} too.")
        sol = (f"{a} × {k} = {a * k}.", f"{b} × {k} = {ans}.", f"So {a} : {b} = {a * k} : {ans}.")
        fam, disp = f"PRO:ratio:{a}:{b}:{k}", None
    return _d(fam, prompt, ans, hints, sol, mis, display=disp)


# ============================================================ gap-filling skills
# Grade 3: mental addition and subtraction strategies.
def _mental(item_id, mode, rng):
    t, nm, thing = mode == "transfer", rng.choice(NAMES), rng.choice(_THINGS)
    form = rng.choice(("near_add", "near_sub", "missing_add", "missing_sub", "difference"))
    if form in ("near_add", "near_sub"):
        if rng.random() < 0.3:
            base = 100
            e = rng.choice((-2, -1, 1, 2))
            a = rng.randint(120, 850) if form == "near_add" else rng.randint(240, 990)
        else:
            base = 10 * rng.randint(1, 9)
            e = rng.choice((-2, -1, 1, 2))
            a = rng.randint(23, 380) if form == "near_add" else rng.randint(base + 15, 400)
        b = base + e
        fix = "take away" if (e < 0) == (form == "near_add") else "add"
        if form == "near_add":
            ans, first = a + b, a + base
            mis = _mis(ans, (a + base - e, "COMPENSATE_WRONG_WAY"), (first, "COMPENSATE_FORGOT"))
            prompt = (f"{nm} has {a} {thing} and is given {b} more. How many {thing} does {nm} have now?" if t
                      else f"{a} + {b} = ?")
            reason = f"you added {abs(e)} too {'many' if e < 0 else 'few'}"
            sol = (f"{b} is {abs(e)} {'less' if e < 0 else 'more'} than {base}.", f"{a} + {base} = {first}.",
                   f"{'Take away' if fix == 'take away' else 'Add'} {abs(e)} because {reason}: "
                   f"{first} {'−' if fix == 'take away' else '+'} {abs(e)} = {ans}.")
        else:
            ans, first = a - b, a - base
            mis = _mis(ans, (a - base + e, "COMPENSATE_WRONG_WAY"), (first, "COMPENSATE_FORGOT"),
                       (_smaller_from_larger(a, b) if len(str(b)) <= len(str(a)) else None, "SMALLER_FROM_LARGER"))
            prompt = (f"{nm} has {a} {thing} and gives away {b}. How many {thing} are left?" if t
                      else f"{a} − {b} = ?")
            reason = f"you took away {abs(e)} too {'many' if e < 0 else 'few'}"
            sol = (f"{b} is {abs(e)} {'less' if e < 0 else 'more'} than {base}.", f"{a} − {base} = {first}.",
                   f"{'Add' if fix == 'add' else 'Take away'} {abs(e)} because {reason}: "
                   f"{first} {'+' if fix == 'add' else '−'} {abs(e)} = {ans}.")
        op = "+" if form == "near_add" else "−"
        hints = (f"{b} is close to {base}. Use {base} instead, then adjust.",
                 f"Work out {a} {op} {base} first.",
                 f"Then {fix} {abs(e)}, because {reason}.")
        fam = f"MEN:{form}:{a}:{b}"
    elif form == "missing_add":
        a = rng.randint(15, 450)
        x = rng.randint(6, 450)
        c = a + x
        ans = x
        prompt = (f"{nm} has {a} {thing} and wants {c}. How many more {thing} does {nm} need?" if t
                  else f"{a} + ? = {c}")
        mis = _mis(ans, (a + c, "MISSING_WRONG_OPERATION"), (_smaller_from_larger(c, a), "SMALLER_FROM_LARGER"))
        nt = (a // 10 + 1) * 10
        hints = ("The total and one part are known. Take the part away from the total.",
                 f"Work out {c} − {a}, or count on from {a} to {c}.",
                 f"Count on: {a} to {nt} is {nt - a}, then {nt} to {c} is {c - nt}." if c >= nt else f"{c} − {a} = ?")
        sol = (f"The missing part is {c} − {a}.", f"{c} − {a} = {x}.", f"Check: {a} + {x} = {c}.")
        fam = f"MEN:madd:{a}:{c}"
    elif form == "missing_sub":
        if rng.random() < 0.5:
            a = rng.randint(60, 500)
            c = rng.randint(5, a - 5)
            ans = a - c
            prompt = (f"{nm} had {a} {thing} and gave some away. Now {nm} has {c}. How many were given away?" if t
                      else f"{a} − ? = {c}")
            mis = _mis(ans, (a + c, "MISSING_WRONG_OPERATION"))
            hints = ("Use the fact family: the amount taken away and the amount left make the start.",
                     f"? + {c} = {a}.", f"Work out {a} − {c}.")
            sol = (f"The amount taken away is {a} − {c}.", f"{a} − {c} = {ans}.", f"Check: {a} − {ans} = {c}.")
            fam = f"MEN:msub1:{a}:{c}"
        else:
            b = rng.randint(5, 300)
            c = rng.randint(5, 300)
            while c == b:
                c = rng.randint(5, 300)
            ans = b + c
            prompt = (f"{nm} gave away {b} {thing} and has {c} left. How many {thing} did {nm} have at the start?" if t
                      else f"? − {b} = {c}")
            mis = _mis(ans, (abs(c - b), "MISSING_WRONG_OPERATION"))
            hints = ("The start number is the biggest number in a subtraction.",
                     "What was taken away and what is left add up to the start.", f"Work out {b} + {c}.")
            sol = (f"Start = taken away + left = {b} + {c}.", f"{b} + {c} = {ans}.", f"Check: {ans} − {b} = {c}.")
            fam = f"MEN:msub2:{b}:{c}"
    else:
        h = 100 * rng.randint(2, 9)
        a = h + rng.randint(1, 9)
        b = h - rng.randint(1, 9)
        ans = a - b
        prompt = (f"A book has {a} pages. {nm} has read {b} pages. How many pages are left to read?" if t
                  else f"{a} − {b} = ?")
        mis = _mis(ans, (_smaller_from_larger(a, b), "SMALLER_FROM_LARGER"), (_borrow_not_reduced(a, b), "BORROW_NOT_REDUCED"))
        hints = ("The numbers are close together. Count on from the smaller one.",
                 f"From {b} to {h} is {h - b}.", f"From {h} to {a} is {a - h}. Add the two jumps.")
        sol = (f"{b} to {h}: {h - b}.", f"{h} to {a}: {a - h}.", f"{h - b} + {a - h} = {ans}, so {a} − {b} = {ans}.")
        fam = f"MEN:diff:{a}:{b}"
    return _d(fam, prompt, ans, hints, sol, mis)


# Grade 4: comparing and ordering numbers to 999 999.
def _make_digits(rng, with_zero):
    pool = list(range(1, 10))
    ds = rng.sample(pool, 4 if with_zero else 5)
    if with_zero:
        ds.append(0)
    rng.shuffle(ds)
    return ds


def _compare_large(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("larger", "smaller", "order", "largest_digits", "smallest_digits"))
    if form in ("larger", "smaller"):
        big = form == "larger"
        L = rng.choice((4, 5, 6))
        if rng.random() < 0.5:  # different lengths: the shorter number has the bigger first digit
            short = rng.randint(6 * 10 ** (L - 2), 10 ** (L - 1) - 1)
            long_ = rng.randint(10 ** (L - 1), 3 * 10 ** (L - 1) - 1)
            nums = [short, long_]
            first_digit_pick = short if big else long_
        else:  # same length, same leading digits, first difference further right
            a = rng.randint(10 ** (L - 1), 10 ** L - 1)
            i = rng.randint(1, L - 1)
            ds = list(str(a))
            ds[i] = str((int(ds[i]) + rng.randint(1, 9)) % 10)
            for j in range(i + 1, L):
                ds[j] = str(rng.randint(0, 9))
            b = int("".join(ds))
            nums = [a, b]
            first_digit_pick = None
        rng.shuffle(nums)
        ans = max(nums) if big else min(nums)
        other = min(nums) if big else max(nums)
        mis = _mis(ans, (first_digit_pick, "COMPARED_FIRST_DIGIT"), (other, "COMPARE_REVERSED"))
        x, y = nums
        word = "larger" if big else "smaller"
        prompt = (f"One football match had {x:,} fans and another had {y:,} fans. Type the {'bigger' if big else 'smaller'} crowd." if t
                  else f"Which is {word}: {x:,} or {y:,}? Type it.")
        hints = ("First count the digits: a number with more digits is larger.",
                 "If they have the same number of digits, compare the digits from the left.",
                 f"{x:,} has {len(str(x))} digits; {y:,} has {len(str(y))} digits.")
        if len(str(x)) != len(str(y)):
            sol = (f"{max(nums):,} has more digits than {min(nums):,}, so it is larger.", f"The {word} number is {ans:,}.")
        else:
            k = next(j for j in range(L) if str(x)[j] != str(y)[j])
            sol = (f"Both have {L} digits. The first different digit is in the {PLACES[L - 1 - k]} place.",
                   f"{max(nums):,} > {min(nums):,}, so the {word} number is {ans:,}.")
        fam = f"CLG:{form}:{min(nums)}:{max(nums)}"
    elif form == "order":
        nums = []
        while len(nums) < 4:
            L = rng.choice((4, 5, 5, 6))
            lead = rng.randint(1, 9)
            v = lead * 10 ** (L - 1) + rng.randint(0, 10 ** (L - 1) - 1)
            if v not in nums:
                nums.append(v)
        pos = rng.randint(1, 2)
        srt = sorted(nums)
        ans = srt[pos]
        by_first = sorted(nums, key=str)
        mis = _mis(ans, (by_first[pos], "COMPARED_FIRST_DIGIT"), (srt[3 - pos], "COMPARE_REVERSED"))
        listed = "; ".join(f"{v:,}" for v in nums)
        prompt = (f"Four schools collected these numbers of bottle tops: {listed}. Put them in order from smallest to largest. "
                  f"Which number is {_ordinal(pos + 1)}?" if t
                  else f"Order these numbers from smallest to largest: {listed}. Which number is {_ordinal(pos + 1)}?")
        hints = ("Group the numbers by how many digits they have.", "Fewer digits means smaller.",
                 "Within a group, compare digits from the left.")
        sol = ("In order: " + " < ".join(f"{v:,}" for v in srt) + ".", f"The {_ordinal(pos + 1)} number is {ans:,}.")
        fam = f"CLG:order:{pos}:" + "-".join(map(str, srt))
    else:
        largest = form == "largest_digits"
        ds = _make_digits(rng, with_zero=rng.random() < (0.4 if largest else 0.7))
        desc = sorted(ds, reverse=True)
        asc = sorted(ds)
        if largest:
            ans = int("".join(map(str, desc)))
            mis = _mis(ans, (int("".join(map(str, asc))), "COMPARE_REVERSED"))
        else:
            nz = min(d for d in ds if d)
            rest = sorted(ds)
            rest.remove(nz)
            ans = int(str(nz) + "".join(map(str, rest)))
            mis = _mis(ans, (int("".join(map(str, asc))) if 0 in ds else None, "LEADING_ZERO"),
                       (int("".join(map(str, desc))), "COMPARE_REVERSED"))
        cards = ", ".join(map(str, ds))
        word = "largest" if largest else "smallest"
        prompt = (f"{nm} has five digit cards: {cards}. Using each card once, what is the {word} 5-digit number {nm} can make?" if t
                  else f"Using each of the digits {cards} once, make the {word} 5-digit number.")
        hints = ("The left-most digit has the biggest value.",
                 "Put the largest digit first, then the next largest, and so on." if largest
                 else "Put the smallest digit first, then the next smallest, and so on.",
                 "A 5-digit number cannot start with 0." if 0 in ds else "Use every card exactly once.")
        sol = ((f"Digits from largest to smallest: {', '.join(map(str, desc))}.",) if largest else
               ((f"0 cannot go first, so start with {min(d for d in ds if d)}, then 0, then the rest from smallest up.",)
                if 0 in ds else (f"Digits from smallest to largest: {', '.join(map(str, asc))}.",))) + (
               f"The {word} number is {ans:,}.",)
        fam = f"CLG:{form}:" + "".join(map(str, sorted(ds)))
    return _d(fam, prompt, ans, hints, sol, mis, display=f"{ans:,}")


# Grade 5: written addition and subtraction with large numbers, estimation, two steps.
def _addsub_large(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("add", "sub", "two_step", "estimate", "missing"))
    if form == "add":
        a, b = rng.randint(10_000, 699_999), rng.randint(1_000, 299_999)
        ans = a + b
        lo, hi = sorted((a, b))
        misaligned = hi + lo * 10 ** (len(str(hi)) - len(str(lo))) if len(str(a)) != len(str(b)) else None
        mis = _mis(ans, (_no_carry_add(a, b), "NO_CARRY"), (misaligned, "COLUMN_MISALIGNED"))
        prompt = (f"A date farm in the Jordan Valley sold {a:,} kg of dates one year and {b:,} kg the next. How many kilograms altogether?" if t
                  else f"{a:,} + {b:,} = ?")
        hints = ("Line up the ones under the ones.", "Add each column from the right, carrying when a column makes 10 or more.",
                 f"Ones: {a % 10} + {b % 10} = {a % 10 + b % 10}.")
        sol = _add_steps(a, b)
        fam = f"ASL:add:{a}:{b}"
    elif form == "sub":
        a = _with_zero(rng, 100_001, 900_009)
        b = rng.randint(1_000, a - 1_000)
        ans = a - b
        mis = _mis(ans, (_smaller_from_larger(a, b), "SMALLER_FROM_LARGER"), (_borrow_not_reduced(a, b), "BORROW_NOT_REDUCED"),
                   (a + b, "ADDED_INSTEAD"))
        prompt = (f"A charity aimed to collect {a:,} fils. So far it has {b:,} fils. How many more fils does it need?" if t
                  else f"{a:,} − {b:,} = ?")
        hints = ("Line up the ones under the ones and start from the right.",
                 "If the top digit is smaller, exchange 1 from the next place to the left.",
                 "Exchanging across zeros: each zero you pass becomes 9.")
        sol = _sub_steps(a, b)
        fam = f"ASL:sub:{a}:{b}"
    elif form == "two_step":
        a = rng.randint(20_000, 500_000)
        b = rng.randint(1_000, 99_999)
        c = rng.randint(1_000, a)
        ans = a + b - c
        mis = _mis(ans, (a + b + c, "TWO_STEP_ALL_ADDED"), (a + b, "TWO_STEP_STOPPED"), (a - b - c, "TWO_STEP_ALL_SUBTRACTED"))
        prompt = (f"A water reservoir held {a:,} cubic metres. After rain, {b:,} cubic metres flowed in. Then {c:,} cubic metres "
                  f"were used. How many cubic metres are in the reservoir now?" if t
                  else f"{a:,} + {b:,} − {c:,} = ?")
        hints = ("There are two steps. Do them in order.", f"First: {a:,} + {b:,}.", f"Then take away {c:,}.")
        sol = (f"{a:,} + {b:,} = {a + b:,}.", f"{a + b:,} − {c:,} = {ans:,}.")
        fam = f"ASL:two:{a}:{b}:{c}"
    elif form == "estimate":
        place = rng.choice((1000, 10_000))
        a = rng.randint(10_000, 899_999)
        b = rng.randint(10_000, 899_999)
        add = rng.random() < 0.5
        if not add and b > a:
            a, b = b, a
        ra, rb = _round_int(a, place), _round_int(b, place)
        ans = ra + rb if add else ra - rb
        exact = a + b if add else a - b
        alt = place // 10 if place == 10_000 else place * 10
        wrong_place = _round_int(a, alt) + _round_int(b, alt) if add else _round_int(a, alt) - _round_int(b, alt)
        mis = _mis(ans, (exact, "ESTIMATE_EXACT"), (wrong_place, "ROUND_WRONG_PLACE"))
        op = "+" if add else "−"
        prompt = (f"A stadium sold {a:,} tickets in one season and {b:,} in the next. Estimate the "
                  f"{'total' if add else 'difference'} by rounding each number to the nearest {place:,}." if t
                  else f"Estimate {a:,} {op} {b:,} by rounding each number to the nearest {place:,}.")
        hints = ("Round each number first, then calculate.", f"{a:,} rounds to {ra:,}.", f"{b:,} rounds to {rb:,}.")
        sol = (f"{a:,} ≈ {ra:,} and {b:,} ≈ {rb:,}.", f"{ra:,} {op} {rb:,} = {ans:,}.")
        fam = f"ASL:est:{place}:{op}:{a}:{b}"
    else:
        b = rng.randint(1_000, 400_000)
        x = rng.randint(1_000, 400_000)
        if rng.random() < 0.5:
            c = b + x
            ans = x
            prompt = (f"A school library needs {c:,} fils for new books. It already has {b:,} fils. How many more fils are needed?" if t
                      else f"? + {b:,} = {c:,}")
            mis = _mis(ans, (b + c, "MISSING_WRONG_OPERATION"))
            hints = ("A part is missing: take the known part away from the total.", f"Work out {c:,} − {b:,}.",
                     "Check by adding your answer to the known part.")
            sol = (f"? = {c:,} − {b:,} = {ans:,}.", f"Check: {ans:,} + {b:,} = {c:,}.")
            fam = f"ASL:madd:{b}:{c}"
        else:
            a = b + x
            ans = b
            prompt = (f"A town had {a:,} trees. After some were cut down, {x:,} trees are left. How many were cut down?" if t
                      else f"{a:,} − ? = {x:,}")
            mis = _mis(ans, (a + x, "MISSING_WRONG_OPERATION"))
            hints = ("What was taken away plus what is left makes the start.", f"Work out {a:,} − {x:,}.",
                     "Check by subtracting your answer from the start.")
            sol = (f"? = {a:,} − {x:,} = {ans:,}.", f"Check: {a:,} − {ans:,} = {x:,}.")
            fam = f"ASL:msub:{a}:{x}"
    return _d(fam, prompt, ans, hints, sol, mis, display=f"{ans:,}")


# Grade 5: multiplying a fraction or mixed number by a whole number.
def _fr_mul_whole(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("fw", "wf", "mixed"))
    b = rng.randint(2, 12)
    a = rng.randint(1, b - 1)
    n = rng.randint(2, 9)
    if form == "mixed":
        w = rng.randint(1, 4)
        x = w + F(a, b)
        ans = x * n
        prompt = (f"A recipe needs {w} {a}/{b} cups of flour for one tray of ka'ak. How many cups are needed for {n} trays?" if t
                  else f"{w} {a}/{b} × {n} = ?")
        mis = _mis(ans, (w * n + F(a, b), "MIXED_MUL_PART"), (w + F(a * n, b), "MIXED_MUL_PART"),
                   (F(w * b + a, b * n), "FR_MUL_DIVIDED"))
        hints = ("Multiply the whole number part and the fraction part, then add.",
                 f"{w} × {n} = {w * n}.", f"{a}/{b} × {n} = {a * n}/{b}.")
        sol = (f"{w} × {n} = {w * n}.", f"{a}/{b} × {n} = {a * n}/{b}" + (f" = {fmt(F(a * n, b))}." if fmt(F(a * n, b)) != f"{a * n}/{b}" else "."),
               f"{w * n} + {fmt(F(a * n, b))} = {fmt(ans)}.")
        fam = f"FMW:mixed:{w} {a}/{b}x{n}"
    else:
        ans = F(a * n, b)
        if t:
            prompt = rng.choice((f"Each glass holds {a}/{b} of a litre of laban. How many litres do {n} glasses hold?",
                                 f"{nm} walks {a}/{b} of a kilometre to school each day. How far does {nm} walk in {n} days?"))
        else:
            prompt = f"{a}/{b} × {n} = ?" if form == "fw" else f"{n} × {a}/{b} = ?"
        mis = _mis(ans, (F(a, b), "FR_MUL_BOTH"), (F(a, b * n), "FR_MUL_DIVIDED"), (F(a + n, b), "MUL_ADDED"))
        hints = (f"{n} × {a}/{b} means {n} lots of {a}/{b}.", f"Multiply the top number by {n}. The size of the pieces (the bottom number) stays {b}.",
                 f"{a} × {n} = {a * n}, so the answer is {a * n}/{b}.")
        sol = (f"{n} lots of {a}/{b} = {a * n}/{b}.",) + (
            (f"{a * n}/{b} = {fmt(ans)}.",) if fmt(ans) != f"{a * n}/{b}" else ())
        fam = f"FMW:{a}/{b}x{n}"
    vis = {"type": "fraction_bars", "bars": [[a, b]] * min(n, 6)}
    return _d(fam, prompt, ans, hints, sol, mis, _vis(mode, vis))


# Grade 6: long division with remainders, as a whole number, fraction or decimal.
def _long_steps(n, d):
    steps, r = [], 0
    for ch in str(n):
        cur = r * 10 + int(ch)
        qd, r = divmod(cur, d)
        if qd or steps:
            steps.append(f"{cur} ÷ {d} = {qd} ({qd} × {d} = {qd * d}), remainder {r}.")
    return tuple(steps)


def _long_div_rem(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = (rng.choice(("buses", "trays", "share", "left")) if t
            else rng.choice(("rem", "quot", "mixed", "decimal")))
    if form in ("decimal", "share"):
        d = rng.choice((4, 5, 8, 16, 20, 25))
        q = rng.randint(12, 299)
    elif rng.random() < 0.6:
        d = rng.randint(11, 25)
        q = rng.randint(12, 99)
    else:
        d = rng.randint(3, 9)
        q = rng.randint(120, 1100)
    r = rng.randint(1, d - 1)
    n = q * d + r
    exact = F(n, d)
    as_dec = q + F(r, 10 ** len(str(r)))  # remainder written after a decimal point
    base = _long_steps(n, d) + (f"So {n} ÷ {d} = {q} remainder {r}.",)
    hints = (f"Estimate: how many {d}s are in {n}?", "Divide from the left, one digit at a time, bringing down the next digit.",
             f"{q} × {d} = {q * d}. What is left over?")
    display = None
    if form in ("rem", "left"):
        ans = r
        prompt = (f"{nm} packs {n} olives into jars of {d}. How many olives are left over?" if t
                  else f"{n} ÷ {d}: what is the remainder?")
        mis = _mis(ans, (q, "QUOTIENT_REMAINDER_MIX"), (r + d, "REMAINDER_TOO_BIG"))
        sol = base + (f"The remainder is {r}.",)
    elif form == "quot":
        ans = q
        prompt = f"{n} ÷ {d} = ? remainder {r}. What is the missing number?"
        mis = _mis(ans, (r, "QUOTIENT_REMAINDER_MIX"), (q - 1, "REMAINDER_TOO_BIG"), (q + 1, "DIV_ESTIMATE_SLIP"))
        sol = base
    elif form == "mixed":
        ans = exact
        prompt = f"Write {n} ÷ {d} as a mixed number."
        mis = _mis(ans, (as_dec, "REMAINDER_AS_DECIMAL"), (q, "REMAINDER_IGNORED"), (q + F(d, r) if r > 1 else None, "MIXED_REMAINDER_FLIPPED"))
        hints = hints[:2] + (f"The remainder becomes a fraction: remainder ÷ {d}.",)
        sol = base + (f"The remainder {r} out of {d} is {r}/{d}.", f"So {n} ÷ {d} = {q} {r}/{d}" +
                      (f" = {fmt(exact)}." if fmt(exact) != f"{q} {r}/{d}" else "."))
    elif form in ("decimal", "share"):
        ans = exact
        display = _dec(exact)
        prompt = (f"{nm}'s class raised {n} JD for a charity and shares it equally between {d} families. How many JD does each family get?" if t
                  else f"Work out {n} ÷ {d} as a decimal.")
        mis = _mis(ans, (as_dec, "REMAINDER_AS_DECIMAL"), (q, "REMAINDER_IGNORED"))
        hints = hints[:2] + (f"Don't stop at the remainder: write {n} as {n}.00 and keep dividing.",)
        sol = base + (f"The remainder {r} is {r}/{d} = {_dec(F(r, d))}.", f"So {n} ÷ {d} = {_dec(exact)}.")
    elif form == "buses":
        ans = q + 1
        prompt = f"{n} pupils are going to Jerash. Each minibus seats {d} pupils. How many minibuses are needed?"
        mis = _mis(ans, (q, "REMAINDER_IGNORED"), (r, "QUOTIENT_REMAINDER_MIX"))
        sol = base + (f"{q} minibuses are full and {r} pupil{'s' if r > 1 else ''} still need a seat, so {q + 1} are needed.",)
    else:
        ans = q
        prompt = f"A farm has {n} eggs. A tray holds {d} eggs. How many trays can be filled completely?"
        mis = _mis(ans, (q + 1, "ROUNDED_UP_WRONG"), (r, "QUOTIENT_REMAINDER_MIX"))
        sol = base + (f"Only {q} trays are full; the {r} egg{'s' if r > 1 else ''} left over do not fill a tray.",)
    return _d(f"LDR:{form}:{n}/{d}", prompt, ans, hints, sol, mis, display=display)


# Grade 6: dividing decimals (and whole numbers with decimal answers) by a one-digit number.
def _dec_div(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("dec", "whole", "jd"))
    if form == "dec":
        while True:
            m = rng.randint(2, 9)
            dp = rng.choice((1, 2))
            qi = rng.randint(2, 99) if dp == 1 else rng.randint(11, 999)
            if qi % 10 == 0:
                continue
            ans = F(qi, 10 ** dp)
            x = ans * m
            if x.denominator != 1:
                break
        prompt = (f"A plank {_dec(x)} m long is cut into {m} equal pieces. How long is each piece, in metres?" if t
                  else f"{_dec(x)} ÷ {m} = ?")
        mis = _mis(ans, (ans * 10, "DEC_DIV_POINT"), (ans / 10, "DEC_DIV_POINT"))
        k = _dp(ans)  # work in the smaller unit of the two numbers
        xi = int(x * 10 ** k)
        unit = {1: "tenths", 2: "hundredths", 3: "thousandths"}[k]
        hints = ("Divide as if there were no decimal point, then put the point back in line.",
                 f"{_dec(x)} is {xi} {unit}. Work out {xi} ÷ {m}.", f"Check: your answer × {m} should be {_dec(x)}.")
        sol = (f"{_dec(x)} = {xi} {unit}.", f"{xi} ÷ {m} = {xi // m}.", f"{xi // m} {unit} = {_dec(ans)}.",
               f"Check: {_dec(ans)} × {m} = {_dec(x)}.")
        fam = f"DDV:dec:{_dec(x)}/{m}"
        display = _dec(ans)
    elif form == "whole":
        m = rng.choice((2, 4, 5, 8))
        n = rng.randint(3, 99)
        while n % m == 0:
            n = rng.randint(3, 99)
        ans = F(n, m)
        q, r = divmod(n, m)
        prompt = (f"{n} litres of olive oil are poured equally into {m} tins. How many litres are in each tin?" if t
                  else f"{n} ÷ {m} = ?  (give your answer as a decimal)")
        mis = _mis(ans, (q + F(r, 10 ** len(str(r))), "REMAINDER_AS_DECIMAL"), (q, "REMAINDER_IGNORED"))
        hints = (f"{n} ÷ {m} = {q} remainder {r}.", f"Keep dividing: write {n} as {n}.00.",
                 f"The remainder {r} shared by {m} is {r}/{m}.")
        sol = (f"{n} ÷ {m} = {q} remainder {r}.", f"{r} ÷ {m} = {r}/{m} = {_dec(F(r, m))}.", f"So {n} ÷ {m} = {_dec(ans)}.")
        fam = f"DDV:whole:{n}/{m}"
        display = _dec(ans)
    else:
        m = rng.randint(2, 8)
        u = 25 * rng.randint(4, 300)  # fils per person
        total = F(m * u, 1000)
        while total.denominator == 1:
            u += 25
            total = F(m * u, 1000)
        ans = F(u, 1000)
        prompt = (f"{nm} and {'a friend' if m == 2 else f'{m - 1} friends'} share a restaurant bill of {_fixed(total, 3)} JD equally. "
                  f"How much does each person pay, in JD?" if t
                  else f"{_fixed(total, 3)} JD ÷ {m} = ? JD")
        mis = _mis(ans, (ans * 10, "DEC_DIV_POINT"), (ans / 10, "DEC_DIV_POINT"))
        hints = ("1 JD = 1000 fils. You can divide the fils instead.", f"{_fixed(total, 3)} JD = {m * u} fils.",
                 f"{m * u} ÷ {m} = ? fils, then change back to JD.")
        sol = (f"{_fixed(total, 3)} JD = {m * u} fils.", f"{m * u} ÷ {m} = {u} fils.", f"{u} fils = {_fixed(ans, 3)} JD.")
        fam = f"DDV:jd:{m * u}/{m}"
        display = _fixed(ans, 3)
    return _d(fam, prompt, ans, hints, sol, mis, display=display)


# Grade 6: writing and simplifying ratios; ratio and fractions of the whole.
_RATIO_PAIRS = (("girls", "boys", "a class"), ("red beads", "blue beads", "a necklace"), ("olive trees", "fig trees", "an orchard"),
                ("sheep", "goats", "a farm"), ("cars", "buses", "a car park"), ("apples", "oranges", "a fruit box"))


def _coprime_pair(rng):
    while True:
        p, q = rng.randint(1, 9), rng.randint(1, 9)
        if p != q and gcd(p, q) == 1:
            return p, q


def _ratio_simplify(item_id, mode, rng):
    t, nm = mode == "transfer", rng.choice(NAMES)
    form = rng.choice(("simplify", "context", "fraction", "total"))
    x_name, y_name, place = rng.choice(_RATIO_PAIRS)
    if form in ("simplify", "context"):
        p, q = _coprime_pair(rng)
        g = rng.randint(2, 12)
        a, b = p * g, q * g
        swap = form == "context" and rng.random() < 0.4
        first_name, second_name = (y_name, x_name) if swap else (x_name, y_name)
        r1, r2 = (b, a) if swap else (a, b)  # the ratio asked for, in order
        s1, s2 = (q, p) if swap else (p, q)
        which = rng.choice(("first", "second"))
        ans = s1 if which == "first" else s2
        h = next((k for k in range(2, g) if g % k == 0), None)  # a common factor that is not the highest
        part_unsimplified = r1 if which == "first" else r2
        part_partial = (r1 // h if which == "first" else r2 // h) if h else None
        mis = _mis(ans, (part_partial, "RATIO_NOT_SIMPLEST"), (part_unsimplified, "RATIO_NOT_SIMPLEST"),
                   ((s2 if which == "first" else s1), "RATIO_ORDER_SWAPPED"))
        if form == "simplify":
            prompt = (f"In {place} there are {a} {x_name} and {b} {y_name}. Write the ratio of {x_name} to {y_name} in its simplest "
                      f"form. What is the {which} number?" if t
                      else f"Write {a} : {b} in its simplest form. What is the {which} number?")
        else:
            prompt = (f"In {place} there are {a} {x_name} and {b} {y_name}. Write the ratio of {first_name} to {second_name} "
                      f"in its simplest form. What is the {which} number?")
        hints = (f"Write the numbers in the order asked: {first_name} first." if form == "context"
                 else "Divide both parts by the same number.",
                 f"Find the highest common factor of {r1} and {r2}.", f"The highest common factor is {g}.")
        sol = (f"The ratio is {r1} : {r2}.", f"Divide both parts by {g}: {r1} ÷ {g} = {s1}, {r2} ÷ {g} = {s2}.",
               f"Simplest form: {s1} : {s2}. The {which} number is {ans}.")
        fam = f"RSI:{form}:{r1}:{r2}:{which}"
    elif form == "fraction":
        p, q = _coprime_pair(rng)
        ans = F(p, p + q)
        prompt = (f"In {place} the ratio of {x_name} to {y_name} is {p} : {q}. What fraction of all of them are {x_name}?" if t
                  else f"Things are shared in the ratio {p} : {q}. What fraction of the whole is the first part?")
        mis = _mis(ans, (F(p, q), "RATIO_AS_FRACTION"), (F(q, p + q), "RATIO_OTHER_SHARE"))
        hints = ("A ratio compares parts with each other. A fraction compares a part with the whole.",
                 f"How many parts are there altogether? {p} + {q}.", f"The first part is {p} out of {p + q} parts.")
        sol = (f"Total parts: {p} + {q} = {p + q}.", f"The first part is {p}/{p + q} of the whole.")
        fam = f"RSI:frac:{p}:{q}"
    else:
        p, q = _coprime_pair(rng)
        k = rng.randint(2, 12)
        ans = (p + q) * k
        prompt = (f"In {place} the ratio of {x_name} to {y_name} is {p} : {q}. There are {p * k} {x_name}. "
                  f"How many {x_name} and {y_name} are there altogether?" if t
                  else f"Two amounts are in the ratio {p} : {q}. The first amount is {p * k}. What is the total of both amounts?")
        mis = _mis(ans, (q * k, "RATIO_OTHER_SHARE"), (p * k + q, "RATIO_PART_ADDED"))
        hints = (f"{p} parts are worth {p * k}. What is one part worth?", f"One part = {p * k} ÷ {p} = {k}.",
                 f"There are {p} + {q} = {p + q} parts altogether.")
        sol = (f"One part = {p * k} ÷ {p} = {k}.", f"Total parts: {p + q}.", f"Total = {p + q} × {k} = {ans}.")
        fam = f"RSI:total:{p}:{q}:{k}"
    return _d(fam, prompt, ans, hints, sol, mis)


# ----------------------------------------------------------- misconceptions
NUMBER_MISCONCEPTIONS = {
    "BEFORE_AFTER_SWAP": ("That number is on the other side. 'After' means one more; 'before' means one less.", "N_COUNT100"),
    "ONE_NOT_TEN": ("That answer changed by 1, not by 10. Ten more or ten less changes the tens digit.", "N_PV100"),
    "SKIP_BY_ONE": ("That answer goes up by one. Look at the jump between the numbers and keep the same jump.", "N_COUNT100"),
    "PV_ADDED_DIGITS": ("That answer adds the digits together. Tens are worth 10 each: 4 tens and 7 ones is 40 + 7.", "N_PV100"),
    "COMPARE_REVERSED": ("That's the other one. Re-read whether the question asks for the larger or the smaller, then compare again.", None),
    "COMPARED_ONES": ("That answer matches comparing the ones digits. Compare the tens digits first.", "N_PV100"),
    "DOUBLE_HALF_TWO": ("That answer adds or takes away 2. Doubling means adding a number to itself; halving means two equal parts.", "N_DOUBLES"),
    "HALF_DOUBLE_SWAP": ("Double and half are mixed up. Double makes the number twice as big; half makes it half as big.", "N_DOUBLES"),
    "NEAR_DOUBLE_SLIP": ("That is a double. These numbers are next-door neighbours: use the double, then add or take away 1.", "N_DOUBLES"),
    "TENS_AS_ONES": ("That answer changes the ones digit. Adding or taking away tens changes the tens digit.", "N_PV100"),
    "ONES_AS_TENS": ("That answer changes the tens digit. Adding or taking away ones changes the ones digit.", "N_PV100"),
    "TENS_DROPPED_ZERO": ("Count in tens: 3 tens and 4 tens make 7 tens, and 7 tens is 70.", "N_PV100"),
    "NO_CARRY": ("That answer has no carrying. When a column adds up to 10 or more, carry the ten to the next column.", "N_ADD2D"),
    "WROTE_BOTH_DIGITS": ("The whole ones total is written in the ones column. Write only its ones digit and carry the ten.", "N_ADD2D"),
    "SMALLER_FROM_LARGER": ("In one column the smaller digit was taken from the larger. When the top digit is smaller, exchange from the next column.", "N_SUB2D"),
    "BORROW_NOT_REDUCED": ("A ten was exchanged, but the digit it came from did not go down by one.", "N_SUB2D"),
    "UNIT_FRACTION_SUBTRACTED": ("That answer takes the bottom number away. A fraction of a set means sharing into equal groups.", "N_FR_PARTS"),
    "SHADED_OVER_UNSHADED": ("That compares shaded parts with unshaded parts. The bottom number is ALL the equal parts.", "N_FR_PARTS"),
    "COUNTED_UNSHADED": ("That counts the parts that are not shaded. Count the shaded (or eaten) parts for the top number.", "N_FR_PARTS"),
    "COINS_NOT_VALUED": ("That is the number of coins. Add up what each coin is worth.", "N_MONEY"),
    "MONEY_UNITS": ("1 dinar (JD) is 100 piastres. Multiply the dinars by 100.", "N_MONEY"),
    "MISSING_ZERO_PLACE": ("A place is missing its zero. Every empty place still needs a 0 to hold it.", "N_PV10K"),
    "WRONG_PLACE_CHANGED": ("A different place changed. Check which place the question is about.", "N_PV10K"),
    "ROUND_WRONG_WAY": ("That rounds the other way. Look at the next digit to the right: 5 or more rounds up, 4 or less rounds down.", "N_ROUND"),
    "ROUND_WRONG_PLACE": ("That is rounded to a different place. Check which place the question asks for.", "N_ROUND"),
    "COLUMN_MISALIGNED": ("The numbers look lined up from the left. Line up the ones under the ones, starting from the right.", "N_ADD_COL"),
    "MUL_FORGOT_CARRY": ("The carried tens were not added in. After multiplying a column, add the number you carried.", "N_MUL_2D1D"),
    "PARTIAL_PRODUCT_MISSING": ("Part of the multiplication is missing. Multiply every part of the number, then add the parts.", "N_MUL_2D1D"),
    "QUOTIENT_REMAINDER_MIX": ("That is the other part of the division. The quotient is how many groups; the remainder is what is left over.", "N_DIV_REM"),
    "REMAINDER_TOO_BIG": ("The remainder would be as big as the divisor. One more whole group fits.", "N_DIV_REM"),
    "REMAINDER_IGNORED": ("Some would be left out! The leftover ones need one more group.", "N_DIV_REM"),
    "ROUNDED_UP_WRONG": ("That counts a group that isn't complete. Only count whole groups here.", "N_DIV_REM"),
    "FORGOT_NUMERATOR": ("That is one part. Multiply by the top number to find that many parts.", "N_FR_OF_AMOUNT"),
    "FORGOT_DENOMINATOR": ("That multiplies by the top number but doesn't divide by the bottom number.", "N_FR_OF_AMOUNT"),
    "FRACTION_OTHER_PART": ("That is the part that is left. The question asks for the fraction named.", "N_FR_OF_AMOUNT"),
    "NEG_WRONG_DIRECTION": ("That moves the wrong way. A rise or + moves up (right); a fall or − moves down (left).", "N_NEG"),
    "NEG_IGNORED_SIGN": ("That answer treats the negative number as positive. Count through 0 on the number line.", "N_NEG"),
    "NEG_COMPARE": ("Below zero, the number further from 0 is smaller: −8 is colder than −3.", "N_NEG"),
    "FACTORS_MISSED_ENDS": ("1 and the number itself are factors too.", "N_FACT_MULT"),
    "FACTORS_HALF_PAIRS": ("That counts factor pairs. Each pair gives two factors.", "N_FACT_MULT"),
    "MULTIPLE_BELOW": ("That multiple is not bigger than the number. Go one more step.", "N_FACT_MULT"),
    "DIV_NO_CARRY": ("A remainder was not carried. When a digit doesn't divide exactly, carry the remainder to the next digit.", "N_SHORT_DIV"),
    "FRACTION_BIGGER_DENOM": ("A bigger bottom number means smaller pieces. With the same top number, the smaller bottom number gives the larger fraction.", "N_FR_COMPARE"),
    "FRACTION_PARTS_COMPARED": ("The pieces are different sizes, so comparing only tops or bottoms doesn't work. Rename to a common denominator.", "FR_EQ"),
    "WHOLE_FRACTION_SLIP": ("That shows the part taken away, not the part left. Write one whole as pieces first, then take away.", "N_FR_SUB"),
    "DECIMAL_PLACE_SHIFT": ("The digit is in the wrong place. Tenths are the first digit after the point; hundredths the second.", "N_DEC_PV"),
    "DECIMAL_LENGTH": ("More digits after the point doesn't mean bigger. Compare tenths first, then hundredths.", "N_DEC_COMPARE"),
    "SQUARE_DOUBLED": ("That is the number times 2. Squaring means multiplying a number by itself.", "N_PRIME_SQ"),
    "ROOT_HALVED": ("That is half the number. The square root is the number that times itself makes it.", "N_PRIME_SQ"),
    "ODD_NOT_PRIME": ("Not every odd number is prime. 21 = 3 × 7, so it has more than two factors.", "N_PRIME_SQ"),
    "HCF_NOT_HIGHEST": ("That is a common factor, but not the highest. Look for a bigger one.", "N_PRIME_SQ"),
    "HCF_LCM_SWAP": ("Factor and multiple are mixed up. A factor divides into the number; a multiple is in its times table.", "N_PRIME_SQ"),
    "LCM_PRODUCT": ("Multiplying gives a common multiple, but not always the lowest. List the multiples and find the first match.", "N_PRIME_SQ"),
    "CUBE_TRIPLED": ("A cube number is the number times itself three times: 4³ = 4 × 4 × 4.", "N_PRIME_SQ"),
    "PLACEHOLDER_ZERO": ("When you multiply by the tens digit you are multiplying by tens: put a 0 in the ones place first.", "N_MUL_LONG"),
    "DIV_ESTIMATE_SLIP": ("That's one group out. Check by multiplying your answer by the divisor.", "N_DIV_2D"),
    "MIXED_WRONG_MULTIPLY": ("Multiply the whole number by the BOTTOM number (pieces in each whole), then add the top.", "N_MIXED"),
    "MIXED_ADDED_PARTS": ("That adds the whole and the top. Each whole is made of many pieces.", "N_MIXED"),
    "MIXED_ONE_WHOLE": ("Only one whole was taken out. Take out as many wholes as fit.", "N_MIXED"),
    "SUB_ACROSS": ("Subtracting tops and bottoms gives a wrong-sized answer. Rename both fractions so the pieces are the same size.", "FR_EQ"),
    "PLACES_SHIFT_COUNT": ("The digits moved the wrong number of places. Count the zeros: × or ÷ 100 moves two places.", "N_DEC_X10"),
    "X10_WRONG_DIRECTION": ("The digits moved the wrong way. Multiplying by 10, 100 or 1000 makes a number bigger; dividing makes it smaller.", "N_DEC_X10"),
    "DEC_MUL_PLACES": ("The decimal point is in the wrong place. Count the decimal places in both numbers; the answer has that many.", "N_DEC_MUL"),
    "FR_DIV_MULTIPLIED": ("That multiplies instead. Dividing by a whole number shares the fraction, so it gets smaller.", "N_FR_DIV_WHOLE"),
    "FR_DIV_FLIPPED_WRONG": ("The fraction was flipped. To divide by a whole number n, multiply by 1/n.", "N_FR_DIV_WHOLE"),
    "FRACTION_DIGITS_AS_PERCENT": ("The digits of the fraction were joined together. Make the bottom 100: 3/4 = 75/100 = 75%.", "N_FDP"),
    "PERCENT_NO_MULTIPLY": ("To change to a percentage, multiply by 100.", "N_FDP"),
    "PCT_CHANGE_ONLY": ("That is just the change. Add it to or take it away from the original amount.", "N_PCT_CHANGE"),
    "PCT_WRONG_DIRECTION": ("A discount makes the price smaller; an increase makes it bigger.", "N_PCT_CHANGE"),
    "PCT_WRONG_BASE": ("Compare the change with the ORIGINAL amount, not the new one.", "N_PCT_CHANGE"),
    "PROPORTION_ADDITIVE": ("That adds the difference. In proportion problems, multiply: find the amount for one first.", "N_PROPORTION"),
    "UNIT_NOT_FOUND": ("That multiplies the whole total. First divide to find the amount for ONE.", "N_PROPORTION"),
    "COMPENSATE_WRONG_WAY": ("Good idea to use a round number, but the adjustment went the wrong way. If you used too much, take the extra back.", "N_MENTAL_ADDSUB"),
    "COMPENSATE_FORGOT": ("You used the round number but didn't adjust at the end. Add or take away the difference.", "N_MENTAL_ADDSUB"),
    "MISSING_WRONG_OPERATION": ("That uses the wrong operation. Use the fact family: if 30 + 12 = 42, then 42 − 12 = 30 and 42 − 30 = 12.", "N_MENTAL_ADDSUB"),
    "COMPARED_FIRST_DIGIT": ("That compares only the first digits. Count the digits first: a number with more digits is larger.", "N_COMPARE_LARGE"),
    "LEADING_ZERO": ("A number can't start with 0: 01 234 is really only 1 234. Put the smallest digit that isn't 0 first.", "N_COMPARE_LARGE"),
    "TWO_STEP_ALL_ADDED": ("That adds all the numbers. Read the story again: which amount is taken away?", "N_ADDSUB_LARGE"),
    "TWO_STEP_STOPPED": ("Good first step! There is a second step still to do.", "N_ADDSUB_LARGE"),
    "TWO_STEP_ALL_SUBTRACTED": ("That takes away both amounts. Read the story again: which amount is added?", "N_ADDSUB_LARGE"),
    "ESTIMATE_EXACT": ("That's the exact answer. To estimate, round each number first, then calculate.", "N_ROUND"),
    "FR_MUL_BOTH": ("Multiplying the top and the bottom by the same number gives an equal fraction, not a bigger amount. Multiply only the top.", "N_FR_MUL_WHOLE"),
    "FR_MUL_DIVIDED": ("That answer is smaller, which is what dividing does. Multiplying by a whole number gives more pieces of the same size.", "N_FR_MUL_WHOLE"),
    "MIXED_MUL_PART": ("Only part of the mixed number was multiplied. Multiply the whole number AND the fraction, then add.", "N_FR_MUL_WHOLE"),
    "REMAINDER_AS_DECIMAL": ("A remainder is not the digits after the point. A remainder of r when dividing by d is the fraction r/d.", "N_LONG_DIV_REM"),
    "MIXED_REMAINDER_FLIPPED": ("The fraction is upside down. The remainder goes on top and the number you divide by goes on the bottom.", "N_LONG_DIV_REM"),
    "DEC_DIV_POINT": ("The decimal point is in the wrong place. Keep the point in the answer in line with the point in the number you divide.", "N_DEC_DIV"),
    "RATIO_NOT_SIMPLEST": ("That ratio can still be simplified. Divide both parts by their highest common factor.", "N_RATIO_SIMPLIFY"),
    "RATIO_ORDER_SWAPPED": ("The order of a ratio matters. Write the parts in the order the question names them.", "N_RATIO_SIMPLIFY"),
    "RATIO_AS_FRACTION": ("A ratio compares part with part. For a fraction of the whole, divide by ALL the parts added together.", "N_RATIO_SIMPLIFY"),
    "RATIO_PART_ADDED": ("That adds a ratio number to an amount. Find what one part is worth, then multiply.", "RATIO"),
}


# ------------------------------------------------------------------- skills
NUMBER_SKILLS = (
    # Grade 1
    Skill("N_COUNT100", "Counting to 100", "early", ("M20-N1",), "Count on and back, in tens, twos and fives, to 100.",
          ("Numbers after 9 start a new ten: 39, 40, 41.", "Counting in 10s changes only the tens digit."), SRC, _wrap(_count100)),
    Skill("N_PV100", "Tens and ones", "early", ("N_COUNT100",), "Two-digit numbers are made of tens and ones.",
          ("47 is 4 tens and 7 ones.", "The 4 in 47 is worth 40."), SRC, _wrap(_pv100)),
    Skill("N_COMPARE100", "Comparing numbers to 100", "early", ("N_PV100",), "Find the larger or smaller number and put numbers in order.",
          ("Compare the tens first; if they match, compare the ones.", "52 > 47 because 5 tens is more than 4 tens."), SRC, _wrap(_compare100)),
    Skill("N_DOUBLES", "Doubles, halves and near doubles", "early", ("M20-N4A",), "Use doubles to add quickly.",
          ("Double 6 is 6 + 6 = 12; half of 12 is 6.", "6 + 7 is double 6 plus 1 = 13."), SRC, _wrap(_doubles)),
    Skill("N_ADD_SUB_TENS", "Adding and taking away tens and ones", "early", ("N_PV100", "M20-N4A", "M20-N4S"),
          "Add or take away tens or ones without exchanging.",
          ("34 + 20: add the tens, 3 + 2 = 5 tens, so 54.", "34 + 5: add the ones, 4 + 5 = 9, so 39."), SRC, _wrap(_add_sub_tens)),
    # Grade 2
    Skill("N_BRIDGE10", "Bridging through ten", "early", ("N_ADD_SUB_TENS", "NB10"), "Cross a ten by making the ten first.",
          ("38 + 5 = 38 + 2 + 3 = 43.", "42 − 7 = 42 − 2 − 5 = 35."), SRC, _wrap(_bridge10)),
    Skill("N_ADD2D", "Adding two-digit numbers", "early", ("N_BRIDGE10",), "Add tens and ones, carrying when the ones make ten or more.",
          ("Add the ones first; 10 ones make 1 ten.", "27 + 35: 7 + 5 = 12, carry 1; 2 + 3 + 1 = 6, so 62."), SRC, _wrap(_add2d)),
    Skill("N_SUB2D", "Subtracting two-digit numbers", "early", ("N_BRIDGE10",), "Subtract with exchanging a ten for ten ones.",
          ("52 − 27: you can't take 7 from 2, so exchange a ten: 12 − 7 = 5, 4 − 2 = 2, so 25.",), SRC, _wrap(_sub2d)),
    Skill("N_MUL_2510", "Equal groups: 2s, 5s and 10s", "early", ("N_COUNT100", "N_DOUBLES"), "Multiplication as equal groups; the 2, 5 and 10 times tables.",
          ("4 × 5 means 4 groups of 5: 5, 10, 15, 20.", "The 2 times table is doubling."), SRC, _wrap(_mul2510)),
    Skill("N_FR_PARTS", "Halves, quarters and thirds", "early", ("N_DOUBLES",), "Name parts of a whole and find a half, third or quarter of a set.",
          ("A fraction needs EQUAL parts.", "1/4 of 12 means share 12 into 4 equal groups: 3 each."), SRC, _wrap(_fr_parts)),
    Skill("N_MONEY", "Jordanian money: dinars and piastres", "early", ("N_ADD2D", "N_SUB2D"), "Count coins, find totals and change.",
          ("1 JD (dinar) = 100 piastres (qirsh).", "Change = money paid − price."), SRC, _wrap(_money)),
    # Grade 3
    Skill("N_PV10K", "Numbers to 10 000", "core", ("PV3",), "Thousands, hundreds, tens and ones; 10, 100 or 1000 more or less.",
          ("In 4 307 the 4 is worth 4000 and the 0 holds the tens place.",), SRC, _wrap(_pv10k)),
    Skill("N_ROUND", "Rounding to 10, 100 and 1000", "core", ("N_PV10K",), "Round whole numbers to the nearest 10, 100 or 1000.",
          ("Find the two multiples either side, then look at the next digit.", "5 or more rounds up."), SRC, _wrap(_round)),
    Skill("N_ADD_COL", "Column addition", "core", ("N_ADD2D", "PV3"), "Add 3- and 4-digit numbers in columns with carrying.",
          ("Line up ones under ones.", "Start from the ones; carry tens to the next column."), SRC, _wrap(_add_col)),
    Skill("N_SUB_COL", "Column subtraction", "core", ("N_SUB2D", "PV3"), "Subtract 3- and 4-digit numbers with exchanging, including across zeros.",
          ("If the top digit is smaller, exchange 1 from the next place.", "In 4003 − 1678 the zeros become 9s when you exchange."), SRC, _wrap(_sub_col)),
    Skill("N_MUL_2D1D", "Multiplying by a one-digit number", "core", ("MUL", "PV3"), "Multiply 2- and 3-digit numbers by a one-digit number.",
          ("47 × 6 = 40 × 6 + 7 × 6 = 240 + 42 = 282.",), SRC, _wrap(_mul_2d1d)),
    Skill("N_DIV_REM", "Division with remainders", "core", ("DIV",), "Divide when it doesn't share exactly; decide what to do with the remainder.",
          ("23 ÷ 4 = 5 remainder 3.", "In a story, sometimes you need one more group, sometimes you ignore the leftover."), SRC, _wrap(_div_rem)),
    Skill("N_FR_OF_AMOUNT", "Fractions of amounts", "core", ("N_FR_PARTS", "DIV"), "Find a fraction of a number.",
          ("3/4 of 20: 1/4 of 20 is 5, so 3/4 is 3 × 5 = 15.",), SRC, _wrap(_fr_of_amount)),
    # Grade 4
    Skill("N_NEG", "Negative numbers and temperature", "core", ("N_SUB_COL",), "Count through zero; compare and find differences with negative numbers.",
          ("Below 0 the numbers are negative: −1, −2, −3.", "−8 °C is colder than −3 °C."), SRC, _wrap(_neg_num)),
    Skill("N_FACT_MULT", "Factors and multiples", "core", ("MUL", "DIV"), "Find factor pairs, count factors and find multiples.",
          ("Factors of 12: 1, 2, 3, 4, 6, 12.", "Multiples of 4: 4, 8, 12, 16, ..."), SRC, _wrap(_fact_mult)),
    Skill("N_SHORT_DIV", "Short division", "core", ("N_DIV_REM", "N_MUL_2D1D"), "Divide 3- and 4-digit numbers by a one-digit number.",
          ("Divide one digit at a time from the left.", "Carry any remainder to the next digit."), SRC, _wrap(_short_div)),
    Skill("N_FR_COMPARE", "Comparing fractions", "core", ("FR_EQ",), "Decide which fraction is larger or smaller.",
          ("Same bottom: compare the tops.", "Same top: the smaller bottom is the larger fraction.",
           "Different: rename to a common denominator."), SRC, _wrap(_fr_compare)),
    Skill("N_FR_SUB", "Subtracting fractions", "core", ("FR_ADD_SAME",), "Subtract fractions with the same denominator and from wholes.",
          ("5/8 − 2/8 = 3/8.", "1 − 3/8 = 8/8 − 3/8 = 5/8."), SRC, _wrap(_fr_sub)),
    Skill("N_DEC_PV", "Tenths and hundredths", "core", ("PV3", "FR_EQ"), "Decimal place value to two places.",
          ("0.7 = 7/10; 0.07 = 7/100.", "In 3.46 the 4 is worth 4 tenths."), SRC, _wrap(_dec_pv)),
    Skill("N_DEC_COMPARE", "Comparing decimals", "core", ("N_DEC_PV",), "Order decimals with different numbers of places.",
          ("0.5 > 0.45 because 5 tenths > 4 tenths.", "Write 0.5 as 0.50 to compare."), SRC, _wrap(_dec_compare)),
    # Grade 5
    Skill("N_PV_MILLION", "Numbers to millions", "advanced", ("N_PV10K", "N_ROUND"), "Read, write, round and change numbers up to millions.",
          ("4,030,006: each group after the millions has three digits.", "Round using the digit to the right of the rounding place."),
          SRC, _wrap(_pv_million)),
    Skill("N_PRIME_SQ", "Primes, squares and common factors", "advanced", ("N_FACT_MULT",), "Primes, square and cube numbers, HCF and LCM.",
          ("A prime has exactly two factors.", "7² = 49; 3³ = 27.", "HCF divides both; LCM is in both times tables."), SRC, _wrap(_prime_sq)),
    Skill("N_MUL_LONG", "Long multiplication", "advanced", ("N_MUL_2D1D", "N_ADD_COL"), "Multiply 2- and 3-digit numbers by 2-digit numbers.",
          ("34 × 26 = 34 × 6 + 34 × 20 = 204 + 680 = 884.", "Multiplying by tens: put a 0 in the ones place first."), SRC, _wrap(_mul_long)),
    Skill("N_DIV_2D", "Dividing by two-digit numbers", "advanced", ("N_SHORT_DIV",), "Divide by a 2-digit number using estimation.",
          ("Estimate with a rounded divisor, then check by multiplying.",), SRC, _wrap(_div_2d)),
    Skill("N_MIXED", "Mixed numbers and improper fractions", "advanced", ("FR_SIMPLIFY", "N_DIV_REM"), "Convert between mixed numbers and improper fractions.",
          ("2 3/4 = 11/4 because 2 × 4 + 3 = 11.", "11/4: 11 ÷ 4 = 2 remainder 3, so 2 3/4."), SRC, _wrap(_mixed)),
    Skill("N_FR_SUB_UNLIKE", "Subtracting unlike fractions and mixed numbers", "advanced", ("FR_ADD_UNLIKE", "N_FR_SUB", "N_MIXED"),
          "Rename to a common denominator, exchanging a whole if needed.",
          ("3/4 − 1/3 = 9/12 − 4/12 = 5/12.", "2 1/5 − 3/5 = 1 6/5 − 3/5 = 1 3/5."), SRC, _wrap(_fr_sub_unlike)),
    Skill("N_DEC_X10", "Multiplying and dividing by 10, 100 and 1000", "advanced", ("N_DEC_PV",), "Move digits left or right by place.",
          ("3.45 × 100 = 345.", "27 ÷ 100 = 0.27.", "1 JD = 1000 fils."), SRC, _wrap(_dec_x10)),
    Skill("N_DEC_ROUND", "Rounding decimals", "advanced", ("N_DEC_COMPARE", "N_ROUND"), "Round to the nearest whole, tenth or hundredth.",
          ("12.47 to the nearest tenth: the hundredths digit is 7, so 12.5.",), SRC, _wrap(_dec_round)),
    Skill("N_DEC_SUB", "Subtracting decimals", "advanced", ("DEC_ADD", "N_SUB_COL"), "Subtract decimals with different numbers of places, including money.",
          ("Line up the points; write 5.2 as 5.20.", "5 JD − 3.750 JD = 1.250 JD."), SRC, _wrap(_dec_sub)),
    # Grade 6
    Skill("N_DEC_MUL", "Multiplying decimals", "advanced", ("N_DEC_X10", "N_MUL_2D1D"), "Multiply decimals by whole numbers and by decimals.",
          ("1.25 × 4 = 5.", "0.3 × 0.4 = 0.12: two decimal places in all."), SRC, _wrap(_dec_mul)),
    Skill("N_FR_DIV_WHOLE", "Dividing fractions by whole numbers", "advanced", ("FR_MUL",), "Share a fraction into equal parts.",
          ("3/4 ÷ 3 = 3/4 × 1/3 = 3/12 = 1/4.",), SRC, _wrap(_fr_div_whole)),
    Skill("N_FDP", "Fractions, decimals and percentages", "advanced", ("N_DEC_PV", "FR_SIMPLIFY"), "Convert between fractions, decimals and percentages.",
          ("3/4 = 75/100 = 0.75 = 75%.", "40% = 0.4 = 2/5."), SRC, _wrap(_fdp)),
    Skill("N_PCT_CHANGE", "Percentage increase and discount", "advanced", ("PCT", "N_DEC_SUB"), "Find new prices after a percentage change, in JD.",
          ("A 20% discount on 50 JD: 20% of 50 = 10, so 40 JD.", "Percentage change = change ÷ original × 100."), SRC, _wrap(_pct_change)),
    Skill("N_PROPORTION", "Proportion problems", "advanced", ("RATIO", "N_DEC_X10"), "Scale amounts using the unitary method and equal ratios.",
          ("Find the amount for one, then multiply.", "2 : 5 = 6 : 15 (both × 3)."), SRC, _wrap(_proportion)),
    # Gap-filling skills
    Skill("N_MENTAL_ADDSUB", "Mental addition and subtraction", "core", ("N_ADD2D", "N_SUB2D", "PV3"),
          "Add and subtract in your head using round numbers, counting on and fact families.",
          ("46 + 29 = 46 + 30 − 1 = 75.", "403 − 397: count on 3 to 400, then 3 more: 6.", "If 25 + ? = 60, then ? = 60 − 25."),
          SRC, _wrap(_mental)),
    Skill("N_COMPARE_LARGE", "Comparing and ordering large numbers", "core", ("N_PV10K", "N_COMPARE100"),
          "Compare and order numbers up to 999 999 and make the largest or smallest number from digits.",
          ("More digits means a larger number: 102 345 > 98 765.", "Same number of digits: compare from the left."),
          SRC, _wrap(_compare_large)),
    Skill("N_ADDSUB_LARGE", "Adding and subtracting large numbers", "advanced", ("N_ADD_COL", "N_SUB_COL", "N_PV_MILLION"),
          "Add and subtract numbers to a million, estimate answers and solve two-step problems.",
          ("Line up the ones; carry and exchange as with smaller numbers.", "Estimate first by rounding, then check your answer is close."),
          SRC, _wrap(_addsub_large)),
    Skill("N_FR_MUL_WHOLE", "Multiplying fractions by whole numbers", "advanced", ("N_FR_OF_AMOUNT", "N_MIXED"),
          "Multiply a fraction or mixed number by a whole number.",
          ("3/4 × 5 = 15/4 = 3 3/4: multiply the top, keep the bottom.", "2 1/3 × 4 = 8 + 4/3 = 9 1/3."),
          SRC, _wrap(_fr_mul_whole)),
    Skill("N_LONG_DIV_REM", "Long division with remainders", "advanced", ("N_DIV_2D", "N_MIXED"),
          "Divide by one- and two-digit numbers and write the remainder as a whole number, fraction or decimal.",
          ("437 ÷ 12 = 36 remainder 5 = 36 5/12.", "In a story, decide whether to round up, round down or share the remainder."),
          SRC, _wrap(_long_div_rem)),
    Skill("N_DEC_DIV", "Dividing decimals by whole numbers", "advanced", ("N_SHORT_DIV", "N_DEC_X10"),
          "Divide decimals by a one-digit number and share money in JD.",
          ("7.2 ÷ 3 = 2.4: keep the point in line.", "7 ÷ 4 = 1.75: write 7 as 7.00 and keep dividing."),
          SRC, _wrap(_dec_div)),
    Skill("N_RATIO_SIMPLIFY", "Writing and simplifying ratios", "advanced", ("FR_SIMPLIFY", "N_FACT_MULT"),
          "Write ratios in order, simplify them, and link ratios to fractions of the whole.",
          ("12 : 18 = 2 : 3 (divide both by 6).", "Ratio 2 : 3 means the first part is 2/5 of the whole."),
          SRC, _wrap(_ratio_simplify)),
)


# --------------------------------------------------------------- curriculum
def _u(grade, n, strand, title, summary, codes):
    return {"id": f"MA-G{grade}-N{n:02d}", "grade": grade, "strand": strand, "title": title, "summary": summary,
            "refs": [f"skill:{c}" for c in codes]}


NPV, AS, MD, FR, DP, RP = ("Number and place value", "Addition and subtraction", "Multiplication and division",
                           "Fractions", "Decimals and percentages", "Ratio and proportion")
NUMBER_STRANDS = (NPV, AS, MD, FR, DP, RP)
NUMBER_CURRICULUM = [
    # Grade 1 (early)
    _u(1, 1, NPV, "Numbers to 20", "Count objects and find numbers on a number line.", ["M20-N1"]),
    _u(1, 2, AS, "Adding and taking away", "See adding as joining and taking away as removing.", ["M20-N2", "M20-N3"]),
    _u(1, 3, AS, "Facts to 20", "Learn number bonds to 10 and add and subtract within 20.", ["NB10", "M20-N4A", "M20-N4S"]),
    _u(1, 4, NPV, "Counting to 100", "Count on and back to 100, and count in 2s, 5s and 10s.", ["N_COUNT100"]),
    _u(1, 5, NPV, "Tens and ones", "Build numbers from tens and ones and compare them.", ["N_PV100", "N_COMPARE100"]),
    # Grade 2 (early)
    _u(2, 1, AS, "Doubles and halves", "Use doubles and near doubles to add quickly.", ["N_DOUBLES"]),
    _u(2, 2, AS, "Adding and taking away tens", "Add and take away tens or ones from two-digit numbers.", ["N_ADD_SUB_TENS"]),
    _u(2, 3, AS, "Bridging through ten", "Cross a ten by making the ten first.", ["N_BRIDGE10"]),
    _u(2, 4, AS, "Two-digit adding and subtracting", "Add and subtract two-digit numbers, carrying and exchanging a ten.",
       ["N_ADD2D", "N_SUB2D"]),
    _u(2, 5, MD, "Equal groups", "Learn the 2, 5 and 10 times tables as equal groups.", ["N_MUL_2510"]),
    _u(2, 6, FR, "Halves, quarters and thirds", "Name equal parts and find a half, third or quarter of a set.", ["N_FR_PARTS"]),
    _u(2, 7, AS, "Dinars and piastres", "Count Jordanian coins, find totals and work out change.", ["N_MONEY"]),
    # Grade 3 (core)
    _u(3, 1, NPV, "Numbers to 10 000", "Read and build three- and four-digit numbers.", ["PV3", "N_PV10K"]),
    _u(3, 2, NPV, "Rounding", "Round numbers to the nearest 10, 100 or 1000.", ["N_ROUND"]),
    _u(3, 3, AS, "Mental strategies", "Add and subtract in your head with round numbers and fact families.", ["N_MENTAL_ADDSUB"]),
    _u(3, 4, AS, "Column addition and subtraction", "Add and subtract three- and four-digit numbers in columns.",
       ["N_ADD_COL", "N_SUB_COL"]),
    _u(3, 5, MD, "Times tables and division facts", "Know multiplication facts to 10 × 10 and the matching division facts.", ["MUL", "DIV"]),
    _u(3, 6, MD, "Multiplying and remainders", "Multiply by a one-digit number and divide with remainders.", ["N_MUL_2D1D", "N_DIV_REM"]),
    _u(3, 7, FR, "Fractions of amounts", "Find fractions of numbers and quantities.", ["N_FR_OF_AMOUNT"]),
    # Grade 4 (core)
    _u(4, 1, NPV, "Comparing large numbers", "Compare and order numbers up to 999 999.", ["N_COMPARE_LARGE"]),
    _u(4, 2, NPV, "Negative numbers", "Count through zero and work with temperatures below zero.", ["N_NEG"]),
    _u(4, 3, MD, "Factors and multiples", "Find factors, factor pairs and multiples.", ["N_FACT_MULT"]),
    _u(4, 4, MD, "Short division", "Divide three- and four-digit numbers by one digit.", ["N_SHORT_DIV"]),
    _u(4, 5, FR, "Equivalent and comparing fractions", "Find equal fractions and decide which fraction is bigger.", ["FR_EQ", "N_FR_COMPARE"]),
    _u(4, 6, FR, "Adding and subtracting fractions", "Add and subtract fractions with the same denominator.", ["FR_ADD_SAME", "N_FR_SUB"]),
    _u(4, 7, DP, "Tenths and hundredths", "Understand and compare decimals with one or two places.", ["N_DEC_PV", "N_DEC_COMPARE"]),
    _u(4, 8, DP, "Adding decimals", "Add decimals by lining up the decimal points.", ["DEC_ADD"]),
    # Grade 5 (advanced)
    _u(5, 1, NPV, "Numbers to millions", "Read, write and round numbers up to millions.", ["N_PV_MILLION"]),
    _u(5, 2, AS, "Large numbers and estimating", "Add and subtract large numbers, estimate, and solve two-step problems.", ["N_ADDSUB_LARGE"]),
    _u(5, 3, MD, "Primes, squares and common factors", "Find primes, square and cube numbers, HCF and LCM.", ["N_PRIME_SQ"]),
    _u(5, 4, MD, "Long multiplication and division", "Multiply and divide by two-digit numbers.", ["N_MUL_LONG", "N_DIV_2D"]),
    _u(5, 5, FR, "Simplifying and mixed numbers", "Simplify fractions and switch between mixed numbers and improper fractions.",
       ["FR_SIMPLIFY", "N_MIXED"]),
    _u(5, 6, FR, "Unlike fractions", "Add and subtract fractions with different denominators.", ["FR_ADD_UNLIKE", "N_FR_SUB_UNLIKE"]),
    _u(5, 7, FR, "Multiplying fractions by whole numbers", "Multiply fractions and mixed numbers by whole numbers.", ["N_FR_MUL_WHOLE"]),
    _u(5, 8, DP, "Decimals: × and ÷ by 10, 100, 1000 and rounding", "Move digits to multiply or divide, and round decimals.",
       ["N_DEC_X10", "N_DEC_ROUND"]),
    _u(5, 9, DP, "Subtracting decimals", "Subtract decimals, including money in JD and fils.", ["N_DEC_SUB"]),
    # Grade 6 (advanced)
    _u(6, 1, MD, "Order of operations", "Work out calculations in the right order.", ["ORD_OPS"]),
    _u(6, 2, MD, "Long division with remainders", "Write remainders as whole numbers, fractions or decimals.", ["N_LONG_DIV_REM"]),
    _u(6, 3, FR, "Multiplying and dividing fractions", "Multiply fractions and divide fractions by whole numbers.", ["FR_MUL", "N_FR_DIV_WHOLE"]),
    _u(6, 4, DP, "Multiplying and dividing decimals", "Multiply decimals, and divide decimals by whole numbers.", ["N_DEC_MUL", "N_DEC_DIV"]),
    _u(6, 5, DP, "Fractions, decimals and percentages", "Convert between forms and find percentages of amounts.", ["N_FDP", "PCT"]),
    _u(6, 6, DP, "Percentage change", "Work out discounts, increases and percentage change in JD.", ["N_PCT_CHANGE"]),
    _u(6, 7, RP, "Ratio", "Write and simplify ratios, and share amounts using bar models.", ["N_RATIO_SIMPLIFY", "RATIO"]),
    _u(6, 8, RP, "Proportion", "Solve problems by finding the amount for one, and with equal ratios.", ["N_PROPORTION"]),
]

__all__ = ["NUMBER_SKILLS", "NUMBER_MISCONCEPTIONS", "NUMBER_CURRICULUM", "NUMBER_STRANDS", "STATUS"]
