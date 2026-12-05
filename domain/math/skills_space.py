"""Measurement, time, geometry, area/volume, statistics and algebra skills (Grades 1-6).

Original items written for this platform. Status: UNREVIEWED original content,
aligned in intent with the outcomes and sequence of the Jordanian primary
mathematics curriculum (measurement, geometry, data handling and early algebra
strands); no textbook or third-party questions are copied. Answer keys are
computed, never typed by hand.

Exports
-------
* ``SPACE_SKILLS``: tuple of new ``Skill`` objects (merge into ``skills.SKILLS``).
* ``SPACE_MISCONCEPTIONS``: new misconception codes -> (child-facing message, remediation skill).
* ``SPACE_CURRICULUM``: units (contract v0.3) for these strands, Grades 1-6.
* ``check_choice(item, response)``: checker for non-engine ``kind == "choice"`` items.

Generators return the same dict shape as ``skills._wrap`` generators; a dict with
``choices`` becomes a choice item (``answer_choice`` is the key, misconceptions are
``(wrong choice value, CODE)`` pairs). Choice values are at most 16 characters
because the view truncates the posted ``choice`` field to 16.
"""
from fractions import Fraction as F
from math import cos, radians, sin

from .answers import fmt, fmt_decimal
from .skills import NAMES, MathItem, Skill

STATUS = "unreviewed-original"
SRC = ("Original item (unreviewed); outcomes and sequence aligned in intent with the Jordanian primary "
       "mathematics curriculum strands for measurement, geometry, data and early algebra")

DAYS = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")
MONTHS = (("January", 31), ("February", 28), ("March", 31), ("April", 30), ("May", 31), ("June", 30), ("July", 31),
          ("August", 31), ("September", 30), ("October", 31), ("November", 30), ("December", 31))


# ------------------------------------------------------------------ helpers
def _nm(answer, *pairs):
    """Misconception pairs for a number item: drop None/negative/duplicate values and the answer itself."""
    out = {}
    answer = F(answer)
    for v, code in pairs:
        if v is None:
            continue
        v = F(v)
        if v == answer or v < 0 or v >= 10 ** 7 or v in out:  # answers.parse reads at most 7 digits
            continue
        out[v] = code
    return tuple(out.items())


def _options(rng, correct, wrongs, limit=4):
    """correct: (value, label); wrongs: [(value, label, code or None)]. Returns (choices, answer_choice, misconceptions)."""
    opts, seen, mis = [correct], {correct[0]}, []
    for v, label, code in wrongs:
        if v is None or v in seen or len(opts) >= limit:
            continue
        seen.add(v)
        opts.append((v, label))
        if code:
            mis.append((v, code))
    rng.shuffle(opts)
    return dict(choices=tuple(opts), answer_choice=correct[0], misconceptions=tuple(mis))


def _ordinal(n):
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def _gen(fn):
    """Wrap a dict-returning generator into a ``MathItem`` (number or choice)."""
    def gen(item_id, skill, mode, rng):
        d = fn(item_id, mode, rng)
        common = dict(visual=d.get("visual"), hints=tuple(d.get("hints", ())), solution=tuple(d.get("solution", ())),
                      misconceptions=tuple(d.get("misconceptions", ())))
        if "choices" in d:
            return MathItem(item_id, skill, mode, d["family"], d["prompt"], "choice", None, tuple(d["choices"]),
                            d["answer_choice"], **common)
        return MathItem(item_id, skill, mode, d["family"], d["prompt"], "number", F(d["answer"]),
                        display=d.get("display"), **common)
    gen.raw = fn
    return gen


def _clock_text(h, m):
    return f"{h}:{m:02d}"


def _h12(total_minutes):
    h = (total_minutes // 60) % 12
    return 12 if h == 0 else h


# ======================================================================
# MEASUREMENT
# ======================================================================
LEN_OBJECTS = ("pencil", "crayon", "ribbon", "leaf", "key", "spoon", "toy car", "feather", "paintbrush", "straw")


def _len_measure(item_id, mode, rng):
    obj = rng.choice(LEN_OBJECTS)
    name = rng.choice(NAMES)
    if rng.random() < 0.3:
        a = rng.randint(8, 20)
        b = rng.randint(3, a - 1)
        obj2 = rng.choice([o for o in LEN_OBJECTS if o != obj])
        ans = a - b
        prompt = (f"{name}'s {obj} is {a} cm long and {name}'s {obj2} is {b} cm long. How many centimetres longer is the {obj}?"
                  if mode == "transfer" else
                  f"A {obj} is {a} cm long. A {obj2} is {b} cm long. How many centimetres longer is the {obj}?")
        return dict(family=f"LENC:{a}-{b}", prompt=prompt, answer=ans, misconceptions=_nm(ans, (a + b, "ADDED_INSTEAD")),
                    hints=("'How much longer' asks for the difference between the two lengths.",
                           "Take the shorter length away from the longer length.", f"Work out {a} − {b}."),
                    solution=(f"The {obj} is {a} cm and the {obj2} is {b} cm.", f"{a} − {b} = {ans}, so the {obj} is {ans} cm longer."))
    start = rng.choice((0, 0, 1, 2, 3, 4, 5, 6))
    length = rng.randint(2, min(12, 15 - start))
    end = start + length
    prompt = (f"{name} lays a {obj} along a ruler to measure it for a school project. How many centimetres long is the {obj}?"
              if mode == "transfer" else f"How long is the {obj}? Give your answer in centimetres.")
    mis = _nm(length, (end if start else None, "RULER_END_READ"), (length + 1, "RULER_COUNT_MARKS"))
    return dict(family=f"LEN:{obj}:{start}:{end}", prompt=prompt, answer=length, misconceptions=mis,
                visual={"type": "ruler", "max": 15, "start": start, "end": end, "unit": "cm", "label": obj},
                hints=(f"Look where the {obj} starts and where it ends on the ruler.",
                       f"The {obj} starts at {start}, not always at 0." if start else f"The {obj} starts at 0.",
                       f"Count the centimetre spaces (not the marks) from {start} to the end of the {obj}."),
                solution=(f"The {obj} starts at {start} cm and ends at {end} cm.",
                          f"{end} − {start} = {length}, so it is {length} cm long."))


SCALE_SETUPS = ((10, 5, 10), (5, 2, 20), (2, 5, 20), (100, 2, 10), (50, 2, 10), (20, 5, 10), (25, 2, 8))
UNIT_WORDS = {"ml": "millilitres", "g": "grams", "kg": "kilograms", "cm": "centimetres", "m": "metres", "mm": "millimetres",
              "km": "kilometres", "l": "litres"}


def _meas_scale(item_id, mode, rng):
    step, le, n = rng.choice(SCALE_SETUPS)
    style = rng.choice(("jug", "scale"))
    unit = "ml" if style == "jug" else ("kg" if step * n <= 40 else "g")
    k = rng.choice([i for i in range(1, n) if i % le])
    value = step * k
    below = (k // le) * le * step
    lab = le * step
    word = UNIT_WORDS[unit]
    name = rng.choice(NAMES)
    if style == "jug":
        prompt = (f"{name} pours oil into a measuring jug for a recipe. How many millilitres of oil are in the jug?"
                  if mode == "transfer" else "How many millilitres of water are in the jug?")
    else:
        thing = "a sack of rice" if unit == "kg" else "a bag of lentils"
        prompt = (f"{name} weighs {thing} at the market. How many {word} does it weigh?" if mode == "transfer"
                  else f"What does the scale show? Give your answer in {word}.")
    mis = _nm(value, (k, "SCALE_STEP_ONE"), (below + k % le, "SCALE_COUNTED_ONES"))
    return dict(family=f"SC:{style}:{step}:{le}:{k}", prompt=prompt, answer=value, misconceptions=mis,
                visual={"type": "measure_scale", "style": style, "step": step, "label_every": le, "ticks": n,
                        "value": value, "unit": unit},
                hints=("Look at the numbers written on the scale first.",
                       f"The labelled numbers go up in {lab}s with {le} small spaces between them, so each small mark is worth {step}.",
                       f"Find the last labelled number below the level ({below}) and count on in {step}s."),
                solution=(f"Each small mark is worth {lab} ÷ {le} = {step} {unit}.",
                          f"The level is {k % le} mark{'s' if k % le != 1 else ''} above {below}: "
                          f"{below} + {k % le} × {step} = {value} {unit}."))


def _money_jod(item_id, mode, rng):
    name = rng.choice(NAMES)
    if rng.random() < 0.7:
        tens, fives = rng.randint(0, 5), rng.randint(0, 6)
        halves = 1 if rng.random() < 0.2 else 0
        quarters = 1 if rng.random() < 0.25 else 0
        if tens + fives + halves + quarters < 2:
            tens += 1
            fives += 1
        coin_list = [50] * halves + [25] * quarters + [10] * tens + [5] * fives
        total = sum(coin_list)
        prompt = (f"{name} empties a money box and finds these coins. How many piastres are there altogether?"
                  if mode == "transfer" else "How many piastres are these coins worth altogether?")
        mis = _nm(total, (len(coin_list), "COINS_NOT_VALUE"), (10 * len(coin_list), "COIN_VALUE_MIXED"))
        parts = []
        if halves:
            parts.append("half a dinar is 50 piastres")
        if quarters:
            parts.append("a quarter dinar is 25 piastres")
        return dict(family=f"MJ:{halves}:{quarters}:{tens}:{fives}", prompt=prompt, answer=total, misconceptions=mis,
                    visual={"type": "coins", "coins": coin_list},
                    hints=("Count the value written on each coin, not the number of coins.",
                           "Start with the biggest coins, then count on." + (" Remember: " + " and ".join(parts) + "." if parts else ""),
                           f"Count the 10s first: {tens} coins of 10 make {10 * tens}. Then count on in 5s."),
                    solution=tuple(s for s in (
                        f"Big coins: {50 * halves + 25 * quarters} piastres." if halves or quarters else None,
                        f"{tens} × 10 = {10 * tens} piastres.", f"{fives} × 5 = {5 * fives} piastres.",
                        f"Altogether: {total} piastres.") if s))
    pay = rng.choice((50, 100))
    price = rng.randrange(5, pay, 5)
    ans = pay - price
    paid = "a half-dinar coin (50 piastres)" if pay == 50 else "a 1-dinar note (100 piastres)"
    thing = rng.choice(("a pencil", "an eraser", "a bottle of water", "a small notebook", "a bag of seeds"))
    prompt = (f"{name} buys {thing} for {price} piastres at the school shop and pays with {paid}. How many piastres change does {name} get?"
              if mode == "transfer" else f"Something costs {price} piastres. You pay with {paid}. How many piastres change do you get?")
    return dict(family=f"MJC:{pay}-{price}", prompt=prompt, answer=ans, misconceptions=_nm(ans, (pay + price, "ADDED_INSTEAD")),
                hints=("Change is what is left after paying: take the price away from what you paid.",
                       f"You paid {pay} piastres.", f"Count on from {price} to {pay}."),
                solution=(f"{pay} − {price} = {ans}.", f"The change is {ans} piastres."))


def _money_change(item_id, mode, rng):
    name = rng.choice(NAMES)
    v = rng.choice(("convert", "change", "total"))
    if v == "convert":
        d, f = rng.randint(1, 9), rng.randrange(50, 1000, 50)
        ans = 1000 * d + f
        thing = rng.choice(("A school bag", "A football", "A box of dates", "A storybook"))
        prompt = (f"{thing} costs {d} dinar{'s' if d > 1 else ''} and {f} fils. How many fils is that?" if mode == "transfer"
                  else f"How many fils are there in {d} dinar{'s' if d > 1 else ''} and {f} fils?")
        mis = _nm(ans, (100 * d + f, "CONVERT_FACTOR"), (d + f, "MIXED_UNIT_IGNORED"))
        return dict(family=f"MC:C:{d}:{f}", prompt=prompt, answer=ans, misconceptions=mis,
                    hints=("1 dinar = 1000 fils.", f"Change the dinars to fils first: {d} × 1000.", f"Then add the {f} fils."),
                    solution=(f"{d} dinar{'s' if d > 1 else ''} = {d} × 1000 = {1000 * d} fils.", f"{1000 * d} + {f} = {ans} fils."))
    if v == "change":
        pay = rng.choice((1, 1, 2, 5))
        price = rng.randrange(150, 1000 * pay, 50)
        ans = 1000 * pay - price
        thing = rng.choice(("a falafel sandwich", "a bus ticket", "a bag of oranges", "a pack of crayons", "a kilo of tomatoes"))
        prompt = (f"{name} buys {thing} for {price} fils and pays with a {pay}-dinar note. How many fils change does {name} get?"
                  if mode == "transfer" else f"An item costs {price} fils. You pay with a {pay}-dinar note. How many fils change do you get?")
        mis = _nm(ans, (1000 * pay + price, "ADDED_INSTEAD"), (100 * pay - price if 100 * pay > price else None, "CONVERT_FACTOR"))
        return dict(family=f"MC:CH:{pay}:{price}", prompt=prompt, answer=ans, misconceptions=mis,
                    hints=("1 dinar = 1000 fils.", f"A {pay}-dinar note is worth {1000 * pay} fils.", f"Work out {1000 * pay} − {price}."),
                    solution=(f"{pay} dinar{'s' if pay > 1 else ''} = {1000 * pay} fils.", f"{1000 * pay} − {price} = {ans} fils change."))
    d1, f1, f2 = rng.randint(1, 4), rng.randrange(50, 1000, 50), rng.randrange(100, 1000, 50)
    ans = 1000 * d1 + f1 + f2
    a, b = rng.choice((("A notebook", "a pen"), ("A lunch box", "a juice"), ("A ball", "a pump"), ("A puzzle", "a card")))
    prompt = (f"{a} costs {d1} dinar{'s' if d1 > 1 else ''} and {f1} fils, and {b} costs {f2} fils. "
              f"How many fils do they cost altogether?")
    if mode == "transfer":
        prompt = f"{name} goes shopping in Amman. " + prompt
    mis = _nm(ans, (d1 + f1 + f2, "MIXED_UNIT_IGNORED"), (100 * d1 + f1 + f2, "CONVERT_FACTOR"))
    return dict(family=f"MC:T:{d1}:{f1}:{f2}", prompt=prompt, answer=ans, misconceptions=mis,
                hints=("Write every price in fils first.", f"{d1} dinar{'s' if d1 > 1 else ''} and {f1} fils = {1000 * d1 + f1} fils.",
                       f"Now add {f2} fils."),
                solution=(f"{d1} dinar{'s' if d1 > 1 else ''} and {f1} fils = {1000 * d1 + f1} fils.",
                          f"{1000 * d1 + f1} + {f2} = {ans} fils."))


CONVERSIONS = (("m", "cm", 100), ("cm", "mm", 10), ("km", "m", 1000), ("kg", "g", 1000), ("l", "ml", 1000))
WRONG_FACTOR = {10: 100, 100: 1000, 1000: 100}
CONVERT_STORIES = {
    "m": "A rope for a tent is {n} m long.", "cm": "A beetle is {n} cm long.", "km": "{name} walks {n} km on a trail near Ajloun.",
    "kg": "A bag of rice weighs {n} kg.", "l": "A water container holds {n} litres.",
    "g": "A bag of flour weighs {n} g.", "ml": "A jug holds {n} ml of lemonade.", "mm": "A snail shell is {n} mm wide.",
}


def _conv_story(unit, n, name):
    return CONVERT_STORIES[unit].format(n=n, name=name)


def _meas_convert(item_id, mode, rng):
    big, small, f = rng.choice(CONVERSIONS)
    wf = WRONG_FACTOR[f]
    bw, sw = UNIT_WORDS[big], UNIT_WORDS[small]
    name = rng.choice(NAMES)
    v = rng.choice(("down", "up", "mixed"))
    hint1 = f"1 {bw[:-1] if bw.endswith('s') else bw} = {f} {sw}."
    if v == "down":
        n = rng.randint(2, 12)
        ans = n * f
        prompt = (f"{_conv_story(big, n, name)} How many {sw} is that?" if mode == "transfer"
                  else f"How many {sw} are there in {n} {bw}?")
        mis = _nm(ans, (n * wf, "CONVERT_FACTOR"), (F(n, f), "CONVERT_DIRECTION"))
        return dict(family=f"CV:D:{big}:{n}", prompt=prompt, answer=ans, misconceptions=mis,
                    hints=(hint1, "Bigger unit to smaller unit: you need MORE of the small units, so multiply.", f"{n} × {f}."),
                    solution=(hint1, f"{n} × {f} = {ans}, so {n} {bw} = {ans} {sw}."))
    if v == "up":
        n = rng.randint(2, 12)
        value = n * f
        prompt = (f"{_conv_story(small, value, name)} How many {bw} is that?" if mode == "transfer"
                  else f"How many {bw} are there in {value} {sw}?")
        mis = _nm(n, (value * f, "CONVERT_DIRECTION"), (F(value, wf), "CONVERT_FACTOR"))
        return dict(family=f"CV:U:{big}:{n}", prompt=prompt, answer=n, misconceptions=mis,
                    hints=(hint1, "Smaller unit to bigger unit: you need FEWER of the big units, so divide.", f"{value} ÷ {f}."),
                    solution=(hint1, f"{value} ÷ {f} = {n}, so {value} {sw} = {n} {bw}."))
    n = rng.randint(1, 9)
    r = rng.randint(1, 9) if f == 10 else (rng.randrange(5, 100, 5) if f == 100 else rng.randrange(50, 1000, 50))
    ans = n * f + r
    one = bw[:-1] if n == 1 else bw
    prompt = (f"{name} measures something and finds it is {n} {one} and {r} {sw}. How many {sw} is that altogether?"
              if mode == "transfer" else f"How many {sw} are there in {n} {one} and {r} {sw}?")
    mis = _nm(ans, (n * wf + r, "CONVERT_FACTOR"), (n + r, "MIXED_UNIT_IGNORED"))
    return dict(family=f"CV:M:{big}:{n}:{r}", prompt=prompt, answer=ans, misconceptions=mis,
                hints=(hint1, f"Change the {bw} into {sw} first: {n} × {f}.", f"Then add the extra {r} {sw}."),
                solution=(f"{n} {one} = {n * f} {sw}.", f"{n * f} + {r} = {ans} {sw}."))


def _meas_convert_dec(item_id, mode, rng):
    big, small, f = rng.choice(CONVERSIONS)
    wf = 10 * f if f < 1000 else 100
    bw, sw = UNIT_WORDS[big], UNIT_WORDS[small]
    name = rng.choice(NAMES)
    hint1 = f"1 {bw[:-1]} = {f} {sw}."
    if rng.random() < 0.5:
        places = 1 if f == 10 else rng.choice((1, 2)) if f == 100 else rng.choice((1, 2, 3))
        while True:
            x = F(rng.randint(11, 10 ** places * 9 + 9), 10 ** places)
            if x.denominator != 1:
                break
        ans = x * f
        xs = fmt_decimal(x, 3)
        prompt = (f"{_conv_story(big, xs, name)} How many {sw} is that?" if mode == "transfer"
                  else f"Convert {xs} {bw} to {sw}. How many {sw}?")
        mis = _nm(ans, (x * wf, "CONVERT_FACTOR"), (x / f, "CONVERT_DIRECTION"))
        return dict(family=f"CVD:D:{big}:{xs}", prompt=prompt, answer=ans, misconceptions=mis,
                    display=fmt_decimal(ans, 3),
                    hints=(hint1, f"Multiply by {f}: the digits move {len(str(f)) - 1} place{'s' if f > 10 else ''} to the left.",
                           f"{xs} × {f}."),
                    solution=(hint1, f"{xs} × {f} = {fmt_decimal(ans, 3)}, so {xs} {bw} = {fmt_decimal(ans, 3)} {sw}."))
    while True:
        n = rng.randint(1, 3 * f - 1)
        if n % f and (f < 1000 or n % 5 == 0):
            break
    ans = F(n, f)
    prompt = (f"{_conv_story(small, n, name)} How many {bw} is that? Answer with a decimal." if mode == "transfer"
              else f"Convert {n} {sw} to {bw}. How many {bw}? Answer with a decimal.")
    mis = _nm(ans, (F(n, wf), "CONVERT_FACTOR"), (n * f, "CONVERT_DIRECTION"))
    return dict(family=f"CVD:U:{big}:{n}", prompt=prompt, answer=ans, misconceptions=mis, display=fmt_decimal(ans, 3),
                hints=(hint1, f"Divide by {f}: the digits move {len(str(f)) - 1} place{'s' if f > 10 else ''} to the right.",
                       f"{n} ÷ {f}."),
                solution=(hint1, f"{n} ÷ {f} = {fmt_decimal(ans, 3)}, so {n} {sw} = {fmt_decimal(ans, 3)} {bw}."))


# ======================================================================
# TIME
# ======================================================================
def _hour_label(h, m):
    return f"{h} o'clock" if m == 0 else f"half past {h}"


def _time_hour(item_id, mode, rng):
    h = rng.randint(1, 12)
    m = rng.choice((0, 30))
    v = rng.choice(("read", "later", "earlier"))
    events = ("school starts", "lunch is ready", "the bus comes", "Grandma visits", "the park opens", "football practice begins")
    vis = {"type": "clock", "times": [[h, m]]}
    nxt, prv = h % 12 + 1, (h - 2) % 12 + 1
    if v == "read":
        correct = (_clock_text(h, m), _hour_label(h, m))
        if m:
            wrongs = [(_clock_text(nxt, 30), _hour_label(nxt, 30), "HALF_PAST_NEXT"),
                      (_clock_text(h, 0), _hour_label(h, 0), "HALF_OCLOCK_MIX"),
                      ("6:00" if h != 6 else None, "6 o'clock", "HANDS_SWAPPED"),
                      (_clock_text(prv, 30), _hour_label(prv, 30), None)]
        else:
            wrongs = [(_clock_text(h, 30), _hour_label(h, 30), "HALF_OCLOCK_MIX"),
                      ("12:00" if h != 12 else None, "12 o'clock", "HANDS_SWAPPED"),
                      (_clock_text(nxt, 0), _hour_label(nxt, 0), None), (_clock_text(prv, 0), _hour_label(prv, 0), None)]
        ev = rng.choice(events)
        prompt = (f"The clock shows when {ev}. What time is that?" if mode == "transfer" else "What time does the clock show?")
        d = _options(rng, correct, wrongs)
        return dict(family=f"TH:R:{h}:{m}", prompt=prompt, visual=vis, **d,
                    hints=("The short hand shows the hour. The long hand shows the minutes.",
                           "Long hand on 12: o'clock. Long hand on 6: half past." ,
                           "At half past, the short hand is halfway between two numbers: read the number it has just passed."),
                    solution=(("The long hand points to 12, so it is o'clock." if m == 0 else
                               "The long hand points to 6, so it is half past."),
                              (f"The short hand points to {h}." if m == 0 else f"The short hand has just passed {h}."),
                              f"The time is {_hour_label(h, m)}."))
    later = v == "later"
    th = nxt if later else prv
    correct = (_clock_text(th, m), _hour_label(th, m))
    other = prv if later else nxt
    wrongs = [(_clock_text(other, m), _hour_label(other, m), "TIME_WRONG_WAY"),
              (_clock_text(h, m), _hour_label(h, m), None),
              (_clock_text(h if m == 0 else th, 30 - m), _hour_label(h if m == 0 else th, 30 - m), None)]
    word = "later" if later else "earlier"
    ev = rng.choice(events)
    prompt = (f"It is the time on the clock. {ev[0].upper() + ev[1:]} one hour {word}. At what time is that?"
              if mode == "transfer" else f"What time will it be one hour {word} than the time on the clock?"
              if later else f"What time was it one hour {word} than the time on the clock?")
    d = _options(rng, correct, wrongs)
    return dict(family=f"TH:{v}:{h}:{m}", prompt=prompt, visual=vis, **d,
                hints=("First read the time on the clock.",
                       "One hour " + word + ": the short hand moves one number " + ("forward (clockwise)." if later else "back."),
                       f"The clock shows {_hour_label(h, m)}."),
                solution=(f"The clock shows {_hour_label(h, m)}.", f"One hour {word} is {_hour_label(th, m)}."))


def _time_5min(item_id, mode, rng):
    h = rng.randint(1, 12)
    m = rng.randrange(5, 60, 5)
    vis = {"type": "clock", "times": [[h, m]]}
    events = ("the football match starts", "the cake comes out of the oven", "the class goes to the library",
              "Grandpa's train arrives", "the shop opens")
    hints = ("The short hand shows the hour it has just passed. The long hand shows the minutes.",
             "Count the minutes in 5s: each number on the clock is 5 more minutes after 12.",
             f"The long hand points to {m // 5}, which means {m // 5} × 5 minutes.")
    sol = (f"The short hand has passed {h}, so the hour is {h}.", f"The long hand points to {m // 5}: {m // 5} × 5 = {m} minutes.",
           f"The time is {_clock_text(h, m)}.")
    if rng.random() < 0.3:
        prompt = (f"The clock shows when {rng.choice(events)}. How many minutes past {h} o'clock is that?"
                  if mode == "transfer" else f"How many minutes past {h} o'clock does the clock show?")
        return dict(family=f"T5:N:{h}:{m}", prompt=prompt, answer=m, visual=vis, hints=hints, solution=sol,
                    misconceptions=_nm(m, (m // 5, "MINUTE_HAND_NUMBER")))
    swapped_h = m // 5 or 12
    wrongs = [(_clock_text(h, m // 5), _clock_text(h, m // 5), "MINUTE_HAND_NUMBER"),
              (_clock_text(h % 12 + 1, m), _clock_text(h % 12 + 1, m), "HOUR_HAND_NEXT" if m >= 30 else None),
              (_clock_text(swapped_h, (h * 5) % 60), _clock_text(swapped_h, (h * 5) % 60), "HANDS_SWAPPED"),
              (_clock_text((h - 2) % 12 + 1, m), _clock_text((h - 2) % 12 + 1, m), None)]
    d = _options(rng, (_clock_text(h, m), _clock_text(h, m)), wrongs)
    prompt = (f"The clock shows when {rng.choice(events)}. What time is that?" if mode == "transfer"
              else "What time does the clock show?")
    return dict(family=f"T5:C:{h}:{m}", prompt=prompt, visual=vis, hints=hints, solution=sol, **d)


def _calendar(item_id, mode, rng):
    name = rng.choice(NAMES)
    v = rng.choice(("until", "until", "weekday", "weekday", "month", "across"))
    mi = rng.randrange(12)
    month, length = MONTHS[mi]
    if v == "until":
        d1 = rng.randint(1, 20)
        gap = rng.randint(2, min(10, length - d1))
        d2 = d1 + gap
        place = rng.choice(("Jerash", "Petra", "the Dead Sea", "Aqaba", "Wadi Rum", "the zoo"))
        prompt = (f"Today is {d1} {month}. {name}'s class trip to {place} is on {d2} {month}. How many days from today until the trip?"
                  if mode == "transfer" else f"How many days is it from {d1} {month} to {d2} {month}?")
        return dict(family=f"CAL:U:{mi}:{d1}:{d2}", prompt=prompt, answer=gap,
                    misconceptions=_nm(gap, (gap + 1, "CAL_COUNT_START")),
                    visual={"type": "calendar", "month": month, "days": length, "start": rng.randrange(7), "marks": [d1, d2]},
                    hints=("Find both dates on the calendar.", f"Start on {d1} and count the jumps to the next days: {d1 + 1} is 1 day.",
                           f"Or subtract: {d2} − {d1}."),
                    solution=(f"From {d1} to {d2} is {d2} − {d1} = {gap} days.",))
    if v == "weekday":
        s = rng.randrange(7)
        n = rng.randint(2, 20)
        ans = DAYS[(s + n) % 7]
        wrongs = [(DAYS[(s + n - 1) % 7], DAYS[(s + n - 1) % 7], "CAL_COUNT_START"),
                  (DAYS[(s - n) % 7], DAYS[(s - n) % 7], "TIME_WRONG_WAY"),
                  (DAYS[(s + n + 1) % 7], DAYS[(s + n + 1) % 7], None), (DAYS[(s + n + 2) % 7], DAYS[(s + n + 2) % 7], None)]
        prompt = (f"Today is {DAYS[s]}. {name}'s cousins arrive in {n} days. On which day of the week do they arrive?"
                  if mode == "transfer" else f"Today is {DAYS[s]}. What day of the week will it be in {n} days?")
        d = _options(rng, (ans, ans), wrongs)
        return dict(family=f"CAL:W:{s}:{n}", prompt=prompt, **d,
                    hints=("There are 7 days in a week, then the days repeat.",
                           f"Every 7 days it is {DAYS[s]} again." + (f" {n} = {n // 7 * 7} + {n % 7}." if n >= 7 else ""),
                           f"Count on {n % 7} day{'s' if n % 7 != 1 else ''} from {DAYS[s]}, starting with the next day."),
                    solution=(f"{n} days = {n // 7} week{'s' if n // 7 != 1 else ''} and {n % 7} day{'s' if n % 7 != 1 else ''}.",
                              f"{n // 7 * 7} days after {DAYS[s]} is {DAYS[s]} again.",
                              f"{n % 7} more day{'s' if n % 7 != 1 else ''}: {ans}."))
    if v == "month":
        extra = " (in a year that is not a leap year)" if month == "February" else ""
        prompt = (f"{name} wants to read one page every day of {month}{extra}. How many pages will that be?" if mode == "transfer"
                  else f"How many days are there in {month}{extra}?")
        wrong = 30 if length != 30 else 31
        return dict(family=f"CAL:M:{mi}", prompt=prompt, answer=length, misconceptions=_nm(length, (wrong, "CAL_MONTH_DAYS")),
                    hints=("Months have 28, 29, 30 or 31 days.",
                           "30 days: April, June, September and November. February has 28 (29 in a leap year).",
                           "All the other months have 31 days."),
                    solution=(f"{month} has {length} days{extra}.",))
    mi = rng.choice([i for i in range(12) if i != 1])
    month, length = MONTHS[mi]
    nxt = MONTHS[(mi + 1) % 12][0]
    d1 = rng.randint(length - 5, length - 1)
    d2 = rng.randint(1, 6)
    ans = length - d1 + d2
    wrong = (31 if length == 30 else 30) - d1 + d2
    prompt = (f"{name} starts a project on {d1} {month} and finishes on {d2} {nxt}. How many days after the start is that?"
              if mode == "transfer" else f"How many days is it from {d1} {month} to {d2} {nxt}?")
    return dict(family=f"CAL:X:{mi}:{d1}:{d2}", prompt=prompt, answer=ans,
                misconceptions=_nm(ans, (wrong, "CAL_MONTH_DAYS"), (ans + 1, "CAL_COUNT_START")),
                hints=(f"How many days does {month} have?", f"{month} has {length} days: from {d1} to {length} {month} is {length - d1} days.",
                       f"Then add {d2} more days into {nxt}."),
                solution=(f"{month} has {length} days.", f"{d1} to {length} {month}: {length - d1} days.",
                          f"Then {d2} days into {nxt}: {length - d1} + {d2} = {ans} days."))


DURATION_EVENTS = ("A lesson", "A bus journey from Amman to Jerash", "Baking a tray of bread", "A football match",
                   "A visit to the museum", "A swimming class", "A car trip to the Dead Sea")


def _time_duration(item_id, mode, rng):
    h = rng.choice((7, 8, 9, 10, 1, 2, 3, 4))
    m = rng.randrange(0, 60, 5)
    d = rng.randrange(15, 120, 5)
    t0 = h * 60 + m
    t1 = t0 + d
    h1, m1 = _h12(t1), t1 % 60
    event = rng.choice(DURATION_EVENTS)
    if rng.random() < 0.6:
        base100 = (h1 * 100 + m1) - (h * 100 + m) if h1 > h else None
        prompt = (f"{event} starts at {_clock_text(h, m)} and ends at {_clock_text(h1, m1)}. How many minutes does it last?"
                  if mode == "transfer" else f"How many minutes are there from {_clock_text(h, m)} to {_clock_text(h1, m1)}?")
        to_next = 60 - m if m else 60
        return dict(family=f"TD:N:{h}:{m}:{d}", prompt=prompt, answer=d,
                    misconceptions=_nm(d, (base100, "TIME_BASE_100")),
                    visual={"type": "clock", "times": [[h, m], [h1, m1]], "labels": ["Start", "End"]},
                    hints=("There are 60 minutes in an hour, not 100.",
                           f"Count on from {_clock_text(h, m)} to the next o'clock: {to_next} minutes.",
                           "Then count on from there to the end time and add the pieces."),
                    solution=(f"From {_clock_text(h, m)} to {_clock_text(h1, m1)}:",
                              f"count on in hours and minutes, remembering 1 hour = 60 minutes.",
                              f"The total is {d} minutes."))
    carry = (m + d % 60) >= 60
    no_carry = _clock_text(_h12((h + d // 60) * 60), (m + d) % 60) if carry else None
    wrongs = [(no_carry, no_carry, "TIME_NO_CARRY"),
              (_clock_text(_h12(t1 + 10), (t1 + 10) % 60), _clock_text(_h12(t1 + 10), (t1 + 10) % 60), None),
              (_clock_text(_h12(t1 - 10), (t1 - 10) % 60), _clock_text(_h12(t1 - 10), (t1 - 10) % 60), None),
              (_clock_text(_h12(t1 + 60), m1), _clock_text(_h12(t1 + 60), m1), None)]
    end = _clock_text(h1, m1)
    prompt = (f"{event} starts at {_clock_text(h, m)} and lasts {d} minutes. What time does it end?" if mode == "transfer"
              else f"Start at {_clock_text(h, m)}. What time is it {d} minutes later?")
    dd = _options(rng, (end, end), wrongs)
    return dict(family=f"TD:C:{h}:{m}:{d}", prompt=prompt, **dd,
                visual={"type": "clock", "times": [[h, m]], "labels": ["Start"]},
                hints=("There are 60 minutes in an hour.", f"{d} minutes = {d // 60} hour{'s' if d // 60 != 1 else ''} and {d % 60} minutes.",
                       "Add the hours, then add the minutes. If the minutes pass 60, move on one more hour."),
                solution=(f"{d} minutes = {d // 60} h {d % 60} min.", f"{_clock_text(h, m)} + {d // 60} h {d % 60} min = {end}."))


def _time_units(item_id, mode, rng):
    v = rng.choice(("h_min", "hm_min", "min_h", "min_s", "wk_d", "d_h", "yr_mo"))
    name = rng.choice(NAMES)
    if v == "h_min":
        n = rng.randint(2, 9)
        ans = 60 * n
        prompt = (f"A long car journey to Aqaba takes {n} hours. How many minutes is that?" if mode == "transfer"
                  else f"How many minutes are there in {n} hours?")
        mis = _nm(ans, (100 * n, "TIME_BASE_100"))
        hints = ("1 hour = 60 minutes.", f"Count in 60s, {n} times.", f"{n} × 60.")
        sol = (f"{n} × 60 = {ans} minutes.",)
        fam = f"TU:{v}:{n}"
    elif v == "hm_min":
        n, m = rng.randint(1, 5), rng.randrange(5, 60, 5)
        ans = 60 * n + m
        prompt = (f"{name}'s train ride takes {n} hour{'s' if n > 1 else ''} and {m} minutes. How many minutes is that altogether?"
                  if mode == "transfer" else f"How many minutes are there in {n} hour{'s' if n > 1 else ''} and {m} minutes?")
        mis = _nm(ans, (100 * n + m, "TIME_BASE_100"), (n + m, "MIXED_UNIT_IGNORED"))
        hints = ("1 hour = 60 minutes.", f"Change the hours first: {n} × 60.", f"Then add the {m} minutes.")
        sol = (f"{n} × 60 = {60 * n} minutes.", f"{60 * n} + {m} = {ans} minutes.")
        fam = f"TU:{v}:{n}:{m}"
    elif v == "min_h":
        n = rng.randint(2, 10)
        value = 60 * n
        ans = n
        prompt = (f"A cooking competition lasts {value} minutes. How many hours is that?" if mode == "transfer"
                  else f"How many hours are there in {value} minutes?")
        mis = _nm(ans, (F(value, 100), "TIME_BASE_100"), (value * 60, "CONVERT_DIRECTION"))
        hints = ("1 hour = 60 minutes.", "Minutes to hours: divide by 60.", f"{value} ÷ 60.")
        sol = (f"{value} ÷ 60 = {n} hours.",)
        fam = f"TU:{v}:{n}"
    elif v == "min_s":
        n = rng.randint(2, 10)
        ans = 60 * n
        prompt = (f"{name} holds a plank exercise for {n} minutes. How many seconds is that?" if mode == "transfer"
                  else f"How many seconds are there in {n} minutes?")
        mis = _nm(ans, (100 * n, "TIME_BASE_100"))
        hints = ("1 minute = 60 seconds.", f"Count in 60s, {n} times.", f"{n} × 60.")
        sol = (f"{n} × 60 = {ans} seconds.",)
        fam = f"TU:{v}:{n}"
    elif v == "wk_d":
        n = rng.randint(2, 9)
        ans = 7 * n
        prompt = (f"The summer reading club lasts {n} weeks. How many days is that?" if mode == "transfer"
                  else f"How many days are there in {n} weeks?")
        mis = _nm(ans, (7 + n, "MUL_ADDED"), (5 * n, "TIME_FACTOR"))
        hints = ("1 week = 7 days (including the weekend).", f"Count in 7s, {n} times.", f"{n} × 7.")
        sol = (f"{n} × 7 = {ans} days.",)
        fam = f"TU:{v}:{n}"
    elif v == "d_h":
        n = rng.randint(2, 6)
        ans = 24 * n
        prompt = (f"A family camping trip in Wadi Rum lasts {n} days. How many hours is that?" if mode == "transfer"
                  else f"How many hours are there in {n} days?")
        mis = _nm(ans, (12 * n, "TIME_FACTOR"), (24 + n, "MUL_ADDED"))
        hints = ("1 day = 24 hours (day and night together).", f"{n} lots of 24.", f"{n} × 24 = {n} × 20 + {n} × 4.")
        sol = (f"{n} × 24 = {ans} hours.",)
        fam = f"TU:{v}:{n}"
    else:
        n = rng.randint(2, 9)
        ans = 12 * n
        prompt = (f"{name}'s little brother is {n} years old. How many months old is he (in whole years)?" if mode == "transfer"
                  else f"How many months are there in {n} years?")
        mis = _nm(ans, (12 + n, "MUL_ADDED"), (10 * n, "TIME_BASE_100"))
        hints = ("1 year = 12 months.", f"Count in 12s, {n} times.", f"{n} × 12.")
        sol = (f"{n} × 12 = {ans} months.",)
        fam = f"TU:{v}:{n}"
    return dict(family=fam, prompt=prompt, answer=ans, misconceptions=mis, hints=hints, solution=sol)


def _time_24h(item_id, mode, rng):
    m = rng.randrange(0, 60, 5)
    name = rng.choice(NAMES)
    if rng.random() < 0.5:
        h12 = rng.randint(1, 11)
        pm = rng.random() < 0.6
        h24 = h12 + 12 if pm else h12
        ans = h24 * 100 + m
        tag = "pm" if pm else "am"
        ex = "for example, 7:05 am is typed 0705"
        prompt = (f"{name}'s flight leaves at {h12}:{m:02d} {tag}. Write this as a 24-hour time. Type the four digits "
                  f"without the colon ({ex})." if mode == "transfer" else
                  f"Write {h12}:{m:02d} {tag} as a 24-hour time. Type the four digits without the colon ({ex}).")
        if pm:
            mis = _nm(ans, (h12 * 100 + m, "H24_NO_ADD12"), ((h12 + 10) * 100 + m, "H24_ADD10"))
        else:
            mis = _nm(ans, ((h12 + 12) * 100 + m, "H24_AM_PM"))
        return dict(family=f"H24:A:{h12}:{m}:{tag}", prompt=prompt, answer=ans, display=f"{h24:02d}{m:02d}", misconceptions=mis,
                    hints=("The 24-hour clock counts the hours from midnight all the way to 24.",
                           "Morning (am) hours stay the same. Afternoon and evening (pm) hours: add 12.",
                           f"{h12} + 12 = {h12 + 12}." if pm else f"Morning: the hour stays {h12:02d}."),
                    solution=((f"{h12}:{m:02d} pm is after midday, so add 12 to the hour: {h12} + 12 = {h24}." if pm
                               else f"{h12}:{m:02d} am is in the morning, so the hour stays {h24:02d}."),
                              f"24-hour time: {h24:02d}:{m:02d}, typed {h24:02d}{m:02d}."))
    h24 = rng.choice([x for x in range(1, 24) if x != 12])
    pm = h24 > 12
    h12 = h24 - 12 if pm else h24
    tag, other = ("pm", "am") if pm else ("am", "pm")
    correct = f"{h12}:{m:02d} {tag}"
    wrongs = [(f"{h12}:{m:02d} {other}", f"{h12}:{m:02d} {other}", "H24_AM_PM"),
              (f"{h24 - 10}:{m:02d} {tag}" if pm and h24 - 10 != h12 else None, f"{h24 - 10}:{m:02d} {tag}", "H24_SUB10"),
              (f"{h12 % 12 + 1}:{m:02d} {tag}", f"{h12 % 12 + 1}:{m:02d} {tag}", None),
              (f"{(h12 - 2) % 12 + 1}:{m:02d} {tag}", f"{(h12 - 2) % 12 + 1}:{m:02d} {tag}", None)]
    prompt = (f"The timetable says the bus to Irbid leaves at {h24:02d}:{m:02d}. What is that in 12-hour time?"
              if mode == "transfer" else f"Which 12-hour time is the same as {h24:02d}:{m:02d}?")
    d = _options(rng, (correct, correct), wrongs)
    return dict(family=f"H24:B:{h24}:{m}", prompt=prompt, **d,
                hints=("In 24-hour time, hours 00 to 11 are am (morning) and 12 to 23 are pm.",
                       "If the hour is more than 12, subtract 12 and use pm.",
                       f"{h24} − 12 = {h24 - 12}." if pm else f"{h24:02d} is less than 12, so it is am."),
                solution=((f"{h24} is more than 12, so it is pm: {h24} − 12 = {h12}." if pm
                           else f"{h24:02d} is less than 12, so it is am."), f"The time is {correct}."))


# ======================================================================
# GEOMETRY
# ======================================================================
SIDES = {"triangle": 3, "square": 4, "rectangle": 4, "pentagon": 5, "hexagon": 6}
SHAPE_TIPS = {"circle": "A circle is perfectly round and has no corners.", "triangle": "A triangle has 3 straight sides.",
              "square": "A square has 4 equal sides and 4 square corners.",
              "rectangle": "A rectangle has 4 square corners; its opposite sides are equal.",
              "pentagon": "A pentagon has 5 straight sides.", "hexagon": "A hexagon has 6 straight sides."}


def _shape_2d(item_id, mode, rng):
    shape = rng.choice(("circle", "triangle", "square", "rectangle", "pentagon", "hexagon"))
    rot = rng.choice((0, 15, 30, 45, 60, 90, 180, 200))
    size = rng.choice((1, 2, 3))
    kind = rng.choice(("eq", "right", "tall")) if shape == "triangle" else "eq"
    aspect = rng.choice((1.6, 2.0, 0.5)) if shape == "rectangle" else 2.0
    vis = {"type": "shape2d", "shape": shape, "rot": rot, "size": size, "kind": kind, "aspect": aspect}
    base = f"{shape}:{kind}:{aspect}:{rot}:{size}"
    if shape != "circle" and rng.random() < 0.4:
        n = SIDES[shape]
        what = rng.choice(("sides", "corners (vertices)"))
        prompt = (f"A floor tile has this shape. How many {what} does it have?" if mode == "transfer"
                  else f"How many {what} does this shape have?")
        return dict(family=f"S2:N:{what[:4]}:{base}", prompt=prompt, answer=n, visual=vis,
                    misconceptions=_nm(n, (n + 1, "SIDES_MISCOUNT"), (n - 1, "SIDES_MISCOUNT")),
                    hints=("Put your finger on one corner and go round the shape.", "Count each " + what.split()[0][:-1]
                           + " once, and stop when you get back to where you started.", "A shape has the same number of sides as corners."),
                    solution=(f"This shape is a {shape}.", f"It has {n} sides and {n} corners."))
    names = ["circle", "triangle", "square", "rectangle", "pentagon", "hexagon"]
    coded = {"pentagon": ("hexagon", "SIDES_MISCOUNT"), "hexagon": ("pentagon", "SIDES_MISCOUNT"),
             "rectangle": ("square", "SQUARE_RECT")}
    wrongs = []
    if shape in coded:
        wrongs.append((coded[shape][0], coded[shape][0], coded[shape][1]))
    pool = [s for s in names if s != shape and not (shape == "square" and s == "rectangle")]
    rng.shuffle(pool)
    wrongs += [(s, s, None) for s in pool]
    prompt = (f"A road sign has this shape. What is the name of the shape?" if mode == "transfer"
              else "What is the name of this shape?")
    d = _options(rng, (shape, shape), wrongs)
    return dict(family=f"S2:C:{base}", prompt=prompt, visual=vis, **d,
                hints=("Count the straight sides. Are there any corners?", "Turning a shape does not change its name.",
                       SHAPE_TIPS[shape] if shape in ("circle",) else
                       f"It has {SIDES[shape]} sides." + (" Are all the sides the same length?" if SIDES[shape] == 4 else "")),
                solution=(SHAPE_TIPS[shape], f"So the shape is a {shape}."))


POS_ITEMS = ("apple", "ball", "book", "cup", "drum", "kite", "star", "boat", "hat", "bell", "clock", "plant")
TURNS = (("quarter turn clockwise", 1), ("quarter turn anticlockwise", -1), ("half turn", 2),
         ("three-quarter turn clockwise", 3))
COMPASS = ("north", "east", "south", "west")


def _position(item_id, mode, rng):
    name = rng.choice(NAMES)
    v = rng.choice(("lr", "lr", "ab", "turn"))
    if v == "lr":
        row = rng.sample(POS_ITEMS, 5)
        i = rng.randint(1, 3)
        left = rng.random() < 0.5
        ans, other = (row[i - 1], row[i + 1]) if left else (row[i + 1], row[i - 1])
        far = row[i - 2] if left and i >= 2 else row[(i + 2) % 5]
        side = "left" if left else "right"
        prompt = (f"{name} is tidying the shelf. What is just to the {side} of the {row[i]}, as you look at the picture?"
                  if mode == "transfer" else f"What is just to the {side} of the {row[i]}, as you look at the picture?")
        d = _options(rng, (ans, ans), [(other, other, "LEFT_RIGHT_SWAP"), (row[i], row[i], None), (far, far, None)])
        return dict(family=f"POS:LR:{'-'.join(row)}:{i}:{side}", prompt=prompt, visual={"type": "position_row", "rows": [row]}, **d,
                    hints=(f"Find the {row[i]} first.", "Your left hand is on the side where you start reading."
                           if left else "Your right hand is on the side where a line of writing ends.",
                           f"Look at the object right next to the {row[i]} on that side."),
                    solution=(f"The {row[i]} is in the middle of the shelf.", f"Just to the {side} of it is the {ans}."))
    if v == "ab":
        items = rng.sample(POS_ITEMS, 9)
        rows = [items[0:3], items[3:6], items[6:9]]
        j = rng.randrange(3)
        up = rng.random() < 0.5
        target = rows[1][j]
        ans, other = (rows[0][j], rows[2][j]) if up else (rows[2][j], rows[0][j])
        word = "above" if up else "below"
        prompt = (f"{name} keeps toys on three shelves. What is on the shelf just {word} the {target}?" if mode == "transfer"
                  else f"What is just {word} the {target}?")
        d = _options(rng, (ans, ans), [(other, other, "ABOVE_BELOW_SWAP"), (rows[1][(j + 1) % 3], rows[1][(j + 1) % 3], None)])
        return dict(family=f"POS:AB:{'-'.join(items)}:{j}:{word}", prompt=prompt, visual={"type": "position_row", "rows": rows}, **d,
                    hints=(f"Find the {target} on the middle shelf.", "Above means higher up; below means lower down.",
                           f"Look straight {'up' if up else 'down'} from the {target}."),
                    solution=(f"The {target} is on the middle shelf.", f"Just {word} it is the {ans}."))
    f = rng.randrange(4)
    turn, q = rng.choice(TURNS)
    ans = COMPASS[(f + q) % 4]
    wrong_dir = COMPASS[(f - q) % 4]
    wrong_size = COMPASS[(f + (2 if abs(q) == 1 else 1)) % 4]
    prompt = (f"{name} stands in the playground facing {COMPASS[f]}. {name} makes a {turn}. Which way is {name} facing now?"
              if mode == "transfer" else f"You are facing {COMPASS[f]}. You make a {turn}. Which way are you facing now?")
    wrongs = [(wrong_dir, wrong_dir.capitalize(), "TURN_DIRECTION"), (wrong_size, wrong_size.capitalize(), "TURN_SIZE")]
    wrongs += [(c, c.capitalize(), None) for c in COMPASS]
    d = _options(rng, (ans, ans.capitalize()), wrongs)
    return dict(family=f"POS:T:{f}:{q}", prompt=prompt, visual={"type": "compass", "facing": COMPASS[f]}, **d,
                hints=("Clockwise means the way a clock's hands move: north, east, south, west.",
                       "A quarter turn moves one direction round; a half turn moves two; three quarters moves three.",
                       f"Start at {COMPASS[f]} and step round the compass."),
                solution=(f"Start facing {COMPASS[f]}.", f"A {turn} brings you to {ans}."))


SOLID_LABEL = {"cube": "cube", "cuboid": "cuboid", "cylinder": "cylinder", "cone": "cone", "sphere": "sphere",
               "pyramid": "square-based pyramid", "prism": "triangular prism"}
SOLID_FEV = {"cube": (6, 12, 8), "cuboid": (6, 12, 8), "pyramid": (5, 8, 5), "prism": (5, 9, 6)}
FLAT_NAME = {"cube": "square", "cuboid": "rectangle", "cylinder": "circle", "cone": "triangle", "sphere": "circle",
             "pyramid": "triangle", "prism": "triangle"}
SOLID_OBJECTS = {"cube": ("a dice", "a sugar cube", "a toy building block"),
                 "cuboid": ("a cereal box", "a brick", "a shoe box"),
                 "cylinder": ("a tin of tomatoes", "a drum", "a glue stick"),
                 "cone": ("an ice-cream cone", "a party hat", "a traffic cone"),
                 "sphere": ("a football", "an orange", "a marble"),
                 "pyramid": ("the Great Pyramid of Giza", "a tent with a square floor and a point at the top",
                             "a paperweight with a square base and a point"),
                 "prism": ("a tent with triangle-shaped ends", "a door wedge", "a ridge of a roof with triangle ends")}
SOLID_FACTS = {"cube": "A cube has 6 square faces, all the same size.",
               "cuboid": "A cuboid has 6 rectangle faces; it is like a stretched cube.",
               "cylinder": "A cylinder has 2 flat circle faces and one curved surface.",
               "cone": "A cone has 1 flat circle face, a curved surface and a point (apex).",
               "sphere": "A sphere is perfectly round like a ball, with one curved surface.",
               "pyramid": "A square-based pyramid has a square base and 4 triangle faces meeting at a point.",
               "prism": "A triangular prism has 2 triangle ends joined by 3 rectangle faces."}


def _shape_3d(item_id, mode, rng):
    shape = rng.choice(tuple(SOLID_LABEL))
    size = rng.choice((1, 2, 3))
    v = rng.choice(("pic", "pic", "obj", "count")) if shape in SOLID_FEV else rng.choice(("pic", "obj"))
    if mode == "transfer" and v == "pic":
        v = "obj"
    vis = {"type": "solid3d", "shape": shape, "size": size}
    if v == "count":
        idx = rng.randrange(3)
        what = ("faces", "edges", "vertices (corners)")[idx]
        ans = SOLID_FEV[shape][idx]
        others = [SOLID_FEV[shape][j] for j in range(3) if j != idx]
        visible = {"cube": (3, 9, 7), "cuboid": (3, 9, 7), "pyramid": (4, None, None)}.get(shape, (None, None, None))[idx]
        prompt = f"How many {what} does a {SOLID_LABEL[shape]} have?"
        return dict(family=f"S3:N:{shape}:{idx}:{size}", prompt=prompt, answer=ans, visual=vis,
                    misconceptions=_nm(ans, (visible, "VISIBLE_FACES_ONLY"), (others[0], "FEV_MIX"), (others[1], "FEV_MIX")),
                    hints=("Faces are flat surfaces, edges are where two faces meet, vertices are corners.",
                           "Remember the parts you cannot see at the back and underneath (the dashed lines).",
                           SOLID_FACTS[shape]),
                    solution=(SOLID_FACTS[shape], f"A {SOLID_LABEL[shape]} has {SOLID_FEV[shape][0]} faces, "
                                                  f"{SOLID_FEV[shape][1]} edges and {SOLID_FEV[shape][2]} vertices."))
    coded = {"cuboid": ("cube", "CUBE_CUBOID"), "pyramid": ("prism", "PYRAMID_PRISM"), "prism": ("pyramid", "PYRAMID_PRISM")}
    flat = FLAT_NAME[shape]
    wrongs = [(flat, flat, "SHAPE_2D_FOR_3D")]
    if shape in coded:
        wrongs.append((coded[shape][0], SOLID_LABEL[coded[shape][0]], coded[shape][1]))
    pool = [s for s in SOLID_LABEL if s != shape and not (shape == "cube" and s == "cuboid")]
    rng.shuffle(pool)
    wrongs += [(s, SOLID_LABEL[s], None) for s in pool]
    if v == "obj":
        obj = rng.choice(SOLID_OBJECTS[shape])
        prompt = f"Which solid shape is {obj} shaped like?"
        fam = f"S3:O:{shape}:{obj}"
        vis = None
    else:
        prompt = "What is the name of this solid shape?"
        fam = f"S3:P:{shape}:{size}"
    d = _options(rng, (shape, SOLID_LABEL[shape]), wrongs)
    return dict(family=fam, prompt=prompt, visual=vis, **d,
                hints=("Solid (3D) shapes have special names: a flat drawing of a face is not the name of the solid.",
                       "Look at the faces: are they flat or curved? Squares, rectangles, triangles or circles?",
                       SOLID_FACTS[shape]),
                solution=(SOLID_FACTS[shape], f"So it is a {SOLID_LABEL[shape]}."))


# shape -> {line: (is_symmetry_line, code if a child says the opposite)}
SYM_TABLE = {
    "square": {"vertical": True, "horizontal": True, "diagonal": True},
    "rectangle": {"vertical": True, "horizontal": True, "diagonal": False},
    "isosceles": {"vertical": True, "horizontal": False},
    "equilateral": {"vertical": True, "horizontal": False},
    "kite": {"vertical": True, "horizontal": False},
    "hexagon": {"vertical": True, "horizontal": True, "diagonal": True},
    "parallelogram": {"vertical": False, "horizontal": False, "diagonal": False},
    "trapezium": {"vertical": True, "horizontal": False},
    "circle": {"vertical": True, "horizontal": True, "diagonal": True, "off": False},
}
SYM_COUNT = {"square": 4, "rectangle": 2, "isosceles": 1, "equilateral": 3, "kite": 1, "hexagon": 6, "pentagon": 5,
             "parallelogram": 0, "trapezium": 1}
SYM_NAMES = {"isosceles": "triangle", "equilateral": "triangle with three equal sides", "hexagon": "regular hexagon",
             "pentagon": "regular pentagon", "trapezium": "trapezium"}


def _symmetry(item_id, mode, rng):
    name = rng.choice(NAMES)
    if rng.random() < 0.3:
        shape = rng.choice(tuple(SYM_COUNT))
        ans = SYM_COUNT[shape]
        wrong = {"square": (2, "SYM_MISSED_LINES"), "rectangle": (4, "RECT_DIAGONAL_SYM"), "hexagon": (3, "SYM_MISSED_LINES"),
                 "equilateral": (1, "SYM_MISSED_LINES"), "pentagon": (1, "SYM_MISSED_LINES"),
                 "parallelogram": (2, "SYM_NOT_MIRROR")}.get(shape, (None, None))
        label = SYM_NAMES.get(shape, shape)
        prompt = (f"{name} cuts out this {label} and folds it in half in every way that makes the halves match. "
                  f"How many different fold lines are there?" if mode == "transfer"
                  else f"How many lines of symmetry does this {label} have?")
        return dict(family=f"SYM:N:{shape}", prompt=prompt, answer=ans, visual={"type": "symmetry_shape", "shape": shape},
                    misconceptions=_nm(ans, wrong) if wrong[0] is not None else (),
                    hints=("A line of symmetry is a fold line where both halves match exactly.",
                           "Try vertical, horizontal and slanting (diagonal) lines.",
                           "For a regular shape, try lines through corners and through the middles of sides."),
                    solution=(f"Testing every fold line, this {label} has {ans} line{'s' if ans != 1 else ''} of symmetry.",))
    shape = rng.choice(tuple(SYM_TABLE))
    line = rng.choice(tuple(SYM_TABLE[shape]))
    truth = SYM_TABLE[shape][line]
    label = SYM_NAMES.get(shape, shape)
    if truth:
        wrong_code = "SYM_TILTED_LINE" if line == "diagonal" else None
    else:
        wrong_code = "RECT_DIAGONAL_SYM" if (shape == "rectangle" and line == "diagonal") else "SYM_NOT_MIRROR"
    yes, no = ("yes", "Yes, it is a line of symmetry"), ("no", "No, it is not a line of symmetry")
    correct, wrong = (yes, no) if truth else (no, yes)
    prompt = (f"{name} folds a paper {label} along the dashed line. Will the two halves match exactly?" if mode == "transfer"
              else f"Is the dashed line a line of symmetry of this {label}?")
    d = _options(rng, correct, [(wrong[0], wrong[1], wrong_code)])
    if mode == "transfer":
        d["choices"] = tuple((v, "Yes, they match exactly" if v == "yes" else "No, they do not match") for v, _ in d["choices"])
    return dict(family=f"SYM:L:{shape}:{line}", prompt=prompt, visual={"type": "symmetry_shape", "shape": shape, "line": line}, **d,
                hints=("Imagine folding the shape along the dashed line.",
                       "Each corner must land exactly on another corner of the shape.",
                       "Two equal halves are not enough: one half must be the mirror image of the other."),
                solution=((f"Folding along the line, every corner lands on a matching corner: it is a line of symmetry."
                           if truth else "Folding along the line, the halves do not land exactly on each other: "
                                         "it is not a line of symmetry."),))


def _angle_type(item_id, mode, rng):
    cat = rng.choice(("acute", "right", "obtuse"))
    deg = rng.randrange(15, 80, 5) if cat == "acute" else 90 if cat == "right" else rng.randrange(105, 170, 5)
    rot = rng.randrange(0, 360, 30)
    v = rng.choice(("pic", "pic", "text"))
    vis = {"type": "angle", "deg": deg, "rot": rot}
    if mode == "transfer" and v != "text":
        thing = rng.choice(("A door opens away from the wall", "A laptop screen is opened", "A pair of scissors is opened",
                            "A folding ruler is bent"))
        prompt = f"{thing}, making the angle shown. What type of angle is it?"
        fam = f"AT:TP:{deg}:{rot}:{thing[:6]}"
    elif mode == "transfer":
        hh = rng.choice((1, 2, 3, 4, 5, 7, 8, 9, 10, 11))
        deg = min(hh, 12 - hh) * 30
        cat = "acute" if deg < 90 else "right" if deg == 90 else "obtuse"
        prompt = f"At {hh} o'clock, what type of angle do the two hands of a clock make?"
        vis = {"type": "clock", "times": [[hh, 0]]}
        fam = f"AT:T:{hh}"
    elif v == "text":
        prompt = f"An angle measures {deg}°. What type of angle is it?"
        vis = None
        fam = f"AT:X:{deg}"
    else:
        prompt = "What type of angle is this?"
        fam = f"AT:P:{deg}:{rot}"
    labels = {"acute": "Acute (less than a right angle)", "right": "Right angle (exactly 90°)",
              "obtuse": "Obtuse (between 90° and 180°)", "straight": "Straight (exactly 180°)"}
    swap = {"acute": "obtuse", "obtuse": "acute"}
    wrongs = []
    if cat in swap:
        wrongs.append((swap[cat], labels[swap[cat]], "ACUTE_OBTUSE_SWAP"))
        wrongs.append(("right", labels["right"], "ANGLE_COMPARE_RIGHT"))
    else:
        wrongs += [("acute", labels["acute"], "ANGLE_COMPARE_RIGHT"), ("obtuse", labels["obtuse"], "ANGLE_COMPARE_RIGHT")]
    wrongs.append(("straight", labels["straight"], None))
    d = _options(rng, (cat, labels[cat]), wrongs)
    return dict(family=fam, prompt=prompt, visual=vis, **d,
                hints=("Compare the angle with the square corner of a piece of paper (a right angle, 90°).",
                       "Smaller than the paper corner: acute. Exactly the corner: right. Bigger, but less than a straight line: obtuse.",
                       f"The angle is {deg}°." if v != "text" else "90° is a right angle; 180° is a straight line."),
                solution=(f"The angle is {deg}°.", f"{deg}° is " + ("less than 90°, so it is acute." if cat == "acute" else
                                                                    "exactly 90°, so it is a right angle." if cat == "right"
                                                                    else "between 90° and 180°, so it is obtuse.")))


def _seg(cx, cy, ang, length):
    dx, dy = cos(radians(ang)) * length / 2, -sin(radians(ang)) * length / 2
    return [round(cx - dx, 2), round(cy - dy, 2), round(cx + dx, 2), round(cy + dy, 2)]


LINE_CONTEXTS = (("the two rails of a straight railway track", "parallel"), ("two edges that meet at the corner of a page", "perpendicular"),
                 ("the hands of a clock at 3 o'clock", "perpendicular"), ("the hands of a clock at 2 o'clock", "neither"),
                 ("the top and bottom edges of a door", "parallel"), ("a flagpole and the flat ground it stands in", "perpendicular"),
                 ("the two long edges of a ruler", "parallel"), ("the two lines of the letter V", "neither"),
                 ("two lines on a page of lined paper", "parallel"), ("the hands of a clock at 9 o'clock", "perpendicular"),
                 ("the hands of a clock at 5 o'clock", "neither"), ("the two lines of the letter L", "perpendicular"))


def _lines_pp(item_id, mode, rng):
    labels = {"parallel": "Parallel", "perpendicular": "Perpendicular", "neither": "Neither"}
    if mode == "transfer" and rng.random() < 0.5:
        ctx, kind = rng.choice(LINE_CONTEXTS)
        prompt = f"Think about {ctx}. Are these lines parallel, perpendicular or neither?"
        wrongs = [(k, labels[k], None) for k in labels if k != kind]
        d = _options(rng, (kind, labels[kind]), wrongs)
        return dict(family=f"LP:X:{ctx}", prompt=prompt, **d,
                    hints=("Parallel lines never meet and stay the same distance apart.",
                           "Perpendicular lines meet at a right angle (a square corner).", f"Picture {ctx}."),
                    solution=(f"{ctx[0].upper() + ctx[1:]}: {labels[kind].lower()}.",))
    kind = rng.choice(("parallel", "perpendicular", "neither"))
    theta = rng.randrange(0, 180, 15)
    tilted = theta % 90 != 0
    arrangement = rng.choice(("cross", "touch", "apart"))
    if kind == "parallel":
        off = rng.choice((30, 40, 50))
        nx, ny = sin(radians(theta)) * off, cos(radians(theta)) * off
        lines = [_seg(120 - nx, 120 - ny, theta, 150), _seg(120 + nx, 120 + ny, theta, rng.choice((110, 150)))]
        arrangement = "apart"
        phi = 0
    else:
        phi = 90 if kind == "perpendicular" else rng.choice((30, 45, 60, 120, 135, 150))
        l1 = _seg(120, 120, theta, 170)
        if arrangement == "cross":
            l2 = _seg(120, 120, theta + phi, 150)
        else:
            # second line starts on (touch) or near (apart) the first line
            sx, sy = 120 + cos(radians(theta)) * 30, 120 - sin(radians(theta)) * 30
            gap = 0 if arrangement == "touch" else 26
            sx += cos(radians(theta + phi)) * gap
            sy -= sin(radians(theta + phi)) * gap
            l2 = [round(sx, 2), round(sy, 2), round(sx + cos(radians(theta + phi)) * 80, 2),
                  round(sy - sin(radians(theta + phi)) * 80, 2)]
        lines = [l1, l2]
    wrongs = []
    if kind == "neither":
        wrongs.append(("perpendicular", labels["perpendicular"], "PERP_ANY_CROSS" if arrangement != "apart" else None))
        wrongs.append(("parallel", labels["parallel"], "PARALLEL_NOT_TOUCHING" if arrangement == "apart" else None))
    elif kind == "perpendicular":
        wrongs.append(("neither", labels["neither"], "PERP_TILTED" if tilted else None))
        wrongs.append(("parallel", labels["parallel"], None))
    else:
        wrongs.append(("neither", labels["neither"], "PARALLEL_TILTED" if tilted else None))
        wrongs.append(("perpendicular", labels["perpendicular"], None))
    prompt = ("This map shows two straight streets in a new part of town. Are the streets parallel, perpendicular or neither?"
              if mode == "transfer" else "Are these two lines parallel, perpendicular or neither?")
    d = _options(rng, (kind, labels[kind]), wrongs)
    return dict(family=f"LP:{kind}:{theta}:{phi}:{arrangement}", prompt=prompt, visual={"type": "line_pair", "lines": lines}, **d,
                hints=("Parallel lines go in exactly the same direction and never meet.",
                       "Perpendicular lines meet (or would meet) at a right angle. Use the corner of a page to check.",
                       "Turning the page does not change the answer: slanted lines can still be parallel or perpendicular."),
                solution=({"parallel": "The lines go in the same direction and would never meet: they are parallel.",
                           "perpendicular": "The lines meet at a right angle: they are perpendicular.",
                           "neither": "The lines are not in the same direction and do not make a right angle: neither."}[kind],))


def _angle_measure(item_id, mode, rng):
    deg = rng.randrange(10, 175, 5)
    flip = rng.random() < 0.5
    prompt = ("A carpenter checks the angle between two pieces of wood with a protractor. How many degrees is the angle?"
              if mode == "transfer" else "Use the protractor to measure the angle. How many degrees is it?")
    scale = "inner" if flip else "outer"
    return dict(family=f"AM:{deg}:{int(flip)}", prompt=prompt, answer=deg,
                misconceptions=_nm(deg, (180 - deg, "PROTRACTOR_SCALE")),
                visual={"type": "angle", "deg": deg, "protractor": True, "flip": flip},
                hints=("One arm of the angle lies along the base line of the protractor.",
                       f"Use the scale that has 0 on that arm: here it is the {scale} scale.",
                       "Follow that scale round to the other arm. Is the angle smaller or bigger than a right angle?"),
                solution=(f"The base arm lies on 0 of the {scale} scale.", f"Reading the same scale at the other arm gives {deg}°.",
                          "Check: " + ("less than 90°, so acute." if deg < 90 else "exactly 90°." if deg == 90
                                       else "more than 90°, so obtuse.")))


def _coord_read(item_id, mode, rng):
    while True:
        x, y = rng.randint(1, 9), rng.randint(1, 9)
        if x != y:
            break
    v = rng.choice(("pair", "pair", "one", "which"))
    letter = rng.choice("ABCDEFGHKMPQ")
    ctx = rng.choice(("the fountain", "the slide", "the picnic table", "the gate", "the olive tree"))
    if v == "which":
        others = []
        taken = {(x, y)}
        for cand in [(y, x)] + [(rng.randint(0, 10), rng.randint(0, 10)) for _ in range(12)]:
            if cand not in taken and len(others) < 3:
                taken.add(cand)
                others.append(cand)
        pts = [(x, y)] + others
        letters = rng.sample("ABCDEFGH", len(pts))
        points = [[px, py, lab] for (px, py), lab in zip(pts, letters)]
        prompt = (f"On a map of the park, which letter marks the place at ({x}, {y})?" if mode == "transfer"
                  else f"Which point is at ({x}, {y})?")
        wrongs = [(letters[1], letters[1], "COORD_SWAP")] + [(lab, lab, None) for lab in letters[2:]]
        d = _options(rng, (letters[0], letters[0]), wrongs)
        return dict(family=f"CO:W:{x}:{y}:{'-'.join(f'{a},{b}' for a, b in pts)}", prompt=prompt,
                    visual={"type": "coord_grid", "size": 10, "points": points}, **d,
                    hints=("Coordinates are (across, up).", f"Start at 0. Go {x} along the x-axis first.", f"Then go up {y}."),
                    solution=(f"Go {x} across and {y} up.", f"The point there is {letters[0]}."))
    vis = {"type": "coord_grid", "size": 10, "points": [[x, y, letter]]}
    if v == "one":
        axis = rng.choice(("x", "y"))
        ans, other = (x, y) if axis == "x" else (y, x)
        prompt = (f"On a map of the park, {ctx} is at point {letter}. What is its {axis}-coordinate?" if mode == "transfer"
                  else f"What is the {axis}-coordinate of point {letter}?")
        return dict(family=f"CO:O:{x}:{y}:{axis}", prompt=prompt, answer=ans, visual=vis,
                    misconceptions=_nm(ans, (other, "COORD_SWAP"), (ans + 1, "COORD_OFF_BY_ONE")),
                    hints=("The x-coordinate tells you how far ACROSS; the y-coordinate tells you how far UP.",
                           "Count the lines from 0, not the squares including the start.",
                           f"Look straight {'down' if axis == 'x' else 'left'} from {letter} to the {axis}-axis."),
                    solution=(f"Point {letter} is {x} across and {y} up: ({x}, {y}).", f"Its {axis}-coordinate is {ans}."))
    prompt = (f"On a map of the park, {ctx} is at point {letter}. What are its coordinates?" if mode == "transfer"
              else f"What are the coordinates of point {letter}?")
    pair = lambda a, b: (f"{a},{b}", f"({a}, {b})")  # noqa: E731
    wrongs = [(*pair(y, x), "COORD_SWAP")]
    if x < 10 and y < 10:
        wrongs.append((*pair(x + 1, y + 1), "COORD_OFF_BY_ONE"))
    wrongs += [(*pair(x, y - 1), None), (*pair(x - 1, y), None)]
    d = _options(rng, pair(x, y), wrongs)
    return dict(family=f"CO:P:{x}:{y}", prompt=prompt, visual=vis, **d,
                hints=("Coordinates are written (across, up): x first, then y.", f"How far across is {letter} from 0?",
                       f"{letter} is {x} across. How far up?"),
                solution=(f"{letter} is {x} across and {y} up.", f"So its coordinates are ({x}, {y})."))


def _angle_calc(item_id, mode, rng):
    kind = rng.choice(("line2", "line3", "point", "triangle", "right"))
    name = rng.choice(NAMES)
    if kind == "line2":
        a = rng.randrange(20, 165, 5)
        angles, total, wrong = [a, 180 - a], 180, [(360 - a, "ANGLE_SUM_WRONG"), (90 - a if a < 90 else None, "ANGLE_SUM_WRONG")]
        vk, fact = "line", "Angles on a straight line add up to 180°."
        story = f"A see-saw plank crosses its support and makes an angle of {a}° with it on one side. What is the angle on the other side, in degrees?"
    elif kind == "line3":
        a = rng.randrange(20, 120, 5)
        b = rng.randrange(20, 160 - a, 5)
        angles, total = [a, b, 180 - a - b], 180
        wrong = [(360 - a - b, "ANGLE_SUM_WRONG"), (180 - a, "ANGLE_ONE_ONLY"), (180 - b, "ANGLE_ONE_ONLY")]
        vk, fact = "line", "Angles on a straight line add up to 180°."
        story = f"Three roads meet a straight road at one point. Two of the angles are {a}° and {b}°. What is the third angle, in degrees?"
    elif kind == "point":
        a = rng.randrange(40, 175, 5)
        b = rng.randrange(40, 175, 5)
        while a + b > 300:
            b -= 30
        angles, total = [a, b, 360 - a - b], 360
        wrong = [(180 - a - b if a + b < 180 else None, "ANGLE_SUM_WRONG"), (360 - a, "ANGLE_ONE_ONLY"), (360 - b, "ANGLE_ONE_ONLY")]
        vk, fact = "point", "Angles all the way around a point add up to 360°."
        story = f"A round cake is cut into three slices from the centre. Two slices have angles of {a}° and {b}°. What is the angle of the third slice, in degrees?"
    elif kind == "triangle":
        a = rng.randrange(25, 120, 5)
        b = rng.randrange(25, 155 - a, 5)
        angles, total = [a, b, 180 - a - b], 180
        wrong = [(360 - a - b, "ANGLE_SUM_WRONG"), (180 - a, "ANGLE_ONE_ONLY"), (180 - b, "ANGLE_ONE_ONLY")]
        vk, fact = "triangle", "The three angles inside a triangle add up to 180°."
        story = f"A triangular flower bed has corners of {a}° and {b}°. What is the angle at the third corner, in degrees?"
    else:
        a = rng.randrange(10, 85, 5)
        angles, total, wrong = [a, 90 - a], 90, [(180 - a, "ANGLE_SUM_WRONG")]
        vk, fact = "right", "The two parts of a right angle add up to 90°."
        story = (f"A ladder leans against a wall that stands at a right angle to the floor. The ladder makes {a}° with the wall. "
                 f"What angle, in degrees, does it make with the floor?")
    unknown = len(angles) - 1 if kind in ("line2", "right") or mode == "transfer" else rng.randrange(len(angles))
    ans = angles[unknown]
    if len(angles) == 3:
        known = [x for i, x in enumerate(angles) if i != unknown]
        other_total = 360 if total == 180 else 180
        wrong = [(other_total - sum(known) if other_total > sum(known) else None, "ANGLE_SUM_WRONG")] + \
                [(total - k, "ANGLE_ONE_ONLY") for k in known]
    known = [x for i, x in enumerate(angles) if i != unknown]
    where = {"line": "on a straight line", "point": "around a point", "triangle": "in a triangle",
             "right": "that make up a right angle"}[vk]
    prompt = story if mode == "transfer" else (f"The diagram shows angles {where}. What is the size of the angle marked ?, in degrees?")
    return dict(family=f"AC:{kind}:{'-'.join(map(str, angles))}:{unknown}", prompt=prompt, answer=ans,
                misconceptions=_nm(ans, *wrong), visual={"type": "angle_parts", "kind": vk, "angles": angles, "unknown": unknown},
                hints=(fact, f"Add the angles you know: {' + '.join(map(str, known))} = {sum(known)}°.",
                       f"Subtract from {total}°: {total} − {sum(known)}."),
                solution=(fact, f"Known angles: {' + '.join(map(str, known))} = {sum(known)}°.",
                          f"Missing angle = {total} − {sum(known)} = {ans}°."))


def _translate(item_id, mode, rng):
    v = rng.choice(("move", "move", "describe", "rect"))
    pair = lambda a, b: (f"{a},{b}", f"({a}, {b})")  # noqa: E731
    if v == "rect":
        while True:
            x1, x2 = sorted(rng.sample(range(0, 11), 2))
            y1, y2 = sorted(rng.sample(range(0, 11), 2))
            if x2 - x1 >= 2 and y2 - y1 >= 2 and x1 != y2:
                break
        prompt = (f"A farmer marks the corners of a rectangular field on a map at A({x1}, {y1}), B({x2}, {y1}) and C({x2}, {y2}). "
                  f"Where is the fourth corner D?" if mode == "transfer" else
                  f"ABCD is a rectangle. A is ({x1}, {y1}), B is ({x2}, {y1}) and C is ({x2}, {y2}). What are the coordinates of D?")
        wrongs = [(*pair(y2, x1), "COORD_SWAP"), (*pair(x1 + 1, y2), None), (*pair(x1, y2 - 1), None), (*pair(x2, y1 + 1), None)]
        d = _options(rng, pair(x1, y2), wrongs)
        return dict(family=f"TR:R:{x1}:{x2}:{y1}:{y2}", prompt=prompt, **d,
                    visual={"type": "coord_grid", "size": 10, "points": [[x1, y1, "A"], [x2, y1, "B"], [x2, y2, "C"]],
                            "polygon": [[x1, y1], [x2, y1], [x2, y2]]},
                    hints=("Opposite sides of a rectangle are parallel: D is straight above A and level with C.",
                           f"D has the same x-coordinate as A ({x1}).", f"D has the same y-coordinate as C ({y2})."),
                    solution=(f"D is above A, so x = {x1}.", f"D is level with C, so y = {y2}.", f"D = ({x1}, {y2})."))
    while True:
        x, y = rng.randint(0, 10), rng.randint(0, 10)
        dx, dy = rng.choice((-1, 1)) * rng.randint(1, 5), rng.choice((-1, 0, 1)) * rng.randint(1, 5)
        if 0 <= x + dx <= 10 and 0 <= y + dy <= 10 and dx != dy:
            break
    nx, ny = x + dx, y + dy
    hw = f"{abs(dx)} square{'s' if abs(dx) > 1 else ''} {'right' if dx > 0 else 'left'}"
    vw = f"{abs(dy)} square{'s' if abs(dy) > 1 else ''} {'up' if dy > 0 else 'down'}" if dy else ""
    if v == "describe":
        axis = rng.choice(("x", "y")) if dy else "x"
        ans = abs(dx) if axis == "x" else abs(dy)
        other = abs(dy) if axis == "x" else abs(dx)
        word = ("right" if dx > 0 else "left") if axis == "x" else ("up" if dy > 0 else "down")
        prompt = (f"A robot on a grid moves from A to B in a straight slide. How many squares {word} does it move?" if mode == "transfer"
                  else f"Point A has been translated to point B. How many squares {word} did it move?")
        return dict(family=f"TR:D:{x}:{y}:{dx}:{dy}:{axis}", prompt=prompt, answer=ans,
                    misconceptions=_nm(ans, (other if other else None, "TRANSLATE_SWAP")),
                    visual={"type": "coord_grid", "size": 10, "points": [[x, y, "A"], [nx, ny, "B"]]},
                    hints=("A translation slides a shape without turning it.",
                           "Count across (left/right) and up/down separately.",
                           f"Compare the {axis}-coordinates of A and B."),
                    solution=(f"A is ({x}, {y}) and B is ({nx}, {ny}).",
                              f"Across: {nx} − {x} = {dx}; up/down: {ny} − {y} = {dy}.", f"So it moved {ans} square{'s' if ans != 1 else ''} {word}."))
    move = hw + (f" and {vw}" if vw else "")
    prompt = (f"A treasure is buried at ({x}, {y}). The map says the real treasure is {move} from there. Where is it?"
              if mode == "transfer" else f"Point A is at ({x}, {y}). It is translated {move}. Where does it end up?")
    wrongs = []
    if 0 <= x + dy <= 10 and 0 <= y + dx <= 10:
        wrongs.append((*pair(x + dy, y + dx), "TRANSLATE_SWAP"))
    if 0 <= x - dx <= 10:
        wrongs.append((*pair(x - dx, ny), "TRANSLATE_DIRECTION"))
    if 0 <= y - dy <= 10 and dy:
        wrongs.append((*pair(nx, y - dy), "TRANSLATE_DIRECTION"))
    wrongs.append((*pair(ny, nx), "COORD_SWAP"))
    wrongs += [(*pair(nx + 1, ny), None), (*pair(nx, ny + 1), None)]
    d = _options(rng, pair(nx, ny), wrongs)
    return dict(family=f"TR:M:{x}:{y}:{dx}:{dy}", prompt=prompt, visual={"type": "coord_grid", "size": 10, "points": [[x, y, "A"]]}, **d,
                hints=("Right and left change the x-coordinate; up and down change the y-coordinate.",
                       f"x: {x} {'+' if dx > 0 else '−'} {abs(dx)}.", f"y: {y} {'+' if dy >= 0 else '−'} {abs(dy)}."),
                solution=(f"x: {x} {'+' if dx > 0 else '−'} {abs(dx)} = {nx}.", f"y: {y} {'+' if dy >= 0 else '−'} {abs(dy)} = {ny}.",
                          f"A ends up at ({nx}, {ny})."))


# ======================================================================
# AREA, PERIMETER AND VOLUME
# ======================================================================
def _grid_perimeter(cells):
    s = set(cells)
    return sum(1 for r, c in s for nb in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)) if nb not in s)


def _area_count(item_id, mode, rng):
    h = rng.randint(2, 4)
    runs, prev = [], None
    while len(runs) < h:
        s = rng.randint(0, 5)
        e = rng.randint(s, min(7, s + 5))
        if prev is None or (s <= prev[1] and e >= prev[0]):
            runs.append((s, e))
            prev = (s, e)
    cells = [(r + 1, c + 1) for r, (s, e) in enumerate(runs) for c in range(s, e + 1)]
    area = len(cells)
    per = _grid_perimeter(cells)
    sset = set(cells)
    boundary = sum(1 for r, c in cells if any(nb not in sset for nb in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1))))
    unit = "m" if mode == "transfer" else "cm"
    area_q = rng.random() < 0.55
    vis = {"type": "grid_cells", "rows": h + 2, "cols": 10, "cells": [list(c) for c in cells]}
    sig = "|".join(f"{s}-{e}" for s, e in runs)
    if area_q:
        prompt = ("A patio is made of square tiles, each 1 m by 1 m, as shown. What is the area of the patio in square metres?"
                  if mode == "transfer" else
                  "Each square is 1 cm by 1 cm. What is the area of the shaded shape in square centimetres?")
        return dict(family=f"ACT:A:{sig}", prompt=prompt, answer=area, visual=vis,
                    misconceptions=_nm(area, (per, "PERIMETER_NOT_AREA")),
                    hints=("Area is the number of squares inside the shape.", "Count row by row so you don't miss any.",
                           "Row counts: " + ", ".join(str(e - s + 1) for s, e in runs) + "."),
                    solution=("Count the squares in each row: " + " + ".join(str(e - s + 1) for s, e in runs) + f" = {area}.",
                              f"The area is {area} square {'metres' if unit == 'm' else 'centimetres'}."))
    prompt = ("A patio is made of square tiles, each 1 m by 1 m, as shown. How many metres of edging go all the way around it?"
              if mode == "transfer" else "Each square is 1 cm by 1 cm. What is the perimeter of the shaded shape in centimetres?")
    return dict(family=f"ACT:P:{sig}", prompt=prompt, answer=per, visual=vis,
                misconceptions=_nm(per, (area, "AREA_NOT_PERIMETER"), (boundary, "PERIM_COUNTED_SQUARES")),
                hints=("Perimeter is the distance all the way around the outside edge.",
                       "Count the sides of the squares along the edge, not the squares themselves. Corner squares have 2 or more outside edges.",
                       "Start at one corner, put a finger on the edge and count each 1 cm side until you are back at the start."),
                solution=(f"Going all the way round the outside edge there are {per} unit sides.",
                          f"The perimeter is {per} {'metres' if unit == 'm' else 'centimetres'}."))


def _area_compound(item_id, mode, rng):
    W, H = rng.randint(5, 14), rng.randint(4, 12)
    cw, ch = rng.randint(1, W - 2), rng.randint(1, H - 2)
    unit = "m" if mode == "transfer" else "cm"
    area = W * H - cw * ch
    per = 2 * (W + H)
    vis = {"type": "l_shape", "W": W, "H": H, "cw": cw, "ch": ch, "unit": unit}
    if rng.random() < 0.6:
        prompt = ("An L-shaped room has the measurements shown. How many square metres of carpet are needed to cover the floor?"
                  if mode == "transfer" else "What is the area of the shape in square centimetres?")
        return dict(family=f"ACP:A:{W}:{H}:{cw}:{ch}", prompt=prompt, answer=area, visual=vis,
                    misconceptions=_nm(area, (W * H, "COMPOUND_BOUNDING_BOX"), (per, "PERIMETER_NOT_AREA")),
                    hints=("Split the shape into two rectangles, or think of a big rectangle with a corner cut away.",
                           f"The big rectangle is {W} × {H}. The missing corner is {W} − {W - cw} wide and {H} − {H - ch} tall.",
                           f"Missing corner: {cw} × {ch}. Take it away from {W} × {H}."),
                    solution=(f"Big rectangle: {W} × {H} = {W * H}.", f"Missing corner: {cw} × {ch} = {cw * ch}.",
                              f"Area = {W * H} − {cw * ch} = {area} square {'metres' if unit == 'm' else 'centimetres'}."))
    prompt = ("An L-shaped garden has the measurements shown. How many metres of fence go all the way around it?"
              if mode == "transfer" else "What is the perimeter of the shape in centimetres?")
    partial = W + H + (W - cw) + (H - ch)
    return dict(family=f"ACP:P:{W}:{H}:{cw}:{ch}", prompt=prompt, answer=per, visual=vis,
                misconceptions=_nm(per, (partial, "PERIM_MISSING_SIDES"), (area, "AREA_NOT_PERIMETER")),
                hints=("The shape has 6 sides. Two of them have no label: work them out first.",
                       f"The unlabelled short sides are {W} − {W - cw} = {cw} and {H} − {H - ch} = {ch}.",
                       "Add all 6 sides."),
                solution=(f"Missing sides: {cw} and {ch}.",
                          f"Perimeter = {W - cw} + {ch} + {cw} + {H - ch} + {W} + {H} = {per} {'metres' if unit == 'm' else 'centimetres'}."))


TRIPLES = ((3, 4, 5), (4, 3, 5), (6, 8, 10), (8, 6, 10), (5, 12, 13), (12, 5, 13), (9, 12, 15), (12, 9, 15), (8, 15, 17),
           (15, 8, 17), (3, 4, 5), (6, 8, 10))


def _area_triangle(item_id, mode, rng):
    off, h, s = rng.choice(TRIPLES)
    shape = rng.choice(("triangle", "parallelogram"))
    unit = "m" if mode == "transfer" else "cm"
    uw = "square metres" if unit == "m" else "square centimetres"
    if shape == "triangle":
        b = rng.randint(off + 2, off + 12)
        if (b * h) % 2:
            b += 1
        ans = F(b * h, 2)
        prompt = (f"A triangular sail has the measurements shown. What is its area in {uw}?" if mode == "transfer"
                  else f"Find the area of the triangle in {uw}.")
        mis = _nm(ans, (b * h, "TRI_NO_HALF"), (F(b * s, 2), "AREA_SLANT_SIDE"))
        hints = ("A triangle is half of a rectangle with the same base and height.",
                 "Use the height that makes a right angle with the base (the dashed line), not the sloping side.",
                 f"Area = {b} × {h} ÷ 2.")
        sol = (f"Base = {b}, height = {h} (the dashed line).", f"{b} × {h} = {b * h}.", f"Half of that: {b * h} ÷ 2 = {fmt(ans)} {uw}.")
    else:
        b = rng.randint(4, 15)
        ans = F(b * h)
        prompt = (f"A flower bed shaped like a parallelogram has the measurements shown. What is its area in {uw}?"
                  if mode == "transfer" else f"Find the area of the parallelogram in {uw}.")
        mis = _nm(ans, (b * s, "AREA_SLANT_SIDE"), (F(b * h, 2), "PARA_HALVED"))
        hints = ("Cut the triangle off one end and move it to the other end: you get a rectangle.",
                 "Use the height that makes a right angle with the base (the dashed line), not the sloping side.",
                 f"Area = {b} × {h}.")
        sol = (f"Base = {b}, height = {h}.", f"Area = base × height = {b} × {h} = {b * h} {uw}.")
    return dict(family=f"ATR:{shape}:{b}:{off}:{h}", prompt=prompt, answer=ans, misconceptions=mis,
                visual={"type": "area_shape", "shape": shape, "base": b, "height": h, "offset": off, "slant": s, "unit": unit},
                hints=hints, solution=sol)


def _volume_cuboid(item_id, mode, rng):
    if mode != "transfer" and rng.random() < 0.3:
        l, w, h = rng.randint(2, 8), rng.randint(2, 6), rng.randint(2, 6)
        V = l * w * h
        prompt = (f"A cuboid has a volume of {V} cm³. It is {l} cm long and {w} cm wide. How tall is it in centimetres?")
        return dict(family=f"VC:M:{l}:{w}:{h}", prompt=prompt, answer=h,
                    misconceptions=_nm(h, (V - l * w, "DIV_SUBTRACTED"), (V - l - w, "VOLUME_ADDED")),
                    hints=("Volume = length × width × height.", f"{l} × {w} × height = {V}.", f"Work out {V} ÷ ({l} × {w})."),
                    solution=(f"{l} × {w} = {l * w} cubes in each layer.", f"{V} ÷ {l * w} = {h}, so it is {h} cm tall."))
    if mode == "transfer":
        l, w, h = (rng.randint(2, 9) * 10 for _ in range(3))
        V = l * w * h
        thing = rng.choice(("A fish tank", "A storage box", "A sandpit"))
        prompt = f"{thing} is {l} cm long, {w} cm wide and {h} cm tall. What is its volume in cubic centimetres (cm³)?"
        cubes = False
    else:
        l, w, h = rng.randint(2, 7), rng.randint(2, 5), rng.randint(2, 5)
        V = l * w * h
        prompt = "The cuboid is made of 1 cm cubes. What is its volume in cubic centimetres (cm³)?"
        cubes = True
    return dict(family=f"VC:V:{l}:{w}:{h}", prompt=prompt, answer=V,
                misconceptions=_nm(V, (l + w + h, "VOLUME_ADDED"), (l * w, "VOLUME_ONE_LAYER"), (l * h, "VOLUME_ONE_LAYER")),
                visual={"type": "cuboid", "l": l, "w": w, "h": h, "cubes": cubes, "unit": "cm"},
                hints=("Volume is the number of 1 cm cubes that fill the shape.",
                       f"One layer on the bottom has {l} × {w} cubes.", f"There are {h} layers: multiply by {h}."),
                solution=(f"One layer: {l} × {w} = {l * w}.", f"{h} layers: {l * w} × {h} = {V} cm³."))


# ======================================================================
# STATISTICS AND PROBABILITY
# ======================================================================
TALLY_TOPICS = (("Favourite fruit", ("apple", "banana", "orange", "grapes", "figs", "dates"), "children chose"),
                ("Birds seen in the school garden", ("sparrow", "pigeon", "crow", "hoopoe", "dove"), "were seen"),
                ("Favourite colour", ("red", "blue", "green", "yellow", "purple"), "children chose"),
                ("Weather this month", ("sunny", "cloudy", "windy", "rainy"), "days were"))


def _stat_tally(item_id, mode, rng):
    title, cats, verb = rng.choice(TALLY_TOPICS)
    labels = rng.sample(cats, rng.choice((3, 4)))
    counts = rng.sample(range(1, 15), len(labels))
    rows = [[lab, c] for lab, c in zip(labels, counts)]
    use_table = rng.random() < 0.25
    vis = ({"type": "data_table", "headers": ["", "Number"], "rows": rows, "title": title} if use_table
           else {"type": "tally_chart", "rows": rows, "title": title})
    chart = "table" if use_table else "tally chart"
    name = rng.choice(NAMES)
    intro = f"{name}'s class made this {chart}. " if mode == "transfer" else f"Look at the {chart}. "
    v = rng.choice(("read", "read", "diff", "most"))
    sig = "-".join(f"{a}{b}" for a, b in rows)
    i, j = rng.sample(range(len(labels)), 2)
    phr = lambda lab: f"chose {lab}" if verb == "children chose" else (f"{lab}s were seen" if verb == "were seen" else f"were {lab}")  # noqa: E731
    who = "How many" + (" days" if verb == "days were" else (" birds" if verb == "were seen" else " children"))
    if v == "read":
        c = counts[i]
        q = f"{who} {phr(labels[i])}?" if verb != "were seen" else f"How many {labels[i]}s were seen?"
        mis = ()
        if c >= 5 and not use_table:
            mis = _nm(c, (c // 5 + c % 5, "TALLY_GATE_AS_ONE"), (c // 5 * 4 + c % 5, "TALLY_GATE_FOUR"))
        return dict(family=f"TAL:R:{sig}:{i}:{int(use_table)}", prompt=intro + q, answer=c, misconceptions=mis, visual=vis,
                    hints=(("Each group of tally marks with a line across is 5." if not use_table else "Find the right row in the table."),
                           "Count the groups in 5s, then count on the single marks in 1s." if not use_table else "Read the number in that row.",
                           f"Find the row for {labels[i]}."),
                    solution=(f"The {labels[i]} row shows {c // 5} group{'s' if c // 5 != 1 else ''} of 5 and {c % 5} more."
                              if not use_table else f"The {labels[i]} row says {c}.", f"So the answer is {c}."))
    if v == "diff":
        a, b = counts[i], counts[j]
        if a < b:
            i, j, a, b = j, i, b, a
        q = (f"How many more {'children' if verb == 'children chose' else 'days' if verb == 'days were' else 'birds'} "
             f"{'chose' if verb == 'children chose' else 'were'} {labels[i]} than {labels[j]}?"
             if verb != "were seen" else f"How many more {labels[i]}s than {labels[j]}s were seen?")
        return dict(family=f"TAL:D:{sig}:{i}:{j}:{int(use_table)}", prompt=intro + q, answer=a - b, visual=vis,
                    misconceptions=_nm(a - b, (a + b, "ADDED_INSTEAD"), (a, "DIFF_GAVE_VALUE")),
                    hints=("First find both numbers.", f"{labels[i]}: {a}. {labels[j]}: {b}.", f"'How many more' means subtract: {a} − {b}."),
                    solution=(f"{labels[i]}: {a}, {labels[j]}: {b}.", f"{a} − {b} = {a - b}."))
    top = labels[counts.index(max(counts))]
    low = labels[counts.index(min(counts))]
    q = "Which was the most popular?" if verb == "children chose" else ("Which bird was seen most often?" if verb == "were seen"
                                                                         else "Which kind of weather happened most often?")
    wrongs = [(low, low, "MOST_LEAST_SWAP")] + [(lab, lab, None) for lab in labels]
    d = _options(rng, (top, top), wrongs)
    return dict(family=f"TAL:M:{sig}:{int(use_table)}", prompt=intro + q, visual=vis, **d,
                hints=("Find the biggest number.", "Most means the greatest count, not the smallest.",
                       "Compare the rows one by one."),
                solution=(f"{top} has {max(counts)}, which is more than every other row.",))


PICTO_TOPICS = (("Books read", ("Lina", "Omar", "Sami", "Noor", "Huda"), "books"),
                ("Cups of olives picked", ("Saturday", "Sunday", "Monday", "Tuesday"), "cups"),
                ("Favourite sport", ("football", "swimming", "running", "basketball"), "children"),
                ("Bottles collected for recycling", ("Class A", "Class B", "Class C", "Class D"), "bottles"))


def _stat_picto(item_id, mode, rng):
    title, cats, unit = rng.choice(PICTO_TOPICS)
    key = rng.choice((2, 4, 5, 10))
    labels = rng.sample(cats, rng.choice((3, 4)))
    vals = []
    while len(vals) < len(labels):
        full = rng.randint(1, 6)
        half = key % 2 == 0 and rng.random() < 0.4
        val = full * key + (key // 2 if half else 0)
        if val not in vals:
            vals.append(val)
    rows = [[lab, v] for lab, v in zip(labels, vals)]
    vis = {"type": "pictogram", "rows": rows, "key": key, "unit": unit, "title": title}
    icons = lambda v: v // key + (1 if v % key else 0)  # noqa: E731
    name = rng.choice(NAMES)
    intro = f"{name} drew this pictogram for a class project. " if mode == "transfer" else "Look at the pictogram. "
    sig = "-".join(map(str, vals))
    i, j = rng.sample(range(len(labels)), 2)
    if rng.random() < 0.6:
        v = vals[i]
        mis = _nm(v, (icons(v), "PICTO_KEY_IGNORED"), ((v // key + 1) * key if v % key else None, "PICTO_HALF_AS_WHOLE"))
        return dict(family=f"PIC:R:{key}:{sig}:{i}", prompt=intro + f"How many {unit} for {labels[i]}?", answer=v, visual=vis,
                    misconceptions=mis,
                    hints=(f"Read the key first: each whole circle stands for {key} {unit}.",
                           f"Half a circle stands for half of {key}, which is {key // 2}." if key % 2 == 0 else "Count the circles.",
                           f"Count in {key}s along the {labels[i]} row."),
                    solution=(f"{labels[i]} has {v // key} whole circle{'s' if v // key != 1 else ''}"
                              + (f" and a half" if v % key else "") + ".",
                              f"{v // key} × {key}" + (f" + {key // 2}" if v % key else "") + f" = {v} {unit}."))
    a, b = vals[i], vals[j]
    if a < b:
        i, j, a, b = j, i, b, a
    return dict(family=f"PIC:D:{key}:{sig}:{i}:{j}", prompt=intro + f"How many more {unit} for {labels[i]} than for {labels[j]}?",
                answer=a - b, visual=vis,
                misconceptions=_nm(a - b, (a + b, "ADDED_INSTEAD"), (icons(a) - icons(b), "PICTO_KEY_IGNORED")),
                hints=(f"Each whole circle stands for {key} {unit}.", f"Work out both rows: {labels[i]} and {labels[j]}.",
                       "Then subtract the smaller from the bigger."),
                solution=(f"{labels[i]}: {a}. {labels[j]}: {b}.", f"{a} − {b} = {a - b} {unit}."))


BAR_TOPICS = (("Books read this month", ("Lina", "Omar", "Sami", "Noor", "Adam"), "books", "How many books did {x} read?"),
              ("Olives picked (kg)", ("Sat", "Sun", "Mon", "Tue", "Wed"), "kilograms", "How many kilograms of olives were picked on {x}?"),
              ("Visitors to the book fair", ("Sun", "Mon", "Tue", "Wed", "Thu"), "visitors", "How many visitors came on {x}?"),
              ("Favourite sports", ("football", "tennis", "swimming", "running"), "children", "How many children chose {x}?"))


def _stat_bar(item_id, mode, rng):
    title, cats, unit, q = rng.choice(BAR_TOPICS)
    step = rng.choice((2, 5, 10, 20))
    labels = rng.sample(cats, 4)
    units = rng.sample(range(1, 11), 4)
    vals = [u * step for u in units]
    top = step * (max(units) + 1)
    n_lines = max(units) + 1
    vis = {"type": "bar_chart", "bars": [[lab, v] for lab, v in zip(labels, vals)], "step": step, "top": top,
           "ylabel": unit, "label_every": 1 if n_lines <= 8 else 2}
    name = rng.choice(NAMES)
    intro = f"{name} made this bar chart: {title.lower()}. " if mode == "transfer" else f"The bar chart shows {title.lower()}. "
    sig = "-".join(map(str, vals))
    i, j = rng.sample(range(4), 2)
    v = rng.choice(("read", "read", "diff", "least"))
    scale_hint = f"Work out the scale first: each grid line is {step} more than the one below."
    if v == "read":
        return dict(family=f"BAR:R:{step}:{sig}:{i}", prompt=intro + q.format(x=labels[i]), answer=vals[i], visual=vis,
                    misconceptions=_nm(vals[i], (units[i], "BAR_SCALE_ONE")),
                    hints=(scale_hint, f"Go to the top of the {labels[i]} bar and look across to the scale.",
                           f"The bar reaches {units[i]} grid lines up: count in {step}s."),
                    solution=(f"Each grid line is {step}.", f"The {labels[i]} bar reaches {units[i]} lines: {units[i]} × {step} = {vals[i]}."))
    if v == "diff":
        a, b = vals[i], vals[j]
        if a < b:
            i, j, a, b = j, i, b, a
        return dict(family=f"BAR:D:{step}:{sig}:{i}:{j}", prompt=intro + f"How many more {unit} for {labels[i]} than for {labels[j]}?",
                    answer=a - b, visual=vis,
                    misconceptions=_nm(a - b, (a + b, "ADDED_INSTEAD"), (a, "DIFF_GAVE_VALUE"),
                                       (units[i] - units[j] if units[i] > units[j] else None, "BAR_SCALE_ONE")),
                    hints=(scale_hint, f"Read both bars: {labels[i]} and {labels[j]}.", "Subtract the smaller value from the bigger one."),
                    solution=(f"{labels[i]}: {a}. {labels[j]}: {b}.", f"{a} − {b} = {a - b} {unit}."))
    low = labels[vals.index(min(vals))]
    high = labels[vals.index(max(vals))]
    wrongs = [(high, high, "MOST_LEAST_SWAP")] + [(lab, lab, None) for lab in labels]
    d = _options(rng, (low, low), wrongs)
    return dict(family=f"BAR:L:{step}:{sig}", prompt=intro + "Which bar shows the smallest amount?", visual=vis, **d,
                hints=("The smallest amount has the shortest bar.", "Compare the tops of the bars.", "Least is the opposite of most."),
                solution=(f"The shortest bar is {low} with {min(vals)} {unit}.",))


LINE_TOPICS = (("Temperature (°C) through one spring day", ("6am", "8am", "10am", "12pm", "2pm", "4pm", "6pm"), "°C",
                "What was the temperature at {x}, in degrees Celsius?", "temperature", 2),
               ("Height of a bean plant (cm)", ("Wk 1", "Wk 2", "Wk 3", "Wk 4", "Wk 5", "Wk 6"), "cm",
                "How tall was the plant in {x}, in centimetres?", "height", 2),
               ("Water in a tank (litres)", ("Sat", "Sun", "Mon", "Tue", "Wed", "Thu"), "litres",
                "How many litres of water were in the tank on {x}?", "amount of water", 5))


def _stat_line(item_id, mode, rng):
    title, xs, unit, q, what, step = rng.choice(LINE_TOPICS)
    if what == "height":
        u = sorted(rng.sample(range(1, 12), len(xs)))
    else:
        u = [rng.randint(3, 7)]
        while len(u) < len(xs):
            u.append(min(11, max(1, u[-1] + rng.choice((-2, -1, 1, 2, 3)))))
    vals = [k * step for k in u]
    top = step * 12
    vis = {"type": "line_graph", "points": [[x, v] for x, v in zip(xs, vals)], "step": step, "top": top, "ylabel": unit,
           "label_every": 2}
    name = rng.choice(NAMES)
    intro = (f"{name}'s class recorded this: {title.lower()}. " if mode == "transfer" else f"The line graph shows: {title.lower()}. ")
    sig = "-".join(map(str, vals))
    v = rng.choice(("read", "read", "change", "max"))
    i, j = sorted(rng.sample(range(len(xs)), 2))
    if v == "read":
        return dict(family=f"LG:R:{title[:5]}:{sig}:{i}", prompt=intro + q.format(x=xs[i]), answer=vals[i], visual=vis,
                    misconceptions=_nm(vals[i], (u[i], "BAR_SCALE_ONE")),
                    hints=(f"Only every second grid line is labelled: each grid line is worth {step}.",
                           f"Find {xs[i]} on the bottom axis and go up to the point.", "Look across to the scale and read the value."),
                    solution=(f"Each grid line is {step} {unit}.", f"At {xs[i]} the point is {u[i]} lines up: {u[i]} × {step} = {vals[i]}."))
    if v == "change" and vals[i] != vals[j]:
        a, b = vals[i], vals[j]
        ans = abs(b - a)
        word = "rise" if b > a else "fall"
        return dict(family=f"LG:C:{title[:5]}:{sig}:{i}:{j}", prompt=intro + f"By how much did the {what} {word} from {xs[i]} to {xs[j]}? "
                    f"Give your answer in {unit if unit != '°C' else 'degrees'}.", answer=ans, visual=vis,
                    misconceptions=_nm(ans, (a + b, "ADDED_INSTEAD"), (b, "DIFF_GAVE_VALUE"), (abs(u[j] - u[i]), "BAR_SCALE_ONE")),
                    hints=("Read both values first.", f"At {xs[i]} it was {a}; at {xs[j]} it was {b}.", "Find the difference: bigger − smaller."),
                    solution=(f"{xs[i]}: {a}. {xs[j]}: {b}.", f"Difference: {max(a, b)} − {min(a, b)} = {ans}."))
    mx = max(vals)
    if vals.count(mx) > 1:
        return dict(family=f"LG:R:{title[:5]}:{sig}:{i}", prompt=intro + q.format(x=xs[i]), answer=vals[i], visual=vis,
                    misconceptions=_nm(vals[i], (u[i], "BAR_SCALE_ONE")),
                    hints=(f"Each grid line is worth {step}.", f"Find {xs[i]} on the bottom axis.", "Read across to the scale."),
                    solution=(f"At {xs[i]} the value is {u[i]} × {step} = {vals[i]}.",))
    hi = xs[vals.index(mx)]
    lo = xs[vals.index(min(vals))]
    wrongs = [(lo, lo, "MOST_LEAST_SWAP")] + [(x, x, None) for x in xs]
    d = _options(rng, (hi, hi), wrongs)
    return dict(family=f"LG:M:{title[:5]}:{sig}", prompt=intro + f"When was the {what} highest?", visual=vis, **d,
                hints=("Look for the highest point on the line.", "Highest means furthest up, not furthest along.",
                       "Then read the label below that point."),
                solution=(f"The highest point is at {hi}, with {mx} {unit}.",))


AVG_CONTEXTS = (("quiz marks", "mark"), ("goals scored in each match", "number of goals"), ("ages of the children in a club", "age"),
                ("daily high temperatures (°C)", "temperature"), ("books read by each friend", "number of books"))


def _stat_avg(item_id, mode, rng):
    ctx, unit = rng.choice(AVG_CONTEXTS)
    name = rng.choice(NAMES)
    v = rng.choice(("mode", "median", "range", "mean", "mean"))
    if v == "mode":
        m = rng.randint(2, 15)
        f = rng.randint(2, 4)
        others = rng.sample([x for x in range(1, 21) if x != m], rng.randint(3, 5))
        data = [m] * f + others
        rng.shuffle(data)
        ans = m
        mis = _nm(ans, (f, "MODE_GAVE_COUNT"))
        hints = ("The mode is the value that appears most often.", "Count how many times each value appears.",
                 f"One value appears {f} times.")
        sol = (f"{m} appears {f} times, more than any other value.", f"The mode is {m}.")
        q = f"What is the mode of the {unit}s?" if not unit.startswith("number") else "What is the mode?"
    elif v == "median":
        n = rng.choice((5, 7, 9, 6, 8))
        data = [rng.randint(1, 30) for _ in range(n)]
        s = sorted(data)
        if n % 2:
            ans = F(s[n // 2])
            unsorted_mid = F(data[n // 2])
            mis = _nm(ans, (unsorted_mid, "MEDIAN_UNSORTED"))
            hint3 = f"In order: {', '.join(map(str, s))}. The middle one is number {n // 2 + 1}."
            sol = (f"In order: {', '.join(map(str, s))}.", f"The middle value is {s[n // 2]}.")
        else:
            ans = F(s[n // 2 - 1] + s[n // 2], 2)
            mis = _nm(ans, (F(data[n // 2 - 1] + data[n // 2], 2), "MEDIAN_UNSORTED"), (s[n // 2 - 1], "MEDIAN_EVEN_ONE"),
                      (s[n // 2], "MEDIAN_EVEN_ONE"))
            hint3 = f"In order: {', '.join(map(str, s))}. There are two middle values: find halfway between them."
            sol = (f"In order: {', '.join(map(str, s))}.", f"The two middle values are {s[n // 2 - 1]} and {s[n // 2]}.",
                   f"Halfway between them: ({s[n // 2 - 1]} + {s[n // 2]}) ÷ 2 = {fmt_decimal(ans, 1)}.")
        hints = ("The median is the middle value when the numbers are in order.", "First put the numbers in order, smallest first.", hint3)
        q = "What is the median?"
    elif v == "range":
        n = rng.randint(5, 8)
        data = rng.sample(range(1, 40), n)
        ans = max(data) - min(data)
        mis = _nm(ans, (max(data), "RANGE_GAVE_MAX"), (abs(data[-1] - data[0]), "RANGE_UNSORTED"))
        hints = ("The range tells you how spread out the numbers are.", "Range = largest value − smallest value.",
                 f"The largest is {max(data)}. Find the smallest.")
        sol = (f"Largest: {max(data)}. Smallest: {min(data)}.", f"Range = {max(data)} − {min(data)} = {ans}.")
        q = "What is the range?"
    else:
        n = rng.randint(4, 7)
        mean = rng.randint(4, 20)
        while True:
            data = [rng.randint(max(1, mean - 6), mean + 6) for _ in range(n - 1)]
            last = mean * n - sum(data)
            if 1 <= last <= 40:
                data.append(last)
                break
        rng.shuffle(data)
        total = sum(data)
        ans = mean
        mis = _nm(ans, (total, "MEAN_NO_DIVIDE"), (F(total, n - 1), "MEAN_WRONG_COUNT"), (F(total, n + 1), "MEAN_WRONG_COUNT"))
        hints = ("The mean shares the total out equally.", "Add all the values together.", f"Then divide the total by how many values there are ({n}).")
        sol = (f"Total: {' + '.join(map(str, data))} = {total}.", f"There are {n} values.", f"Mean = {total} ÷ {n} = {mean}.")
        q = "What is the mean?"
    data_text = ", ".join(map(str, data))
    prompt = (f"{name} wrote down these {ctx}: {data_text}. {q}" if mode == "transfer" else f"Here are some {ctx}: {data_text}. {q}")
    disp = fmt_decimal(ans, 1) if F(ans).denominator != 1 else None
    return dict(family=f"AVG:{v}:{'-'.join(map(str, data))}", prompt=prompt, answer=ans, display=disp, misconceptions=mis,
                hints=hints, solution=sol)


PROB_OPTIONS = (("impossible", "Impossible"), ("unlikely", "Unlikely"), ("even", "Even chance"), ("likely", "Likely"),
                ("certain", "Certain"))


def _prob_lang(item_id, mode, rng):
    target_kind = rng.choice(("impossible", "unlikely", "even", "likely", "certain"))
    colours = ["red", "blue", "yellow", "green"]
    rng.shuffle(colours)
    target = colours[0]
    spinner = rng.random() < 0.35
    T = rng.choice((6, 8)) if spinner else rng.randint(4, 12)
    if target_kind == "even" and T % 2:
        T += 1
    if target_kind == "impossible":
        t = 0
    elif target_kind == "certain":
        t = T
    elif target_kind == "even":
        t = T // 2
    elif target_kind == "unlikely":
        t = rng.randint(1, (T - 1) // 2)
    else:
        t = rng.randint(T // 2 + 1, T - 1)
    rest = T - t
    others = []
    if rest:
        k = rng.randint(1, min(2, rest)) if rest > 1 else 1
        cut = sorted(rng.sample(range(1, rest), k - 1)) if k > 1 else []
        parts = [b - a for a, b in zip([0] + cut, cut + [rest])]
        others = list(zip(colours[1:1 + k], parts))
    counts = ([(target, t)] if t else []) + others
    largest_single = t > 0 and all(t > n for _, n in others)
    name = rng.choice(NAMES)
    if spinner:
        sectors = [c for c, n in counts for _ in range(n)]
        rng.shuffle(sectors)
        vis = {"type": "spinner", "sectors": sectors}
        sig = "".join(c[0] for c in sectors)
        prompt = (f"{name} spins this spinner in a board game. How likely is it to land on {target}?" if mode == "transfer"
                  else f"The spinner is spun once. How likely is it to land on {target}?")
    else:
        vis = {"type": "counter_bag", "counts": [[c, n] for c, n in counts]}
        sig = "-".join(f"{c}{n}" for c, n in counts)
        prompt = (f"{name} takes one pencil from a pot like this without looking (each circle is a pencil end). "
                  f"How likely is it to be {target}?" if mode == "transfer"
                  else f"One counter is taken from the bag without looking. How likely is it to be {target}?")
    codes = {"unlikely": {"impossible": "UNLIKELY_NOT_IMPOSSIBLE", "likely": "PROB_MOST_NOT_LIKELY" if largest_single else None,
                          "even": "EVEN_HALF"},
             "likely": {"certain": "LIKELY_NOT_CERTAIN", "even": "EVEN_HALF", "unlikely": None},
             "impossible": {"unlikely": "PROB_ZERO"},
             "certain": {"likely": "CERTAIN_ALL"},
             "even": {"likely": "EVEN_HALF", "unlikely": "EVEN_HALF"}}[target_kind]
    wrongs = [(v, lab, codes.get(v)) for v, lab in PROB_OPTIONS if v != target_kind]
    d = _options(rng, (target_kind, dict(PROB_OPTIONS)[target_kind]), wrongs, limit=5)
    d["choices"] = tuple(sorted(d["choices"], key=lambda c: [v for v, _ in PROB_OPTIONS].index(c[0])))
    return dict(family=f"PRB:{int(spinner)}:{target}:{sig}", prompt=prompt, visual=vis, **d,
                hints=(f"Count the {target} {'sections' if spinner else 'ones'} and count all the {'sections' if spinner else 'counters'}.",
                       "None: impossible. All: certain. Exactly half: even chance.",
                       "Less than half: unlikely. More than half (but not all): likely."),
                solution=(f"{t} out of {T} are {target}.",
                          {"impossible": "None are that colour, so it is impossible.", "certain": "All are that colour, so it is certain.",
                           "even": "Exactly half are that colour, so it is an even chance.",
                           "unlikely": "That is less than half, so it is unlikely.",
                           "likely": "That is more than half, so it is likely."}[target_kind]))


# ======================================================================
# ALGEBRA
# ======================================================================
PAT_SHAPES = ("circle", "square", "triangle", "star")
PAT_COLOURS = ("red", "blue", "yellow", "green")


def _pattern_repeat(item_id, mode, rng):
    k = rng.choice((2, 3))
    style = rng.choice(("shape", "colour", "both"))
    if style == "shape":
        col = rng.choice(PAT_COLOURS)
        unit = [f"{col}-{s}" for s in rng.sample(PAT_SHAPES, k)]
    elif style == "colour":
        shp = rng.choice(PAT_SHAPES)
        unit = [f"{c}-{shp}" for c in rng.sample(PAT_COLOURS, k)]
    else:
        unit = [f"{c}-{s}" for c, s in zip(rng.sample(PAT_COLOURS, k), rng.sample(PAT_SHAPES, k))]
    if k == 2 and rng.random() < 0.4:
        unit = [unit[0], unit[0], unit[1]]
    k = len(unit)
    L = rng.randint(k + 2, 2 * k + 2)
    shown = [unit[i % k] for i in range(L)]
    lab = lambda s: s.replace("-", " ")  # noqa: E731
    name = rng.choice(NAMES)
    pool = [f"{c}-{s}" for c in PAT_COLOURS for s in PAT_SHAPES if f"{c}-{s}" not in unit]
    filler = rng.choice(pool)
    if rng.random() < 0.65:
        ans = unit[L % k]
        prompt = (f"{name} is threading beads in a pattern. Which bead comes next?" if mode == "transfer"
                  else "What comes next in the pattern?")
        wrongs = [(shown[-1], lab(shown[-1]), "PATTERN_REPEAT_LAST"), (unit[0], lab(unit[0]), "PATTERN_RESTART")]
        wrongs += [(u, lab(u), None) for u in unit] + [(filler, lab(filler), None)]
        d = _options(rng, (ans, lab(ans)), wrongs)
        return dict(family=f"PAT:N:{'|'.join(unit)}:{L}", prompt=prompt, visual={"type": "pattern_row", "items": shown, "blanks": 1}, **d,
                    hints=("Find the part that repeats.", f"The repeating part is {k} long: " + ", ".join(lab(u) for u in unit) + ".",
                           f"The last one shown is a {lab(shown[-1])}. What comes after it in the repeating part?"),
                    solution=("The repeating part is: " + ", ".join(lab(u) for u in unit) + ".", f"Next comes a {lab(ans)}."))
    n = rng.randint(L + 2, L + 9)
    ans = unit[(n - 1) % k]
    prompt = (f"{name} is tiling a wall in this pattern. What will the {_ordinal(n)} tile be?" if mode == "transfer"
              else f"The pattern keeps going. What will the {_ordinal(n)} shape be?")
    wrongs = [(unit[n % k], lab(unit[n % k]), "PATTERN_POSITION_SLIP"), (unit[(n - 2) % k], lab(unit[(n - 2) % k]), "PATTERN_POSITION_SLIP")]
    wrongs += [(u, lab(u), None) for u in unit] + [(filler, lab(filler), None)]
    d = _options(rng, (ans, lab(ans)), wrongs)
    return dict(family=f"PAT:P:{'|'.join(unit)}:{L}:{n}", prompt=prompt, visual={"type": "pattern_row", "items": shown}, **d,
                hints=(f"The repeating part is {k} long.", f"Shapes number {k}, {2 * k}, {3 * k}... are the last one in the repeating part.",
                       f"Find the multiple of {k} just before {n}, then count on."),
                solution=("The repeating part is: " + ", ".join(lab(u) for u in unit) + ".",
                          f"{n} = {k} × {(n - 1) // k} + {(n - 1) % k + 1}, so it is shape number {(n - 1) % k + 1} in the repeating part.",
                          f"The {_ordinal(n)} shape is a {lab(ans)}."))


def _seq_step(item_id, mode, rng):
    d = rng.choice((2, 3, 4, 5, 10))
    up = rng.random() < 0.6
    if up:
        a = rng.randint(0, 40)
    else:
        a = rng.randint(6 * d, 6 * d + 40)
        d = -d
    terms = [a + i * d for i in range(6)]
    pos = rng.choice((2, 3, 4, 5))
    ans = terms[pos]
    shown = [str(t) if i != pos else "?" for i, t in enumerate(terms[:max(pos + 1, 5)])]
    prev = terms[pos - 1]
    name = rng.choice(NAMES)
    sd = abs(d)
    if mode == "transfer":
        if up:
            prompt = (f"{name} saves the same number of piastres every week. The amounts in the money box are: "
                      f"{', '.join(shown)}. What is the missing amount?")
        else:
            prompt = (f"{name} counts down the number of stickers left after giving the same number away each day: "
                      f"{', '.join(shown)}. What is the missing number?")
    else:
        prompt = f"What is the missing number in the sequence? {', '.join(shown)}"
    return dict(family=f"SEQ:{a}:{d}:{pos}", prompt=prompt, answer=ans,
                misconceptions=_nm(ans, (prev + (1 if up else -1), "SEQ_STEP_ONE"), (prev - d, "SEQ_DIRECTION")),
                hints=("Look at how the numbers change from one to the next.",
                       f"Each number is {sd} {'more' if up else 'less'} than the one before.",
                       f"{prev} {'+' if up else '−'} {sd}."),
                solution=(f"The rule is {'add' if up else 'subtract'} {sd}.", f"{prev} {'+' if up else '−'} {sd} = {ans}."))


MISSING_STORIES = {
    "□ + a = c": "{name} had some marbles, then won {a} more. Now {name} has {c}. How many marbles did {name} have at first?",
    "a + □ = c": "{name} has {a} stickers and gets some more. Now {name} has {c}. How many stickers did {name} get?",
    "□ − a = c": "{name} had some dates and ate {a}. There are {c} left. How many dates were there at first?",
    "a − □ = c": "{name} had {a} balloons and some floated away. {c} are left. How many floated away?",
    "□ × a = c": "Some boxes each hold {a} pencils. There are {c} pencils altogether. How many boxes are there?",
    "a × □ = c": "{a} children each have the same number of cards. There are {c} cards altogether. How many cards does each child have?",
    "□ ÷ a = c": "Some sweets are shared equally between {a} children. Each child gets {c}. How many sweets were there?",
    "a ÷ □ = c": "{a} oranges are packed into bags with {c} in each bag. How many bags are there?",
}


def _missing_num(item_id, mode, rng):
    form = rng.choice(tuple(MISSING_STORIES))
    if form in ("□ + a = c", "a + □ = c"):
        x, a = rng.randint(5, 60), rng.randint(5, 39)
        c = x + a
        wrong, inv = c + a, f"{c} − {a}"
    elif form == "□ − a = c":
        x = rng.randint(20, 99)
        a = rng.randint(5, x - 1)
        c = x - a
        wrong, inv = c - a, f"{c} + {a}"
    elif form == "a − □ = c":
        a = rng.randint(20, 99)
        x = rng.randint(5, a - 1)
        c = a - x
        wrong, inv = a + c, f"{a} − {c}"
    elif form in ("□ × a = c", "a × □ = c"):
        x, a = rng.randint(2, 10), rng.randint(2, 10)
        c = x * a
        wrong, inv = c * a, f"{c} ÷ {a}"
    elif form == "□ ÷ a = c":
        a, c = rng.randint(2, 10), rng.randint(2, 10)
        x = a * c
        wrong, inv = F(c, a), f"{c} × {a}"
    else:
        x, c = rng.randint(2, 10), rng.randint(2, 10)
        a = x * c
        wrong, inv = a * c, f"{a} ÷ {c}"
    eq = form.replace("a", str(a)).replace("c", str(c))
    name = rng.choice(NAMES)
    prompt = MISSING_STORIES[form].format(name=name, a=a, c=c) if mode == "transfer" else f"What number goes in the box? {eq}"
    return dict(family=f"MN:{form}:{a}:{c}", prompt=prompt, answer=x, misconceptions=_nm(x, (wrong, "MISSING_DID_OP")),
                hints=("Think: what number makes the number sentence true?",
                       "Use the inverse (opposite) operation: + and − undo each other; × and ÷ undo each other.",
                       f"Try {inv}."),
                solution=(f"{inv} = {x}.", f"Check: {form.replace('□', str(x)).replace('a', str(a)).replace('c', str(c))}."))


def _seq_nth(item_id, mode, rng):
    a, d = rng.randint(1, 20), rng.randint(2, 9)
    n = rng.randint(10, 60)
    first = ", ".join(str(a + i * d) for i in range(4))
    name = rng.choice(NAMES)
    if rng.random() < 0.65:
        ans = a + (n - 1) * d
        prompt = (f"{name} builds patterns with tiles. Pattern 1 has {a} tiles and each new pattern has {d} more tiles than the one before. "
                  f"How many tiles are in pattern {n}?" if mode == "transfer"
                  else f"The sequence {first}, ... goes up by the same amount each time. What is the {_ordinal(n)} term?")
        return dict(family=f"NTH:T:{a}:{d}:{n}", prompt=prompt, answer=ans,
                    misconceptions=_nm(ans, (n * d, "NTH_NO_START"), (a + n * d, "NTH_OFF_BY_ONE")),
                    hints=(f"The sequence starts at {a} and goes up by {d} each time.",
                           f"To reach term {n} from term 1 you add {d} a total of {n - 1} times (not {n}).",
                           f"Term {n} = {a} + {n - 1} × {d}."),
                    solution=(f"Term {n} = first term + (n − 1) × step.", f"{a} + {n - 1} × {d} = {a} + {(n - 1) * d} = {ans}."))
    V = a + (n - 1) * d
    prompt = (f"{name} builds patterns with tiles. Pattern 1 has {a} tiles and each new pattern adds {d} tiles. "
              f"Which pattern number has {V} tiles?" if mode == "transfer"
              else f"The sequence {first}, ... goes up by the same amount each time. Which term number is {V}?")
    return dict(family=f"NTH:W:{a}:{d}:{n}", prompt=prompt, answer=n,
                misconceptions=_nm(n, (n - 1, "NTH_OFF_BY_ONE"), (F(V, d), "NTH_NO_START")),
                hints=(f"Start from {a} and work out how much has been added to reach {V}.",
                       f"{V} − {a} = {V - a}. How many steps of {d} is that?",
                       "Number of steps + 1 = term number (term 1 has had no steps added)."),
                solution=(f"{V} − {a} = {V - a}.", f"{V - a} ÷ {d} = {n - 1} steps.", f"Term number = {n - 1} + 1 = {n}."))


def _expr_sub(item_id, mode, rng):
    a, b = rng.randint(2, 9), rng.randint(1, 9)
    k, c = rng.randint(2, 9), rng.randint(1, 12)
    forms = ("ka+c", "k(a+c)", "ab", "ka-b", "kb+a", "P=2(l+w)", "cost", "d=st")
    form = rng.choice(forms)
    if mode == "transfer" and form in forms[:5]:
        form = rng.choice(forms[5:])
    name = rng.choice(NAMES)
    if form == "ka+c":
        expr, ans = f"{k}a + {c}", k * a + c
        mis = [(int(f"{k}{a}") + c, "SUB_CONCAT"), (k + a + c, "MUL_ADDED")]
        steps = (f"{k}a means {k} × a = {k} × {a} = {k * a}.", f"{k * a} + {c} = {ans}.")
    elif form == "k(a+c)":
        expr, ans = f"{k}(a + {c})", k * (a + c)
        mis = [(k * a + c, "IGNORED_BRACKETS")]
        steps = (f"Brackets first: a + {c} = {a} + {c} = {a + c}.", f"{k} × {a + c} = {ans}.")
    elif form == "ab":
        expr, ans = "ab", a * b
        mis = [(a + b, "MUL_ADDED"), (int(f"{a}{b}"), "SUB_CONCAT")]
        steps = (f"ab means a × b.", f"{a} × {b} = {ans}.")
    elif form == "ka-b":
        k = max(k, (b // a) + 1)
        expr, ans = f"{k}a − b", k * a - b
        mis = [(int(f"{k}{a}") - b, "SUB_CONCAT")]
        steps = (f"{k}a = {k} × {a} = {k * a}.", f"{k * a} − {b} = {ans}.")
    elif form == "kb+a":
        expr, ans = f"{k}b + a", k * b + a
        mis = [(int(f"{k}{b}") + a, "SUB_CONCAT"), (k * a + b, "SUB_SWAPPED")]
        steps = (f"{k}b = {k} × {b} = {k * b}.", f"{k * b} + {a} = {ans}.")
    if form in forms[:5]:
        prompt = f"If a = {a} and b = {b}, what is the value of {expr}?"
        return dict(family=f"EX:{form}:{a}:{b}:{k}:{c}", prompt=prompt, answer=ans, misconceptions=_nm(ans, *mis),
                    hints=("Replace each letter with its number.", "A number next to a letter means multiply: 3a = 3 × a.",
                           steps[0]),
                    solution=steps)
    if form == "P=2(l+w)":
        l, w = rng.randint(3, 20), rng.randint(2, 15)
        ans = 2 * (l + w)
        prompt = (f"The perimeter of a rectangle is P = 2(l + w). {name}'s garden is {l} m long and {w} m wide. "
                  f"Find P in metres." if mode == "transfer" else
                  f"Use the formula P = 2(l + w) to find P when l = {l} and w = {w}.")
        return dict(family=f"EX:P:{l}:{w}", prompt=prompt, answer=ans,
                    misconceptions=_nm(ans, (2 * l + w, "IGNORED_BRACKETS"), (l * w, "PERIMETER_NOT_AREA")),
                    hints=("Put the numbers in place of the letters.", f"Brackets first: {l} + {w}.", f"Then multiply by 2."),
                    solution=(f"l + w = {l} + {w} = {l + w}.", f"P = 2 × {l + w} = {ans}."))
    if form == "cost":
        p, fee, n = rng.randint(2, 9), rng.randint(1, 5), rng.randint(2, 12)
        ans = p * n + fee
        prompt = (f"A bakery charges C = {p}n + {fee} dinars for n cakes (the {fee} is a delivery fee). {name} orders {n} cakes. "
                  f"How many dinars is C?" if mode == "transfer" else f"Use the formula C = {p}n + {fee} to find C when n = {n}.")
        return dict(family=f"EX:C:{p}:{fee}:{n}", prompt=prompt, answer=ans,
                    misconceptions=_nm(ans, (p * (n + fee), "IGNORED_BRACKETS"), (int(f"{p}{n}") + fee, "SUB_CONCAT")),
                    hints=("Replace n with its number.", f"{p}n means {p} × n.", f"{p} × {n}, then add {fee}."),
                    solution=(f"{p} × {n} = {p * n}.", f"{p * n} + {fee} = {ans}."))
    s, t = rng.randint(3, 15), rng.randint(2, 9)
    ans = s * t
    prompt = (f"Distance = speed × time (d = s × t). {name} cycles at {s} km per hour for {t} hours. How many kilometres is that?"
              if mode == "transfer" else f"Use the formula d = s × t to find d when s = {s} and t = {t}.")
    return dict(family=f"EX:D:{s}:{t}", prompt=prompt, answer=ans, misconceptions=_nm(ans, (s + t, "MUL_ADDED")),
                hints=("Put the numbers in place of the letters.", "d = s × t means multiply speed by time.", f"{s} × {t}."),
                solution=(f"d = {s} × {t} = {ans}.",))


# ======================================================================
# Misconceptions (new codes only)
# ======================================================================
SPACE_MISCONCEPTIONS = {
    "RULER_END_READ": ("You read the number where the object ends, but it doesn't start at 0. Subtract the start number.", "LEN_MEASURE"),
    "RULER_COUNT_MARKS": ("That is one too many: count the spaces between marks, not the marks themselves.", "LEN_MEASURE"),
    "SCALE_STEP_ONE": ("You counted each small mark as 1. Work out what each mark is worth from the labelled numbers.", "MEAS_SCALE"),
    "SCALE_COUNTED_ONES": ("After the last labelled number, each small mark is worth more than 1. Count on in steps.", "MEAS_SCALE"),
    "COINS_NOT_VALUE": ("You counted the coins. The question asks what they are worth: add the value on each coin.", "MONEY_JOD"),
    "COIN_VALUE_MIXED": ("It looks like every coin was counted as 10. Check the value written on each coin.", "MONEY_JOD"),
    "CONVERT_FACTOR": ("Check how many small units make one big unit: 1 m = 100 cm, 1 km = 1000 m, 1 kg = 1000 g, "
                       "1 l = 1000 ml, 1 cm = 10 mm, 1 dinar = 1000 fils.", "MEAS_CONVERT"),
    "CONVERT_DIRECTION": ("Big unit to small unit: multiply. Small unit to big unit: divide.", "MEAS_CONVERT"),
    "MIXED_UNIT_IGNORED": ("The numbers are in different units. Change them into the same unit before adding.", "MEAS_CONVERT"),
    "HANDS_SWAPPED": ("You read the hands the wrong way round. The short hand shows the hour; the long hand shows the minutes.", "TIME_HOUR"),
    "HALF_PAST_NEXT": ("At half past, the short hand has passed the hour but not reached the next one. Read the number it has passed.", "TIME_HOUR"),
    "HALF_OCLOCK_MIX": ("Look at the long hand: pointing to 12 means o'clock, pointing to 6 means half past.", "TIME_HOUR"),
    "TIME_WRONG_WAY": ("Check the direction: later (or after) moves forward in time; earlier moves back.", None),
    "MINUTE_HAND_NUMBER": ("The long hand's number is not the minutes. Each number is 5 minutes, so count in 5s.", "TIME_5MIN"),
    "HOUR_HAND_NEXT": ("The short hand is close to the next number but hasn't reached it yet. Use the hour it has passed.", "TIME_5MIN"),
    "CAL_COUNT_START": ("Don't count the starting day. The first day you count is the day after.", "CALENDAR"),
    "CAL_MONTH_DAYS": ("Check how many days are in that month: April, June, September and November have 30; February has 28 or 29; the rest have 31.", "CALENDAR"),
    "TIME_BASE_100": ("Time doesn't work like ordinary numbers: an hour has 60 minutes, not 100.", "TIME_UNITS"),
    "TIME_NO_CARRY": ("The minutes went past 60. When that happens, move the hour on by one.", "TIME_DURATION"),
    "TIME_FACTOR": ("Check the fact you used: 1 week = 7 days and 1 day = 24 hours.", "TIME_UNITS"),
    "H24_NO_ADD12": ("For afternoon and evening (pm) times, add 12 to the hour.", "TIME_24H"),
    "H24_ADD10": ("Add 12, not 10, to change a pm hour into 24-hour time.", "TIME_24H"),
    "H24_AM_PM": ("Check am and pm: hours before 12 in 24-hour time are morning (am); 12 and after are pm.", "TIME_24H"),
    "H24_SUB10": ("Subtract 12, not 10, to change a 24-hour time after midday into a pm time.", "TIME_24H"),
    "SIDES_MISCOUNT": ("Count the sides again: put a finger on one corner and go round once, counting each side once.", "SHAPE_2D"),
    "SQUARE_RECT": ("A square has all four sides the same length. This shape has two long sides and two short sides.", "SHAPE_2D"),
    "LEFT_RIGHT_SWAP": ("That is on the other side. Check which hand is your left and which is your right.", "POSITION"),
    "ABOVE_BELOW_SWAP": ("Above means higher up; below means lower down. Check the shelf again.", "POSITION"),
    "TURN_DIRECTION": ("You turned the other way. Clockwise goes the same way as a clock's hands.", "POSITION"),
    "TURN_SIZE": ("Check the size of the turn: a quarter turn is one step round, a half turn is two.", "POSITION"),
    "SHAPE_2D_FOR_3D": ("That is the name of a flat shape. Solid shapes have their own names, like cube, cylinder or sphere.", "SHAPE_3D"),
    "CUBE_CUBOID": ("A cube has all square faces, all the same size. If some faces are longer rectangles, it is a cuboid.", "SHAPE_3D"),
    "PYRAMID_PRISM": ("A pyramid's faces meet at a point at the top. A prism has the same shape at both ends.", "SHAPE_3D"),
    "VISIBLE_FACES_ONLY": ("Don't forget the parts you can't see at the back and underneath.", "SHAPE_3D"),
    "FEV_MIX": ("Faces are flat surfaces, edges are where two faces meet, and vertices are corners. Check which one the question asks for.", "SHAPE_3D"),
    "RECT_DIAGONAL_SYM": ("A rectangle's diagonal cuts it into two equal halves, but they don't match when folded. It is not a mirror line.", "SYMMETRY"),
    "SYM_NOT_MIRROR": ("Fold it in your mind: one half must land exactly on top of the other, like a mirror image.", "SYMMETRY"),
    "SYM_TILTED_LINE": ("A line of symmetry can be slanted. Imagine folding along the slanted line.", "SYMMETRY"),
    "SYM_MISSED_LINES": ("There are more fold lines. Try slanted lines too, through corners and through the middles of sides.", "SYMMETRY"),
    "ACUTE_OBTUSE_SWAP": ("Acute angles are smaller than a right angle; obtuse angles are bigger. Compare with a paper corner.", "ANGLE_TYPE"),
    "ANGLE_COMPARE_RIGHT": ("Compare carefully with a right angle (a square corner): is it smaller, exactly the same, or bigger?", "ANGLE_TYPE"),
    "PERP_ANY_CROSS": ("Crossing lines are only perpendicular if they make a right angle (square corner).", "LINES_PP"),
    "PERP_TILTED": ("Perpendicular lines can be slanted. Check the angle between them: it is a right angle.", "LINES_PP"),
    "PARALLEL_TILTED": ("Parallel lines can be slanted. They go in exactly the same direction and never meet.", "LINES_PP"),
    "PARALLEL_NOT_TOUCHING": ("These lines don't touch yet, but if you made them longer they would meet. Parallel lines never meet.", "LINES_PP"),
    "PROTRACTOR_SCALE": ("You read the other scale. Start from the 0 that lies on one arm of the angle and use that scale.", "ANGLE_MEASURE"),
    "COORD_SWAP": ("Coordinates go (across, up): the x-coordinate first, then the y-coordinate.", "COORD_READ"),
    "COORD_OFF_BY_ONE": ("Start counting from 0 at the corner where the axes meet, and count the lines, not the squares.", "COORD_READ"),
    "ANGLE_SUM_WRONG": ("Check which total to use: 180° on a straight line or in a triangle, 360° around a point, 90° in a right angle.", "ANGLE_CALC"),
    "ANGLE_ONE_ONLY": ("You took away only one of the known angles. Subtract all the angles you know.", "ANGLE_CALC"),
    "TRANSLATE_SWAP": ("Left and right change the x-coordinate; up and down change the y-coordinate. Check which is which.", "TRANSLATE"),
    "TRANSLATE_DIRECTION": ("Check the direction: right and up add; left and down subtract.", "TRANSLATE"),
    "PERIM_COUNTED_SQUARES": ("You counted squares along the edge. Perimeter counts the outside edges: corner squares have more than one.", "AREA_COUNT"),
    "COMPOUND_BOUNDING_BOX": ("That is the area of the whole big rectangle. Take away the missing corner.", "AREA_COMPOUND"),
    "PERIM_MISSING_SIDES": ("Two sides have no labels, but they still count. Work them out and add all six sides.", "AREA_COMPOUND"),
    "TRI_NO_HALF": ("That is the area of the whole rectangle. A triangle is half of it: divide by 2.", "AREA_TRIANGLE"),
    "AREA_SLANT_SIDE": ("Use the height that makes a right angle with the base (the dashed line), not the sloping side.", "AREA_TRIANGLE"),
    "PARA_HALVED": ("A parallelogram is not halved: its area is base × height, like a rectangle.", "AREA_TRIANGLE"),
    "VOLUME_ADDED": ("Volume multiplies the three measurements: length × width × height.", "VOLUME_CUBOID"),
    "VOLUME_ONE_LAYER": ("That is just one layer (one face). Multiply by the third measurement too.", "VOLUME_CUBOID"),
    "TALLY_GATE_AS_ONE": ("Each tally group with a line across is worth 5, not 1.", "STAT_TALLY"),
    "TALLY_GATE_FOUR": ("The line across a tally group is the 5th mark. Each group is worth 5.", "STAT_TALLY"),
    "MOST_LEAST_SWAP": ("Check the question: most is the biggest; least is the smallest.", None),
    "DIFF_GAVE_VALUE": ("That is one of the values. 'How many more' asks for the difference: subtract.", None),
    "PICTO_KEY_IGNORED": ("You counted the pictures. Use the key: each picture stands for more than one.", "STAT_PICTO"),
    "PICTO_HALF_AS_WHOLE": ("Half a picture is worth half the key, not a whole one.", "STAT_PICTO"),
    "BAR_SCALE_ONE": ("You counted the grid lines. Check the scale: each line is worth more than 1.", "STAT_BAR"),
    "MODE_GAVE_COUNT": ("That is how many times it appears. The mode is the value itself.", "STAT_AVG"),
    "MEDIAN_UNSORTED": ("Put the numbers in order first, then find the middle one.", "STAT_AVG"),
    "MEDIAN_EVEN_ONE": ("With an even number of values there are two middle ones: the median is halfway between them.", "STAT_AVG"),
    "RANGE_GAVE_MAX": ("That is the largest value. The range is largest − smallest.", "STAT_AVG"),
    "RANGE_UNSORTED": ("Use the largest and smallest values, not the first and last in the list.", "STAT_AVG"),
    "MEAN_NO_DIVIDE": ("That is the total. Now divide it by how many values there are.", "STAT_AVG"),
    "MEAN_WRONG_COUNT": ("Count the values again: divide the total by exactly how many there are.", "STAT_AVG"),
    "UNLIKELY_NOT_IMPOSSIBLE": ("There is at least one, so it can happen. It is not impossible, just unlikely.", "PROB_LANG"),
    "LIKELY_NOT_CERTAIN": ("Not all of them are that colour, so it is not certain, just likely.", "PROB_LANG"),
    "PROB_ZERO": ("There are none of that colour, so it cannot happen at all: impossible.", "PROB_LANG"),
    "CERTAIN_ALL": ("Every one is that colour, so it will certainly happen.", "PROB_LANG"),
    "PROB_MOST_NOT_LIKELY": ("It has more than any other single colour, but compare it with all the others together: is it more than half?", "PROB_LANG"),
    "EVEN_HALF": ("Compare with exactly half: less than half is unlikely, exactly half is even chance, more than half is likely.", "PROB_LANG"),
    "PATTERN_REPEAT_LAST": ("That is the last one shown again. Find the repeating part and see what comes after it.", "PATTERN_REPEAT"),
    "PATTERN_RESTART": ("The pattern doesn't start again just because the picture ends. Carry on from the last one.", "PATTERN_REPEAT"),
    "PATTERN_POSITION_SLIP": ("You are one place out. Number the shapes carefully, starting from 1.", "PATTERN_REPEAT"),
    "SEQ_STEP_ONE": ("The numbers don't go up or down by 1. Find the size of each step first.", "SEQ_STEP"),
    "SEQ_DIRECTION": ("Check the direction: are the numbers getting bigger or smaller?", "SEQ_STEP"),
    "MISSING_DID_OP": ("You used the sign you could see. To find the missing number, use the opposite operation.", "MISSING_NUM"),
    "NTH_NO_START": ("Don't forget where the sequence starts: the first term is not the step size.", "SEQ_NTH"),
    "NTH_OFF_BY_ONE": ("You are one step out. Term 1 has had no steps added, so term n has had n − 1 steps.", "SEQ_NTH"),
    "SUB_CONCAT": ("3a means 3 × a, not 3 written next to a. Multiply.", "EXPR_SUB"),
    "SUB_SWAPPED": ("Check which letter has which value before you substitute.", "EXPR_SUB"),
}


# ======================================================================
# Skill graph (new skills)
# ======================================================================
def _S(code, title, band, prereqs, summary, teach, fn):
    return Skill(code, title, band, tuple(prereqs), summary, tuple(teach), SRC, _gen(fn))


SPACE_SKILLS = (
    # --- Grade 1 (early)
    _S("LEN_MEASURE", "Measuring length in centimetres", "early", ("M20-N4S",), "Use a ruler and compare lengths.",
       ("Line the object up with 0 on the ruler, or subtract the start from the end.", "Count the spaces, not the marks."), _len_measure),
    _S("TIME_HOUR", "O'clock and half past", "early", ("M20-N1",), "Read the time to the hour and half hour.",
       ("The short hand shows the hour; the long hand shows the minutes.", "Long hand on 12: o'clock. Long hand on 6: half past."), _time_hour),
    _S("SHAPE_2D", "Naming flat shapes", "early", ("M20-N1",), "Circles, triangles, squares, rectangles, pentagons, hexagons.",
       ("Count the straight sides and corners.", "Turning a shape does not change its name."), _shape_2d),
    _S("POSITION", "Position and direction", "early", (), "Left, right, above, below and turning.",
       ("Left and right are as you look at the picture.", "Clockwise is the way a clock's hands turn: a quarter turn is one step round."), _position),
    _S("STAT_TALLY", "Tally charts and tables", "early", ("M20-N4A",), "Read tallies and simple tables; compare counts.",
       ("A tally group with a line across is 5.", "'How many more' means find the difference."), _stat_tally),
    _S("PATTERN_REPEAT", "Repeating patterns", "early", ("M20-N1",), "Find the repeating part and continue it.",
       ("Find the part that repeats.", "Keep going from the last one shown."), _pattern_repeat),
    # --- Grade 2 (early)
    _S("MEAS_SCALE", "Reading scales (ml, g, kg)", "early", ("LEN_MEASURE",), "Read jugs and weighing scales with steps of 2, 5, 10 and more.",
       ("Work out what each small mark is worth from the labelled numbers.", "Count on from the last labelled number."), _meas_scale),
    _S("MONEY_JOD", "Money: piastres and dinars", "early", ("M20-N4A",), "Count coins and find change in piastres.",
       ("1 dinar = 100 piastres. Half a dinar = 50 piastres; a quarter dinar = 25 piastres.", "Count the value of each coin, biggest first."), _money_jod),
    _S("TIME_5MIN", "Telling time to 5 minutes", "early", ("TIME_HOUR",), "Read analogue clocks in 5-minute steps.",
       ("Each number on the clock is 5 more minutes after 12.", "The short hand shows the hour it has just passed."), _time_5min),
    _S("CALENDAR", "Days, weeks and months", "early", ("M20-N4A",), "Use a calendar: count days, days of the week, month lengths.",
       ("7 days in a week; months have 28 to 31 days.", "When counting days from today, start with tomorrow."), _calendar),
    _S("SHAPE_3D", "Solid shapes", "early", ("SHAPE_2D",), "Name cubes, cuboids, cylinders, cones, spheres, pyramids and prisms.",
       ("Faces are flat surfaces, edges are where faces meet, vertices are corners.", "A cube has 6 faces, 12 edges and 8 vertices."), _shape_3d),
    _S("SYMMETRY", "Lines of symmetry", "early", ("SHAPE_2D",), "Decide whether a fold line makes matching halves.",
       ("A line of symmetry is a fold line where both halves match exactly.", "Mirror lines can be vertical, horizontal or slanted."), _symmetry),
    _S("STAT_PICTO", "Pictograms", "early", ("STAT_TALLY",), "Read pictograms where one picture stands for several.",
       ("Read the key first.", "Half a picture is half the key."), _stat_picto),
    _S("SEQ_STEP", "Number sequences", "early", ("M20-N4A", "M20-N4S"), "Count on and back in steps of 2, 3, 4, 5 and 10.",
       ("Find the step between one number and the next.", "Check whether the numbers go up or down."), _seq_step),
    # --- Grade 3 (core)
    _S("MEAS_CONVERT", "Metric units and conversions", "core", ("MEAS_SCALE", "MUL"), "Change between mm, cm, m, km, g, kg, ml and l.",
       ("1 m = 100 cm, 1 cm = 10 mm, 1 km = 1000 m, 1 kg = 1000 g, 1 l = 1000 ml.", "Big to small: multiply. Small to big: divide."), _meas_convert),
    _S("MONEY_CHANGE", "Dinars and fils", "core", ("MONEY_JOD", "PV3"), "Convert, add and give change with dinars and fils.",
       ("1 dinar = 1000 fils.", "Change all amounts into fils before adding or subtracting."), _money_change),
    _S("TIME_DURATION", "How long does it take?", "core", ("TIME_5MIN",), "Find durations and end times in minutes.",
       ("An hour has 60 minutes, not 100.", "Count on to the next o'clock, then on to the end time."), _time_duration),
    _S("ANGLE_TYPE", "Acute, right and obtuse angles", "core", ("SHAPE_2D",), "Compare angles with a right angle.",
       ("A right angle is a square corner: 90°.", "Acute is smaller than 90°; obtuse is between 90° and 180°."), _angle_type),
    _S("AREA_COUNT", "Area and perimeter on squared paper", "core", ("SHAPE_2D", "M20-N4A"), "Count squares for area; count edges for perimeter.",
       ("Area: count the squares inside.", "Perimeter: count the unit edges all the way around."), _area_count),
    _S("STAT_BAR", "Bar charts", "core", ("STAT_PICTO",), "Read bar charts with scales in 2s, 5s, 10s and 20s.",
       ("Work out what each grid line is worth.", "Read across from the top of the bar."), _stat_bar),
    _S("MISSING_NUM", "Missing-number problems", "core", ("DIV", "M20-N4S"), "Find the missing number using inverse operations.",
       ("+ and − undo each other; × and ÷ undo each other.", "Check by putting your number back in."), _missing_num),
    # --- Grade 4 (core)
    _S("TIME_UNITS", "Units of time", "core", ("TIME_DURATION", "MUL"), "Convert between seconds, minutes, hours, days, weeks, months and years.",
       ("60 seconds = 1 minute; 60 minutes = 1 hour; 24 hours = 1 day.", "7 days = 1 week; 12 months = 1 year."), _time_units),
    _S("TIME_24H", "The 24-hour clock", "core", ("TIME_DURATION",), "Change between 12-hour (am/pm) and 24-hour times.",
       ("pm hours: add 12 to get 24-hour time.", "24-hour hours above 12: subtract 12 and use pm."), _time_24h),
    _S("LINES_PP", "Parallel and perpendicular lines", "core", ("ANGLE_TYPE",), "Recognise parallel and perpendicular lines.",
       ("Parallel lines never meet.", "Perpendicular lines meet at a right angle."), _lines_pp),
    _S("ANGLE_MEASURE", "Measuring angles with a protractor", "core", ("ANGLE_TYPE",), "Read angles in degrees on a protractor.",
       ("Put the centre on the corner and one arm along 0.", "Use the scale that starts at 0 on that arm."), _angle_measure),
    _S("COORD_READ", "Coordinates", "core", ("POSITION",), "Read and find points in the first quadrant.",
       ("Coordinates are (across, up): x first, then y.", "Start counting at 0 where the axes meet."), _coord_read),
    _S("AREA_COMPOUND", "Area and perimeter of L-shapes", "core", ("AREA", "AREA_COUNT"), "Split compound shapes into rectangles.",
       ("Split into rectangles, or subtract the missing corner.", "Work out unlabelled sides before finding the perimeter."), _area_compound),
    _S("PROB_LANG", "How likely is it?", "core", ("STAT_TALLY",), "Use impossible, unlikely, even chance, likely and certain.",
       ("None: impossible. All: certain. Exactly half: even chance.", "Compare the number you want with half of the total."), _prob_lang),
    # --- Grade 5 (advanced)
    _S("MEAS_CONVERT_DEC", "Converting units with decimals", "advanced", ("MEAS_CONVERT", "DEC_ADD"), "Convert measures written as decimals.",
       ("× 10, 100, 1000 moves digits 1, 2, 3 places to the left.", "2.5 km = 2500 m; 750 g = 0.75 kg."), _meas_convert_dec),
    _S("ANGLE_CALC", "Calculating angles", "advanced", ("ANGLE_MEASURE",), "Find missing angles on a line, around a point, in a triangle.",
       ("On a straight line: 180°. Around a point: 360°.", "Inside a triangle: 180°."), _angle_calc),
    _S("TRANSLATE", "Translation on a grid", "advanced", ("COORD_READ",), "Slide points and shapes and find new coordinates.",
       ("Right/left changes x; up/down changes y.", "A translation slides without turning."), _translate),
    _S("AREA_TRIANGLE", "Area of triangles and parallelograms", "advanced", ("AREA",), "Use base and perpendicular height.",
       ("Parallelogram: base × height.", "Triangle: base × height ÷ 2."), _area_triangle),
    _S("STAT_LINE", "Line graphs", "advanced", ("STAT_BAR",), "Read values and changes from line graphs.",
       ("Check the scale on the side.", "A rising line means the value is increasing."), _stat_line),
    _S("SEQ_NTH", "Sequence rules and the nth term", "advanced", ("SEQ_STEP", "MUL"), "Find any term of a sequence that goes up in equal steps.",
       ("Term n = first term + (n − 1) × step.", "Term 1 has had no steps added."), _seq_nth),
    # --- Grade 6 (advanced)
    _S("VOLUME_CUBOID", "Volume of cuboids", "advanced", ("AREA",), "Count cubes and use length × width × height.",
       ("Volume = length × width × height.", "Volume is measured in cubic units, like cm³."), _volume_cuboid),
    _S("STAT_AVG", "Mean, median, mode and range", "advanced", ("STAT_BAR", "DIV"), "Summarise a set of data with averages and range.",
       ("Mean: total ÷ number of values. Median: middle value in order.", "Mode: most common value. Range: largest − smallest."), _stat_avg),
    _S("EXPR_SUB", "Expressions and formulas", "advanced", ("ORD_OPS", "MISSING_NUM"), "Substitute numbers into expressions and formulas.",
       ("3a means 3 × a.", "Brackets first, then × and ÷, then + and −."), _expr_sub),
)
SPACE_SKILL_CODES = tuple(s.code for s in SPACE_SKILLS)


# ======================================================================
# Curriculum units (contract v0.3)
# ======================================================================
def _U(g, n, strand, title, summary, codes):
    return {"id": f"MA-G{g}-S{n:02d}", "grade": g, "strand": strand, "title": title, "summary": summary,
            "refs": [f"skill:{c}" for c in codes]}


SPACE_CURRICULUM = [
    _U(1, 1, "Measurement", "Measuring length", "Measure and compare things with a ruler.", ["LEN_MEASURE"]),
    _U(1, 2, "Time", "O'clock and half past", "Read clocks to the hour and half hour.", ["TIME_HOUR"]),
    _U(1, 3, "Geometry", "Shapes and where things are", "Name flat shapes and describe where things are.", ["SHAPE_2D", "POSITION"]),
    _U(1, 4, "Statistics", "Tally charts", "Count with tally marks and read simple tables.", ["STAT_TALLY"]),
    _U(1, 5, "Algebra", "Repeating patterns", "Spot what repeats and say what comes next.", ["PATTERN_REPEAT"]),
    _U(2, 1, "Measurement", "Scales and money", "Read jugs and scales, and count piastres.", ["MEAS_SCALE", "MONEY_JOD"]),
    _U(2, 2, "Time", "Clocks and calendars", "Tell the time to 5 minutes and use a calendar.", ["TIME_5MIN", "CALENDAR"]),
    _U(2, 3, "Geometry", "Solid shapes and symmetry", "Name solid shapes and find lines of symmetry.", ["SHAPE_3D", "SYMMETRY"]),
    _U(2, 4, "Statistics", "Pictograms", "Read pictograms where one picture stands for several.", ["STAT_PICTO"]),
    _U(2, 5, "Algebra", "Number sequences", "Count on and back in equal steps.", ["SEQ_STEP"]),
    _U(3, 1, "Measurement", "Metric units and money", "Change between units and work with dinars and fils.", ["MEAS_CONVERT", "MONEY_CHANGE"]),
    _U(3, 2, "Time", "How long does it take?", "Work out how long things last and when they end.", ["TIME_DURATION"]),
    _U(3, 3, "Geometry", "Angles", "Sort angles into acute, right and obtuse.", ["ANGLE_TYPE"]),
    _U(3, 4, "Area, perimeter and volume", "Counting squares", "Find area and perimeter on squared paper.", ["AREA_COUNT"]),
    _U(3, 5, "Statistics", "Bar charts", "Read bar charts with different scales.", ["STAT_BAR"]),
    _U(3, 6, "Algebra", "Missing numbers", "Find missing numbers using the opposite operation.", ["MISSING_NUM"]),
    _U(4, 1, "Time", "Time units and the 24-hour clock", "Convert units of time and read 24-hour times.", ["TIME_UNITS", "TIME_24H"]),
    _U(4, 2, "Geometry", "Lines and measuring angles", "Spot parallel and perpendicular lines and use a protractor.",
       ["LINES_PP", "ANGLE_MEASURE"]),
    _U(4, 3, "Geometry", "Coordinates", "Read and find points on a grid.", ["COORD_READ"]),
    _U(4, 4, "Area, perimeter and volume", "Area and perimeter of rectangles", "Calculate area and perimeter, including L-shapes.",
       ["AREA", "AREA_COMPOUND"]),
    _U(4, 5, "Statistics", "Chance", "Describe how likely something is.", ["PROB_LANG"]),
    _U(5, 1, "Measurement", "Converting with decimals", "Convert measures that use decimals.", ["MEAS_CONVERT_DEC"]),
    _U(5, 2, "Geometry", "Calculating angles", "Find missing angles using angle facts.", ["ANGLE_CALC"]),
    _U(5, 3, "Geometry", "Translation", "Slide points on a coordinate grid.", ["TRANSLATE"]),
    _U(5, 4, "Area, perimeter and volume", "Triangles and parallelograms", "Find areas using base and height.", ["AREA_TRIANGLE"]),
    _U(5, 5, "Statistics", "Line graphs", "Read values and changes from line graphs.", ["STAT_LINE"]),
    _U(5, 6, "Algebra", "Sequence rules", "Find any term of a sequence.", ["SEQ_NTH"]),
    _U(6, 1, "Area, perimeter and volume", "Volume of cuboids", "Find volume by counting cubes and multiplying.", ["VOLUME_CUBOID"]),
    _U(6, 2, "Statistics", "Averages", "Find the mean, median, mode and range.", ["STAT_AVG"]),
    _U(6, 3, "Algebra", "Expressions and formulas", "Substitute numbers into expressions and formulas.", ["EXPR_SUB"]),
    _U(6, 4, "Algebra", "Equations", "Solve one-step and two-step equations.", ["ALG1", "ALG2"]),
]


# ======================================================================
# Choice checking (checker.check only handles engine choice items)
# ======================================================================
def check_choice(item, response):
    """Check a non-engine choice item. ``response`` is the posted dict (uses ``choice``)."""
    from .checker import Result
    from .skills import MISCONCEPTIONS
    choice = response.get("choice") if isinstance(response, dict) else None
    if not isinstance(choice, str) or choice not in {v for v, _ in item.choices}:
        return Result("invalid", message="Please choose one of the answers.")
    if choice == item.answer_choice:
        return Result("correct", message="Correct!")
    catalogue = {**MISCONCEPTIONS, **SPACE_MISCONCEPTIONS}
    for wrong, code in item.misconceptions:
        if wrong == choice:
            message, remediation = catalogue.get(code, catalogue["UNKNOWN_ERROR"])
            return Result("incorrect", code, message, remediation)
    message, remediation = catalogue["UNKNOWN_ERROR"]
    return Result("incorrect", "UNKNOWN_ERROR", message, remediation)
