"""Mathematics skill graph, deterministic item generation and misconception catalogue.

Two layers:
* M20 early-number skills (counting, number line, addition/subtraction within 20)
  are built as ``ilp_core`` items, validated by the governed engine's own content
  checks and scored by its ``math_rules.score`` (including number-line path
  error detection). Source: D02 M20 micro-map; engine v0.1.3 (unchanged).
* Later skills (place value through two-step equations) are original items written
  for this demo. Status: UNREVIEWED original content, aligned in intent with the
  Singapore MOE primary syllabus strands named in the D02 report; no third-party
  questions are copied. Keys are computed, never typed by hand.

Item IDs are ``skill|mode|seed`` and regenerate deterministically, so the server
never needs to send an answer key to the browser.
"""
import random
from dataclasses import dataclass, field
from fractions import Fraction
from math import gcd
from types import MappingProxyType

from domain import ENGINE_DIR  # noqa: F401  (puts engine/ on sys.path)
from ilp_core import spec as ilp_spec
from ilp_core.math_rules import mathematical_key
from ilp_core.projection import stimulus as engine_stimulus

from .answers import fmt, fmt_decimal

CONTENT_STATUS = "unreviewed-original"
CONTENT_VERSION = "ILP-MATH-content-0.1"
MODES = ("lesson", "practice", "independent", "review", "delayed", "transfer", "placement")
NAMES = ("Maya", "Omar", "Lina", "Sami", "Noor", "Adam", "Huda", "Zaid", "Rana", "Karim")


@dataclass(frozen=True)
class MathItem:
    id: str
    skill: str
    mode: str
    family: str
    prompt: str
    kind: str  # number | numberline_path | numberline_tick | choice
    answer: object = None  # Fraction for number items
    choices: tuple = ()
    answer_choice: str | None = None
    allow_percent: bool = False
    require_simplest: bool = False
    visual: dict | None = None
    hints: tuple = ()
    solution: tuple = ()
    misconceptions: tuple = ()  # ((value: Fraction, code: str), ...)
    engine_item: object = None
    display: str | None = None  # preferred way to show the answer (e.g. decimals)
    content_status: str = CONTENT_STATUS


@dataclass(frozen=True)
class Skill:
    code: str
    title: str
    band: str  # early | core | advanced
    prereqs: tuple
    summary: str
    teach: tuple  # short teaching points shown before the worked example
    source: str
    generator: object = field(repr=False, default=None)


# --------------------------------------------------------------------------
# Misconception catalogue: code -> (child-facing explanation, remediation skill)
# Explanations describe the observed answer pattern; they never claim to know
# what the child was thinking.
MISCONCEPTIONS = {
    "START_MISMATCH": ("Your jumps didn't start on the first number. Put your finger on the starting number first.", "M20-N1"),
    "ADD_DIRECTION": ("When we add, we jump to the right, towards bigger numbers.", "M20-N2"),
    "SUB_DIRECTION": ("When we take away, we jump to the left, towards smaller numbers.", "M20-N3"),
    "STEP_SIZE": ("Each jump should be exactly one step. Try landing on every number.", "M20-N1"),
    "STEP_COUNT": ("Count your jumps carefully: the number of jumps should match the number you add or take away.", "M20-N1"),
    "END_MISMATCH": ("Your jumps landed on a different number from the answer you typed. Check where you finished.", None),
    "WRONG_OPERATION_CONTEXT": ("Think about the story: do the objects come together, or do some go away?", None),
    "OFF_BY_ONE_COUNT": ("Your answer is one away. Did you count the number you started on as a jump? Start counting with the first jump.", "M20-N1"),
    "ADDED_INSTEAD": ("It looks like you added. This question takes away.", "M20-N3"),
    "DIGIT_NOT_VALUE": ("You gave the digit. The question asks what the digit is worth in its place.", "PV3"),
    "PLACE_SWAP": ("Some digits are in the wrong places. Hundreds go first, then tens, then ones.", "PV3"),
    "MUL_ADDED": ("That's what you get by adding the two numbers. Multiplying means equal groups.", "MUL"),
    "MUL_GROUP_SLIP": ("You're one group away. Count the groups again.", "MUL"),
    "DIV_SUBTRACTED": ("That answer comes from subtracting. Division asks how many in each equal group.", "DIV"),
    "DIV_MULTIPLIED": ("That answer comes from multiplying. Division undoes multiplication.", "DIV"),
    "EQUIV_ADDED": ("To make an equivalent fraction, multiply top and bottom by the same number. Adding changes the size.", "FR_EQ"),
    "ADD_DENOMINATORS": ("The bottom number tells the size of the pieces. When the pieces are the same size, keep it and add only the tops.", "FR_ADD_SAME"),
    "ADD_ACROSS": ("Adding tops and bottoms gives a wrong-sized answer. First rename both fractions so the pieces are the same size.", "FR_EQ"),
    "NOT_SIMPLEST": ("That's equal to the answer, but it can be simplified further. Divide top and bottom by a common factor.", None),
    "DECIMAL_ALIGNMENT": ("Line up the decimal points so tenths add to tenths and hundredths to hundredths.", "PV3"),
    "PERCENT_AS_NUMBER": ("A percent is 'out of 100', not the answer itself. Find that many hundredths of the amount.", "PCT"),
    "PERCENT_NO_DIVIDE": ("Remember to divide by 100. Percent means 'per hundred'.", "PCT"),
    "RATIO_DIVIDED_BY_PART": ("Count all the parts first. Divide the total by the total number of parts.", "RATIO"),
    "RATIO_OTHER_SHARE": ("You found the other person's share. Read which share the question asks for.", "RATIO"),
    "WRONG_INVERSE": ("To get x on its own, do the opposite operation to both sides.", "ALG1"),
    "INVERSE_SIGN": ("Undo the number added or subtracted first, using the opposite operation.", "ALG1"),
    "STOPPED_EARLY": ("Good first step! You still need to undo the multiplication by dividing.", "ALG2"),
    "PERIMETER_NOT_AREA": ("That's the distance around (perimeter). Area counts the squares inside: length × width.", "AREA"),
    "AREA_NOT_PERIMETER": ("That's the area. Perimeter is the distance all the way around: add all four sides.", "AREA"),
    "BOND_ADDED": ("You added the two numbers. The question asks how many MORE are needed to make 10.", "NB10"),
    "KEPT_DENOMINATOR": ("When multiplying fractions, multiply the bottoms too, not just the tops.", "FR_MUL"),
    "ADDED_FRACTIONS": ("That's the answer for adding. 'Of' and '×' mean multiply: tops times tops, bottoms times bottoms.", "FR_MUL"),
    "LEFT_TO_RIGHT": ("You worked from left to right. Multiplication and division come before addition and subtraction.", "ORD_OPS"),
    "IGNORED_BRACKETS": ("Brackets come first: work out what's inside them before anything else.", "ORD_OPS"),
    "UNKNOWN_ERROR": ("Not quite. Have another look, or use a hint.", None),
}


def _rng(item_id):
    return random.Random(item_id)


# ---------------------------------------------------------------- M20 layer
M20 = ilp_spec.NODES  # ("M20-N1","M20-N2","M20-N3","M20-N4A","M20-N4S")
ROLE = {"lesson": "L", "practice": "L", "placement": "K", "independent": "K", "review": "R",
        "delayed": "C7", "transfer": "X0"}


def _engine_item(item_id, node, mode, op, args, components, access):
    role = ROLE[mode]
    key = {}
    answer = mathematical_key(op, args)
    if "scalar" in components:
        key["scalar"] = answer
    if "path" in components:
        a, b = args
        key["path"] = tuple(range(a, a + b + 1)) if op == "add" else tuple(range(a, a - b - 1, -1))
    if "relation" in components:
        key["relation"] = "join" if op == "add" else "remove"
    if node == M20[0]:
        tags = ({"loc": "LOC", "count": "COUNT", "mid": "ORDER", "next": "ORDER"}[op],)
    else:
        prefix = "ADD" if op == "add" else "SUB"
        tags = tuple(sorted(prefix + {"scalar": "_RESULT", "path": "_LINE", "relation": "_CONCEPT"}[c] for c in components))
    if role in ("K", "C7", "X0"):
        assets = ("NEUTRAL",)
    elif role == "R":
        assets = ("NEUTRAL", "SOLUTION")
    else:
        assets = ("NEUTRAL", "GENERIC", "STEP", "SOLUTION") + (("DIRECTION",) if "path" in components else ())
    item = ilp_spec.Item(item_id, node, tags, role, op, tuple(args), MappingProxyType(key), tuple(components),
                         ilp_spec.family_for(op, tuple(args)), assets, access, "1.0", "1.0", namespace="ILP_DEMO")
    # Governed content checks (domain, keys, tags, family, assets) from ilp_core.
    ilp_spec._validate_item_content(item)
    return item


def _m20(item_id, node, mode, rng):
    if node == M20[0]:
        op = rng.choice(("count", "loc", "next", "mid"))
        if op == "count":
            args, access = (rng.randint(3, 15),), "count"
        elif op == "loc":
            args, access = (rng.randint(1, 20),), "tick"
        elif op == "next":
            args, access = (rng.randint(0, 19),), "order"
        else:
            lo = rng.randint(0, 18)
            args, access = (lo, lo + 2), "order"
        components = ("scalar",)
    else:
        add = node in (M20[1], M20[3])
        op = "add" if add else "sub"
        if add:
            a = rng.randint(2, 15)
            b = rng.randint(1, min(9, 20 - a))
        else:
            a = rng.randint(6, 20)
            b = rng.randint(1, min(9, a))
        args = (a, b)
        if node in (M20[1], M20[2]):
            if mode == "transfer":
                components, access = ("scalar",), "scalar"
            elif mode in ("independent", "placement", "delayed") or rng.random() < 0.6:
                components, access = ("path", "scalar"), "combined"
            else:
                components, access = ("relation",), "concept"
        else:
            components, access = ("scalar",), "scalar"
    eitem = _engine_item(item_id, node, mode, op, args, components, access)
    stim = engine_stimulus(eitem)
    answer = mathematical_key(op, args)
    hints, solution, mis, visual = (), (), (), None
    choices, answer_choice = (), None
    if stim["kind"] == "count_objects":
        prompt, kind = "How many stars are there?", "number"
        visual = {"type": "dots", "count": args[0]}
        hints = ("Touch each star once as you count.", "Count in a line from left to right, row by row.",
                 "Say the numbers aloud: 1, 2, 3... The last number you say is how many.")
        solution = (f"Counting each star once gives {answer}.",)
    elif stim["kind"] == "locate":
        prompt, kind = f"Tap {args[0]} on the number line.", "numberline_tick"
        visual = {"type": "numberline", "min": 0, "max": 20}
        hints = ("0 is at the far left. Numbers get bigger as you move right.", "10 is in the middle of 0 and 20.",
                 f"Find 10, then count on or back to {args[0]}.")
        solution = (f"{args[0]} is {args[0]} steps to the right of 0.",)
    elif stim["kind"] == "next":
        prompt, kind = f"What number comes just after {args[0]}?", "number"
        visual = {"type": "numberline", "min": 0, "max": 20, "mark": [args[0]]}
        hints = ("'Just after' means one more.", f"Start at {args[0]} and jump one step to the right.",
                 f"{args[0]} and one more is...")
        solution = (f"One more than {args[0]} is {answer}.",)
    elif stim["kind"] == "between":
        prompt, kind = f"Which number is exactly between {args[0]} and {args[1]}?", "number"
        visual = {"type": "numberline", "min": 0, "max": 20, "mark": list(args)}
        hints = ("Look at the number line between the two marked numbers.", "There is only one number in the gap.",
                 f"It is one more than {args[0]}.")
        solution = (f"{answer} is one more than {args[0]} and one less than {args[1]}.",)
    elif stim["kind"] == "context" and "relation" in components:
        verb = "arrive" if op == "add" else "leave"
        prompt = f"A garden has {args[0]} birds. Then {args[1]} birds {verb}. Will there be more birds or fewer?"
        kind = "choice"
        choices = (("join", "More: the groups join"), ("remove", "Fewer: some go away"))
        answer_choice = eitem.key["relation"]
        hints = ("Picture the birds in the story.", "Are birds coming or going?", f"The birds {verb}.")
        solution = (("When more arrive, the groups join, so there are more." if op == "add"
                     else "When some leave, they are removed, so there are fewer."),)
    else:
        sym = "+" if op == "add" else "−"
        if mode == "transfer":
            name = rng.choice(NAMES)
            prompt = (f"{name} has {args[0]} shells and finds {args[1]} more. How many shells now?" if op == "add"
                      else f"{name} has {args[0]} shells and gives away {args[1]}. How many are left?")
        else:
            prompt = f"{args[0]} {sym} {args[1]} = ?"
        kind = "numberline_path" if "path" in components else "number"
        visual = {"type": "numberline", "min": 0, "max": 20, "mark": [args[0]]}
        direction = "right" if op == "add" else "left"
        step = 1 if op == "add" else -1
        jumps = list(range(args[0] + step, answer + step, step))
        hints = (f"Start at {args[0]} on the number line.",
                 f"Make {args[1]} jumps to the {direction}, one number at a time.",
                 f"Count the jumps: {', '.join(str(x) for x in jumps)}.")
        solution = (f"Start at {args[0]}.", f"Jump {args[1]} to the {direction}.", f"You land on {answer}, so {args[0]} {sym} {args[1]} = {answer}.")
        if kind == "numberline_path":
            prompt = prompt + " Show your jumps on the number line, then type the answer."
        off = {answer - 1, answer + 1} - {answer}
        mis = tuple((Fraction(v), "OFF_BY_ONE_COUNT") for v in sorted(off) if 0 <= v <= 20)
        if op == "sub":
            mis = ((Fraction(args[0] + args[1]), "ADDED_INSTEAD"),) + mis
    return MathItem(item_id, node, mode, eitem.family, prompt, kind, Fraction(answer), choices, answer_choice,
                    visual=visual, hints=hints, solution=solution, misconceptions=mis, engine_item=eitem)


# ---------------------------------------------------------- later skills
def _pv3(item_id, mode, rng):
    n = rng.randint(102, 987)
    digits = [int(d) for d in str(n)]
    if rng.random() < 0.5 or mode == "transfer":
        pos = rng.choice([i for i in range(3) if digits[i] != 0])
        d = digits[pos]
        value = d * 10 ** (2 - pos)
        place = ("hundreds", "tens", "ones")[pos]
        prompt = (f"A ticket number is {n}. What is the digit {d} worth?" if mode == "transfer"
                  else f"What is the value of the digit {d} in {n}?")
        mis = ((Fraction(d), "DIGIT_NOT_VALUE"),) if value != d else ()
        return dict(family=f"PV:{n}:{pos}", prompt=prompt, answer=Fraction(value), misconceptions=mis,
                    visual={"type": "place_value", "number": n, "highlight": pos},
                    hints=("Each place is worth ten times the place to its right.",
                           f"Find which place the {d} is in: hundreds, tens or ones.",
                           f"The {d} is in the {place} place."),
                    solution=(f"In {n}, the {d} is in the {place} place.", f"So it is worth {d} × {10 ** (2 - pos)} = {value}."))
    h, t, o = digits
    swapped = int(f"{o}{t}{h}")
    mis = ((Fraction(swapped), "PLACE_SWAP"),) if swapped != n else ()
    return dict(family=f"PVW:{n}", prompt=f"Write the number: {h} hundreds, {t} tens and {o} ones.",
                answer=Fraction(n), misconceptions=mis,
                hints=("Hundreds come first, then tens, then ones.", "Write one digit for each place.",
                       f"The hundreds digit is {h}."),
                solution=(f"{h} hundreds = {h * 100}, {t} tens = {t * 10}, {o} ones = {o}.", f"{h * 100} + {t * 10} + {o} = {n}."))


def _mul(item_id, mode, rng):
    a, b = rng.randint(2, 10), rng.randint(2, 10)
    lo, hi = sorted((a, b))
    prompt = (f"There are {a} boxes with {b} pencils in each box. How many pencils altogether?" if mode == "transfer"
              else f"{a} × {b} = ?")
    mis = [(Fraction(a + b), "MUL_ADDED")]
    for slip in (a * (b - 1), a * (b + 1), (a - 1) * b, (a + 1) * b):
        if slip != a * b:
            mis.append((Fraction(slip), "MUL_GROUP_SLIP"))
    return dict(family=f"MUL:{lo}x{hi}", prompt=prompt, answer=Fraction(a * b), misconceptions=tuple(dict(mis).items()),
                visual={"type": "array", "rows": a, "cols": b} if a * b <= 60 else None,
                hints=(f"{a} × {b} means {a} groups of {b}.", f"Skip-count by {b}, {a} times.",
                       f"{a} × {b} is the same as {b} × {a}. Use the fact you know best."),
                solution=(f"{a} groups of {b}:", " + ".join([str(b)] * a) + f" = {a * b}."))


def _div(item_id, mode, rng):
    a, b = rng.randint(2, 10), rng.randint(2, 10)
    total = a * b
    prompt = (f"{total} stickers are shared equally among {a} friends. How many does each friend get?" if mode == "transfer"
              else f"{total} ÷ {a} = ?")
    mis = {Fraction(total - a): "DIV_SUBTRACTED", Fraction(total * a): "DIV_MULTIPLIED"}
    mis.pop(Fraction(b), None)
    return dict(family=f"DIV:{total}/{a}", prompt=prompt, answer=Fraction(b), misconceptions=tuple(mis.items()),
                visual={"type": "array", "rows": a, "cols": b} if total <= 60 else None,
                hints=(f"Division asks: {a} equal groups. How many in each?", f"Think: {a} × ? = {total}.",
                       f"Count up in {a}s until you reach {total}."),
                solution=(f"{a} × {b} = {total}.", f"So {total} ÷ {a} = {b}."))


def _fr_eq(item_id, mode, rng):
    den = rng.choice((2, 3, 4, 5, 6))
    num = rng.randint(1, den - 1)
    k = rng.randint(2, 5)
    target = den * k
    prompt = (f"A cake is cut into {den} equal parts and {num} are eaten. The same cake cut into {target} equal parts: "
              f"how many of those parts would be eaten?" if mode == "transfer"
              else f"{num}/{den} = ?/{target}")
    added = num + (target - den)
    mis = ((Fraction(added), "EQUIV_ADDED"),) if added != num * k else ()
    return dict(family=f"EQ:{num}/{den}:{target}", prompt=prompt, answer=Fraction(num * k), misconceptions=mis,
                visual={"type": "fraction_bars", "bars": [[num, den], [num * k, target]]},
                hints=("Equivalent fractions show the same amount with different-sized pieces.",
                       f"What do you multiply {den} by to get {target}?",
                       f"{den} × {k} = {target}. Do the same to the top number."),
                solution=(f"{den} × {k} = {target}.", f"Multiply the top by {k} as well: {num} × {k} = {num * k}.",
                          f"So {num}/{den} = {num * k}/{target}."))


def _fr_add_same(item_id, mode, rng):
    den = rng.choice((3, 4, 5, 6, 8, 10))
    a = rng.randint(1, den - 1)
    b = rng.randint(1, den - 1)
    ans = Fraction(a + b, den)
    prompt = (f"Sara ate {a}/{den} of a pizza and Ali ate {b}/{den} of the same pizza. How much did they eat together?"
              if mode == "transfer" else f"{a}/{den} + {b}/{den} = ?")
    wrong = Fraction(a + b, 2 * den)
    mis = ((wrong, "ADD_DENOMINATORS"),) if wrong != ans else ()
    return dict(family=f"FAS:{min(a,b)}+{max(a,b)}/{den}", prompt=prompt, answer=ans, misconceptions=mis,
                visual={"type": "fraction_bars", "bars": [[a, den], [b, den]]},
                hints=("The pieces are the same size, so the bottom number stays the same.",
                       "Add the top numbers to count how many pieces altogether.",
                       f"{a} + {b} = {a + b} pieces of size 1/{den}."),
                solution=(f"Both fractions are in {den}ths.", f"{a} + {b} = {a + b}, so the answer is {a + b}/{den}" +
                          (f", which equals {fmt(ans)}." if fmt(ans) != f"{a + b}/{den}" else ".")),
                note="Any equivalent form is accepted.")


def _fr_add_unlike(item_id, mode, rng):
    pairs = ((2, 3), (2, 4), (3, 4), (2, 5), (3, 6), (4, 8), (2, 6), (4, 6), (3, 5), (5, 10))
    b, d = rng.choice(pairs)
    a = rng.randint(1, b - 1)
    c = rng.randint(1, d - 1)
    ans = Fraction(a, b) + Fraction(c, d)
    lcm = b * d // gcd(b, d)
    prompt = (f"A jug has {a}/{b} litre of juice. You pour in {c}/{d} litre more. How much juice is in the jug?"
              if mode == "transfer" else f"{a}/{b} + {c}/{d} = ?")
    wrong = Fraction(a + c, b + d)
    mis = ((wrong, "ADD_ACROSS"),) if wrong != ans else ()
    return dict(family=f"FAU:{a}/{b}+{c}/{d}", prompt=prompt, answer=ans, misconceptions=mis,
                visual={"type": "fraction_bars", "bars": [[a, b], [c, d]]},
                hints=("You can only add pieces of the same size.",
                       f"Find a number that both {b} and {d} go into. {lcm} works.",
                       f"{a}/{b} = {a * lcm // b}/{lcm} and {c}/{d} = {c * lcm // d}/{lcm}."),
                solution=(f"Rename both fractions in {lcm}ths: {a * lcm // b}/{lcm} + {c * lcm // d}/{lcm}.",
                          f"Add the tops: {a * lcm // b + c * lcm // d}/{lcm}.")
                + ((f"Simplify: that equals {fmt(ans)}.",) if fmt(ans) != f"{a * lcm // b + c * lcm // d}/{lcm}" else ()),
                note="Any equivalent form is accepted.")


def _fr_simplify(item_id, mode, rng):
    while True:
        den = rng.choice((3, 4, 5, 7, 8, 9))
        num = rng.randint(1, den - 1)
        if gcd(num, den) == 1:
            break
    k = rng.randint(2, 6)
    ans = Fraction(num, den)
    prompt = (f"{num * k} out of {den * k} children in a club play football. Write this as a fraction in its simplest form."
              if mode == "transfer" else f"Simplify {num * k}/{den * k} as far as possible.")
    return dict(family=f"SIM:{num}/{den}x{k}", prompt=prompt, answer=ans, require_simplest=True,
                hints=("Find a number that divides both the top and the bottom.",
                       f"Try dividing both by {k}.", "Keep dividing until no common factor bigger than 1 is left."),
                solution=(f"{num * k} and {den * k} are both divisible by {k}.",
                          f"{num * k} ÷ {k} = {num}, {den * k} ÷ {k} = {den}.", f"{num}/{den} cannot be simplified further."))


def _dec_add(item_id, mode, rng):
    x_t = rng.randint(1, 9)  # tenths, one decimal place
    y_h = rng.randint(11, 99)  # hundredths, two places
    if y_h % 10 == 0:
        y_h += 1
    x = Fraction(x_t, 10)
    y = Fraction(y_h, 100)
    ans = x + y
    misaligned = Fraction(x_t + y_h, 100)
    xs, ys = fmt_decimal(x, 1), fmt_decimal(y, 2)
    prompt = (f"A ribbon is {xs} m long. Another is {ys} m long. What is their total length in metres?"
              if mode == "transfer" else f"{xs} + {ys} = ?")
    mis = ((misaligned, "DECIMAL_ALIGNMENT"),) if misaligned != ans else ()
    return dict(family=f"DEC:{x_t}+{y_h}", prompt=prompt, answer=ans, misconceptions=mis, display=fmt_decimal(ans, 2),
                hints=("Line up the decimal points.", f"Write {xs} as {x_t / 10:.2f} so both have two decimal places.",
                       "Add hundredths, then tenths, then ones."),
                solution=(f"{x_t / 10:.2f}", f"+ {ys}", f"= {fmt_decimal(ans, 2)}"))


def _pct(item_id, mode, rng):
    p = rng.choice((10, 20, 25, 50, 75, 5, 30, 40))
    base = {5: 20, 25: 4, 75: 4}.get(p, 10)
    n = base * rng.randint(2, 20)
    ans = Fraction(p * n, 100)
    if ans.denominator != 1:
        n = 100 * rng.randint(1, 4)
        ans = Fraction(p * n, 100)
    prompt = (f"A game costs {n} dinars. There is {p}% off. How many dinars is the discount?" if mode == "transfer"
              else f"What is {p}% of {n}?")
    mis = {Fraction(p): "PERCENT_AS_NUMBER", Fraction(p * n): "PERCENT_NO_DIVIDE"}
    mis.pop(ans, None)
    return dict(family=f"PCT:{p}of{n}", prompt=prompt, answer=ans, misconceptions=tuple(mis.items()),
                hints=("Percent means 'out of 100'.", f"Find 1% of {n} by dividing by 100, or find 10% first.",
                       f"{p}% of {n} = {p}/100 × {n}."),
                solution=(f"{p}% = {p}/100.", f"{p}/100 × {n} = {p * n}/100 = {fmt(ans)}."))


def _ratio(item_id, mode, rng):
    a, b = rng.choice(((1, 2), (2, 3), (1, 3), (3, 4), (2, 5), (3, 5), (1, 4)))
    k = rng.randint(2, 9)
    total = (a + b) * k
    first, second = rng.choice((("Lina", "Omar"), ("Sami", "Noor"), ("Huda", "Zaid")))
    prompt = (f"{first} and {second} share {total} marbles in the ratio {a}:{b}. How many marbles does {first} get?")
    mis = {}
    if total % a == 0 and total // a != a * k:
        mis[Fraction(total // a)] = "RATIO_DIVIDED_BY_PART"
    if b * k != a * k:
        mis[Fraction(b * k)] = "RATIO_OTHER_SHARE"
    return dict(family=f"RAT:{a}:{b}:{total}", prompt=prompt, answer=Fraction(a * k), misconceptions=tuple(mis.items()),
                visual={"type": "bar_model", "parts": [a, b], "labels": [first, second], "total": total},
                hints=(f"Draw {a} boxes for {first} and {b} boxes for {second}. All boxes are equal.",
                       f"There are {a + b} boxes altogether. What is one box worth?",
                       f"One box = {total} ÷ {a + b} = {k}."),
                solution=(f"Total parts: {a} + {b} = {a + b}.", f"One part = {total} ÷ {a + b} = {k}.",
                          f"{first} has {a} parts: {a} × {k} = {a * k}."))


def _alg1(item_id, mode, rng):
    x = rng.randint(2, 15)
    form = rng.choice(("add", "sub", "mul"))
    if form == "add":
        a = rng.randint(2, 20)
        prompt, wrong, mis_code = f"x + {a} = {x + a}. What is x?", x + 2 * a, "WRONG_INVERSE"
        steps = (f"Subtract {a} from both sides.", f"x = {x + a} − {a} = {x}.")
    elif form == "sub":
        a = rng.randint(2, 20)
        prompt, wrong, mis_code = f"x − {a} = {x - a}. What is x?", x - 2 * a, "WRONG_INVERSE"
        steps = (f"Add {a} to both sides.", f"x = {x - a} + {a} = {x}.")
    else:
        a = rng.randint(2, 9)
        prompt, wrong, mis_code = f"{a}x = {a * x}. What is x?", a * x * a, "WRONG_INVERSE"
        steps = (f"Divide both sides by {a}.", f"x = {a * x} ÷ {a} = {x}.")
    if mode == "transfer":
        prompt = "Think of a number. " + prompt.replace("What is x?", "What was the number (x)?")
    return dict(family=f"ALG1:{prompt}", prompt=prompt, answer=Fraction(x),
                misconceptions=((Fraction(wrong), mis_code),) if wrong != x else (),
                hints=("An equation is like a balance: do the same thing to both sides.",
                       "Which operation is being done to x? Use the opposite one.", steps[0]),
                solution=steps)


def _alg2(item_id, mode, rng):
    x = rng.randint(1, 12)
    a = rng.randint(2, 9)
    b = rng.randint(1, 20)
    c = a * x + b
    prompt = (f"A taxi charges {b} dinars plus {a} dinars per kilometre. A ride cost {c} dinars. How many kilometres?"
              if mode == "transfer" else f"{a}x + {b} = {c}. What is x?")
    mis = {}
    if (c + b) % a == 0:
        mis[Fraction((c + b) // a)] = "INVERSE_SIGN"
    mis[Fraction(c - b)] = "STOPPED_EARLY"
    mis.pop(Fraction(x), None)
    return dict(family=f"ALG2:{a}x+{b}={c}", prompt=prompt, answer=Fraction(x), misconceptions=tuple(mis.items()),
                hints=("Undo the steps in reverse order.", f"First subtract {b} from both sides.",
                       f"{a}x = {c - b}. Now divide by {a}."),
                solution=(f"{a}x + {b} = {c}", f"{a}x = {c} − {b} = {c - b}", f"x = {c - b} ÷ {a} = {x}"))


def _area(item_id, mode, rng):
    l, w = rng.randint(2, 12), rng.randint(2, 9)
    area_q = rng.random() < 0.6
    if area_q:
        ans, wrong, code = l * w, 2 * (l + w), "PERIMETER_NOT_AREA"
        prompt = (f"A rug is {l} m long and {w} m wide. How many square metres of floor does it cover?" if mode == "transfer"
                  else f"A rectangle is {l} cm long and {w} cm wide. What is its area in cm²?")
        hints = ("Area counts the unit squares inside.", f"There are {w} rows of {l} squares.", f"Multiply {l} × {w}.")
        sol = (f"Area = length × width = {l} × {w} = {ans}.",)
    else:
        ans, wrong, code = 2 * (l + w), l * w, "AREA_NOT_PERIMETER"
        prompt = (f"A garden is {l} m long and {w} m wide. How many metres of fence go all the way around?" if mode == "transfer"
                  else f"A rectangle is {l} cm long and {w} cm wide. What is its perimeter in cm?")
        hints = ("Perimeter is the distance all the way around.", "A rectangle has two lengths and two widths.",
                 f"{l} + {w} + {l} + {w}.")
        sol = (f"Perimeter = {l} + {w} + {l} + {w} = {ans}.",)
    return dict(family=f"AREA:{'A' if area_q else 'P'}:{min(l,w)}x{max(l,w)}", prompt=prompt, answer=Fraction(ans),
                misconceptions=((Fraction(wrong), code),) if wrong != ans else (),
                visual={"type": "rectangle", "l": l, "w": w}, hints=hints, solution=sol)


def _nb10(item_id, mode, rng):
    a = rng.randint(1, 9)
    ans = 10 - a
    prompt = (f"You have {a} stickers. How many more do you need to make 10?" if mode == "transfer" else f"{a} + ? = 10")
    mis = {Fraction(10 + a): "BOND_ADDED"}
    for v in (ans - 1, ans + 1):
        if 0 <= v <= 10:
            mis[Fraction(v)] = "OFF_BY_ONE_COUNT"
    mis.pop(Fraction(ans), None)
    return dict(family=f"NB10:{a}", prompt=prompt, answer=Fraction(ans), misconceptions=tuple(mis.items()),
                visual={"type": "tenframe", "filled": a},
                hints=("A ten-frame has 10 boxes. Some are full.", "Count the EMPTY boxes.",
                       f"{a} boxes are full, so count on from {a} to 10."),
                solution=(f"{a} boxes are full.", f"{10 - a} boxes are empty.", f"{a} + {ans} = 10."))


def _fr_mul(item_id, mode, rng):
    b = rng.choice((2, 3, 4, 5, 6))
    d = rng.choice((2, 3, 4, 5, 6))
    a = rng.randint(1, b - 1)
    c = rng.randint(1, d - 1)
    ans = Fraction(a, b) * Fraction(c, d)
    prompt = (f"There is {a}/{b} of a cake left. You eat {c}/{d} of what's left. What fraction of the whole cake did you eat?"
              if mode == "transfer" else f"{a}/{b} × {c}/{d} = ?")
    mis = {Fraction(a, b) + Fraction(c, d): "ADDED_FRACTIONS"}
    if b == d:
        mis[Fraction(a * c, b)] = "KEPT_DENOMINATOR"
    mis.pop(ans, None)
    return dict(family=f"FMUL:{a}/{b}x{c}/{d}", prompt=prompt, answer=ans, misconceptions=tuple(mis.items()),
                hints=("Multiply the top numbers together.", "Then multiply the bottom numbers together.",
                       f"{a} × {c} on top, {b} × {d} on the bottom."),
                solution=(f"Tops: {a} × {c} = {a * c}.", f"Bottoms: {b} × {d} = {b * d}.",
                          f"{a * c}/{b * d}" + (f" = {fmt(ans)} in simplest form." if fmt(ans) != f"{a * c}/{b * d}" else ".")))


def _ord_ops(item_id, mode, rng):
    form = rng.choice(("add_mul", "bracket", "sub_div"))
    if form == "add_mul":
        a, b, c = rng.randint(2, 12), rng.randint(2, 9), rng.randint(2, 9)
        expr, ans, wrong, code = f"{a} + {b} × {c}", a + b * c, (a + b) * c, "LEFT_TO_RIGHT"
        steps = (f"Multiply first: {b} × {c} = {b * c}.", f"Then add: {a} + {b * c} = {ans}.")
        story = f"Sami has {a} pens and buys {b} packs of {c} pens. How many pens does he have now?"
    elif form == "bracket":
        a, b, c = rng.randint(2, 9), rng.randint(2, 9), rng.randint(2, 6)
        expr, ans, wrong, code = f"({a} + {b}) × {c}", (a + b) * c, a + b * c, "IGNORED_BRACKETS"
        steps = (f"Brackets first: {a} + {b} = {a + b}.", f"Then multiply: {a + b} × {c} = {ans}.")
        story = f"Each of {c} tables has {a} red cups and {b} blue cups. How many cups altogether?"
    else:
        c = rng.randint(2, 6)
        b = c * rng.randint(2, 6)
        a = rng.randint(b // c + 1, 30)
        expr, ans = f"{a} − {b} ÷ {c}", a - b // c
        wrong, code = Fraction(a - b, c), "LEFT_TO_RIGHT"
        steps = (f"Divide first: {b} ÷ {c} = {b // c}.", f"Then subtract: {a} − {b // c} = {ans}.")
        story = f"Lina has {a} dinars. A pack of {c} pencils costs {b} dinars, so each pencil costs the same. She buys one pencil. How many dinars does she have left?"
    prompt = story if mode == "transfer" else f"{expr} = ?"
    mis = ((Fraction(wrong), code),) if Fraction(wrong) != ans else ()
    return dict(family=f"OPS:{expr}", prompt=prompt, answer=Fraction(ans), misconceptions=mis,
                hints=("Order: brackets, then × and ÷, then + and −.", "Find the part to do first.", steps[0]),
                solution=steps)


def _wrap(fn):
    def gen(item_id, skill, mode, rng):
        d = fn(item_id, mode, rng)
        d.pop("note", None)
        return MathItem(item_id, skill, mode, d["family"], d["prompt"], "number", d["answer"],
                        require_simplest=d.get("require_simplest", False), visual=d.get("visual"),
                        hints=tuple(d.get("hints", ())), solution=tuple(d.get("solution", ())),
                        misconceptions=tuple(d.get("misconceptions", ())), display=d.get("display"))
    return gen


def _m20_gen(node):
    def gen(item_id, skill, mode, rng):
        return _m20(item_id, node, mode, rng)
    return gen


D02 = "D02 M20 micro-map v1.0; engine ilp_core v0.1.3"
MOE = "Original item; strand aligned in intent with Singapore MOE primary mathematics syllabus (unreviewed)"
SKILLS = {s.code: s for s in (
    Skill(M20[0], "Numbers to 20 on the number line", "early", (), "Count objects, find numbers on a line, what comes next.",
          ("Numbers grow bigger as we move right on the number line.", "Counting: touch each object once."), D02, _m20_gen(M20[0])),
    Skill(M20[1], "Adding: joining and jumping right", "early", (M20[0],), "Understand addition as joining; jump right on the line.",
          ("Adding means putting groups together.", "On the number line, adding is jumping to the right."), D02, _m20_gen(M20[1])),
    Skill(M20[2], "Taking away: removing and jumping left", "early", (M20[0],), "Understand subtraction as taking away; jump left.",
          ("Taking away means some leave the group.", "On the number line, taking away is jumping to the left."), D02, _m20_gen(M20[2])),
    Skill(M20[3], "Addition facts within 20", "early", (M20[1],), "Add two numbers with a total up to 20.",
          ("Make ten first: 8 + 5 = 8 + 2 + 3 = 13.",), D02, _m20_gen(M20[3])),
    Skill(M20[4], "Subtraction facts within 20", "early", (M20[2],), "Subtract within 20.",
          ("Count back, or think of the addition fact: 13 − 5 = ? because 5 + 8 = 13.",), D02, _m20_gen(M20[4])),
    Skill("NB10", "Number bonds to 10", "early", (M20[0],), "Pairs of numbers that make 10.",
          ("Ten-frames show how many more make 10.", "7 and 3 make 10, so 7 + 3 = 10."), MOE, _wrap(_nb10)),
    Skill("PV3", "Place value to 1000", "core", (M20[3],), "Hundreds, tens and ones.",
          ("A digit's value depends on its place.", "In 472, the 7 is worth 70."), MOE, _wrap(_pv3)),
    Skill("MUL", "Multiplication facts to 10 × 10", "core", (M20[3],), "Equal groups and arrays.",
          ("3 × 4 means 3 groups of 4.", "Arrays show multiplication as rows and columns."), MOE, _wrap(_mul)),
    Skill("DIV", "Division facts", "core", ("MUL",), "Sharing into equal groups; division undoes multiplication.",
          ("12 ÷ 3 asks: 3 equal groups, how many in each?", "Use the related multiplication fact."), MOE, _wrap(_div)),
    Skill("AREA", "Area and perimeter of rectangles", "core", ("MUL",), "Squares inside vs distance around.",
          ("Area = length × width (squares inside).", "Perimeter = all four sides added (distance around)."), MOE, _wrap(_area)),
    Skill("FR_EQ", "Equivalent fractions", "core", ("MUL",), "Same amount, different-sized pieces.",
          ("Multiplying top and bottom by the same number keeps the fraction's size.",), MOE, _wrap(_fr_eq)),
    Skill("FR_ADD_SAME", "Adding fractions with the same denominator", "core", ("FR_EQ",), "Add the tops; the piece size stays.",
          ("3/8 + 2/8: the pieces are eighths, so count eighths: 5/8.",), MOE, _wrap(_fr_add_same)),
    Skill("DEC_ADD", "Adding decimals", "core", ("PV3",), "Line up the decimal point.",
          ("Tenths add to tenths, hundredths to hundredths.",), MOE, _wrap(_dec_add)),
    Skill("FR_SIMPLIFY", "Simplifying fractions", "advanced", ("FR_EQ", "DIV"), "Divide top and bottom by a common factor.",
          ("6/8 = 3/4 because both 6 and 8 divide by 2.",), MOE, _wrap(_fr_simplify)),
    Skill("FR_ADD_UNLIKE", "Adding fractions with different denominators", "advanced", ("FR_EQ", "FR_ADD_SAME"),
          "Rename to a common denominator, then add.", ("1/2 + 1/3 = 3/6 + 2/6 = 5/6.",), MOE, _wrap(_fr_add_unlike)),
    Skill("PCT", "Percentages of amounts", "advanced", ("FR_EQ", "DEC_ADD"), "Percent means per hundred.",
          ("25% of 80 = 25/100 × 80 = 20.", "10% is one tenth; 50% is one half."), MOE, _wrap(_pct)),
    Skill("RATIO", "Sharing in a ratio (bar models)", "advanced", ("DIV",), "Use equal boxes to share a total.",
          ("Ratio 2:3 means 5 equal parts in total.",), MOE, _wrap(_ratio)),
    Skill("FR_MUL", "Multiplying fractions", "advanced", ("FR_SIMPLIFY",), "Tops times tops, bottoms times bottoms.",
          ("1/2 × 3/4 = 3/8.", "'Of' means multiply: half of 3/4 is 3/8."), MOE, _wrap(_fr_mul)),
    Skill("ORD_OPS", "Order of operations", "advanced", ("MUL", "DIV"), "Brackets, then × ÷, then + −.",
          ("2 + 3 × 4 = 2 + 12 = 14, not 20.", "Brackets change the order: (2 + 3) × 4 = 20."), MOE, _wrap(_ord_ops)),
    Skill("ALG1", "One-step equations", "advanced", ("DIV", "ORD_OPS"), "Keep the balance: do the same to both sides.",
          ("x + 5 = 12, so subtract 5 from both sides: x = 7.",), MOE, _wrap(_alg1)),
    Skill("ALG2", "Two-step equations", "advanced", ("ALG1",), "Undo operations in reverse order.",
          ("3x + 4 = 19 → 3x = 15 → x = 5.",), MOE, _wrap(_alg2)),
)}
BANDS = ("early", "core", "advanced")


def make_id(skill, mode, seed):
    if skill not in SKILLS or mode not in MODES:
        raise ValueError("unknown skill or mode")
    return f"{skill}|{mode}|{int(seed)}"


def item(item_id):
    """Regenerate an item from its ID (deterministic)."""
    skill, mode, seed = item_id.split("|")
    if skill not in SKILLS or mode not in MODES or not seed.lstrip("-").isdigit():
        raise ValueError("invalid item id")
    return SKILLS[skill].generator(item_id, skill, mode, _rng(item_id))


def fresh_item(skill, mode, exposed_families, start_seed=0, max_tries=400):
    """First item (by seed) whose family this learner has not seen; None if exhausted."""
    for seed in range(start_seed, start_seed + max_tries):
        it = item(make_id(skill, mode, seed))
        if it.family not in exposed_families:
            return it
    return None


def worked_example(skill):
    return item(make_id(skill, "lesson", 7))


def graph_errors():
    """Return a list of structural problems in the skill graph (empty = valid)."""
    errors = []
    for s in SKILLS.values():
        for p in s.prereqs:
            if p not in SKILLS:
                errors.append(f"{s.code}: missing prerequisite {p}")
            if p == s.code:
                errors.append(f"{s.code}: self prerequisite")
    seen, stack = set(), set()

    def visit(code):
        if code in stack:
            errors.append(f"cycle at {code}")
            return
        if code in seen:
            return
        stack.add(code)
        for p in SKILLS[code].prereqs:
            if p in SKILLS:
                visit(p)
        stack.discard(code)
        seen.add(code)

    for code in SKILLS:
        visit(code)
    return errors


# Curriculum skills (Grade 1-6) live in their own modules and join the graph here.
from .skills_number import NUMBER_MISCONCEPTIONS, NUMBER_SKILLS  # noqa: E402
from .skills_space import SPACE_MISCONCEPTIONS, SPACE_SKILLS  # noqa: E402

SKILLS.update({s.code: s for s in NUMBER_SKILLS})
MISCONCEPTIONS.update({k: v for k, v in NUMBER_MISCONCEPTIONS.items() if k not in MISCONCEPTIONS})

SKILLS.update({s.code: s for s in SPACE_SKILLS})
MISCONCEPTIONS.update({k: v for k, v in SPACE_MISCONCEPTIONS.items() if k not in MISCONCEPTIONS})
