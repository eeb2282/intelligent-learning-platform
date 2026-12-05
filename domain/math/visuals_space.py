"""Server-side SVG renderers for the measurement, time, geometry, area/volume,
statistics and algebra visuals (see ``skills_space``).

Rules followed by every renderer:
* numbers are coerced with ``float``/``int`` before they reach the markup and all
  text is passed through ``html.escape``; colours come from a fixed palette;
* no ``<script>``, no external resources and no ``style`` attributes (the site's
  CSP forbids inline styles); only SVG presentation attributes and class names;
* the value being asked about is never printed (clocks have no digital read-out,
  asked-for angles are marked "?", bar values are not written on the bars, and
  aria-labels are generic).

``render(visual)`` dispatches on ``visual["type"]``; ``SPACE_VISUAL_TYPES`` lists
the types handled here so ``visuals.render`` can delegate to this module.
"""
from html import escape
from math import cos, radians, sin, sqrt

INK = "#1f2937"
SOFT = "#64748b"
GRID = "#d6dde6"
BLUE = "#2563eb"
FILL = "#bfdbfe"
WARM = "#f59e0b"
RED = "#dc2626"
PAPER = "#ffffff"
PALETTE = {
    "red": "#dc2626", "blue": "#2563eb", "yellow": "#eab308", "green": "#16a34a", "purple": "#7c3aed",
    "orange": "#ea580c", "pink": "#db2777", "brown": "#92400e", "grey": "#6b7280", "white": "#f8fafc",
}


# ------------------------------------------------------------------ helpers
def _num(v):
    x = float(v)
    if x != x or x in (float("inf"), float("-inf")):
        raise ValueError("bad number in visual")
    if x == int(x):
        return str(int(x))
    return f"{x:.2f}".rstrip("0").rstrip(".")


def _col(name, default=BLUE):
    return PALETTE.get(str(name), default)


def _svg(w, h, body, label):
    return (f'<svg viewBox="0 0 {_num(w)} {_num(h)}" role="img" aria-label="{escape(str(label))}" '
            f'class="mvis sv" xmlns="http://www.w3.org/2000/svg">{body}</svg>')


def _text(x, y, s, size=14, anchor="middle", fill=INK, weight=None, cls="sv-t", rotate=None):
    extra = f' font-weight="{weight}"' if weight else ""
    if rotate is not None:
        extra += f' transform="rotate({_num(rotate)} {_num(x)} {_num(y)})"'
    return (f'<text x="{_num(x)}" y="{_num(y)}" font-size="{_num(size)}" text-anchor="{anchor}" fill="{fill}" '
            f'font-family="sans-serif" class="{cls}"{extra}>{escape(str(s))}</text>')


def _line(x1, y1, x2, y2, stroke=INK, width=2, dash=False, cls="sv-l"):
    d = ' stroke-dasharray="6 5"' if dash else ""
    return (f'<line x1="{_num(x1)}" y1="{_num(y1)}" x2="{_num(x2)}" y2="{_num(y2)}" stroke="{stroke}" '
            f'stroke-width="{_num(width)}" stroke-linecap="round" class="{cls}"{d}/>')


def _poly(points, fill=FILL, stroke=INK, width=2, cls="sv-p", closed=True, dash=False):
    pts = " ".join(f"{_num(x)},{_num(y)}" for x, y in points)
    tag = "polygon" if closed else "polyline"
    d = ' stroke-dasharray="6 5"' if dash else ""
    return (f'<{tag} points="{pts}" fill="{fill if closed else "none"}" stroke="{stroke}" stroke-width="{_num(width)}" '
            f'stroke-linejoin="round" class="{cls}"{d}/>')


def _rect(x, y, w, h, fill=FILL, stroke=INK, width=1.5, cls="sv-r", rx=0, dash=False):
    d = ' stroke-dasharray="6 5"' if dash else ""
    r = f' rx="{_num(rx)}"' if rx else ""
    return (f'<rect x="{_num(x)}" y="{_num(y)}" width="{_num(w)}" height="{_num(h)}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{_num(width)}" class="{cls}"{r}{d}/>')


def _circle(cx, cy, r, fill=FILL, stroke=INK, width=1.5, cls="sv-c", dash=False):
    d = ' stroke-dasharray="6 5"' if dash else ""
    return (f'<circle cx="{_num(cx)}" cy="{_num(cy)}" r="{_num(r)}" fill="{fill}" stroke="{stroke}" '
            f'stroke-width="{_num(width)}" class="{cls}"{d}/>')


def _path(d, fill="none", stroke=INK, width=2, cls="sv-path", dash=False):
    dd = ' stroke-dasharray="6 5"' if dash else ""
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{_num(width)}" class="{cls}"{dd}/>'


def _polar(cx, cy, r, deg):
    """Point at ``deg`` degrees anticlockwise from 'east' (maths convention, SVG y down)."""
    a = radians(deg)
    return cx + r * cos(a), cy - r * sin(a)


def _arc(cx, cy, r, a1, a2):
    """Anticlockwise arc from angle a1 to a2 (degrees, maths convention)."""
    x1, y1 = _polar(cx, cy, r, a1)
    x2, y2 = _polar(cx, cy, r, a2)
    large = 1 if (a2 - a1) % 360 > 180 else 0
    return f"M {_num(x1)} {_num(y1)} A {_num(r)} {_num(r)} 0 {large} 0 {_num(x2)} {_num(y2)}"


# ------------------------------------------------------------------ measurement
def ruler(max_, start, end, unit="cm", label=""):
    max_, start, end = int(max_), float(start), float(end)
    s = min(40.0, 600.0 / max_)
    x0 = 30
    width = max_ * s
    out = [_rect(x0 - 12, 70, width + 24, 50, fill="#fef3c7", stroke=INK, cls="sv-ruler", rx=4)]
    for i in range(max_ + 1):
        x = x0 + i * s
        out.append(_line(x, 70, x, 88, width=1.5))
        out.append(_text(x, 108, i, size=12))
        if i < max_:
            out.append(_line(x + s / 2, 70, x + s / 2, 80, width=1))
    out.append(_text(x0 + width + 4, 134, unit, size=12, anchor="end", fill=SOFT))
    xs, xe = x0 + start * s, x0 + end * s
    out.append(_rect(xs, 36, xe - xs, 20, fill=WARM, stroke=INK, rx=6, cls="sv-object"))
    out.append(_line(xs, 56, xs, 70, stroke=SOFT, width=1, dash=True))
    out.append(_line(xe, 56, xe, 70, stroke=SOFT, width=1, dash=True))
    if label:
        out.append(_text((xs + xe) / 2, 28, label, size=13))
    return _svg(x0 + width + 40, 142, "".join(out), "A ruler with an object lying along it")


def measure_scale(style, step, label_every, ticks, value, unit):
    step, label_every, ticks = int(step), int(label_every), int(ticks)
    k = float(value) / step
    top, bottom = 40, 280
    px = (bottom - top) / ticks
    out = []
    if style == "jug":
        out.append(_rect(120, top - 14, 120, bottom - top + 14, fill=PAPER, stroke=INK, width=3, cls="sv-jug"))
        out.append(_path(f"M 240 {top + 10} q 34 10 0 60", stroke=INK, width=5))
        out.append(_rect(122, bottom - k * px, 116, k * px, fill=FILL, stroke="none", width=0, cls="sv-liquid"))
        x_edge = 120
    else:
        out.append(_rect(150, top - 6, 40, bottom - top + 12, fill="#f1f5f9", stroke=INK, width=2, cls="sv-scale"))
        out.append(_rect(130, top - 40, 80, 26, fill=WARM, stroke=INK, rx=4, cls="sv-parcel"))
        y = bottom - k * px
        out.append(_poly([(194, y), (214, y - 9), (214, y + 9)], fill=RED, stroke=RED, cls="sv-pointer"))
        out.append(_line(150, y, 194, y, stroke=RED, width=2))
        x_edge = 150
    for i in range(ticks + 1):
        y = bottom - i * px
        major = i % label_every == 0
        out.append(_line(x_edge, y, x_edge + (22 if major else 12), y, width=2 if major else 1.2))
        if major:
            out.append(_text(x_edge - 8, y + 5, i * step, size=13, anchor="end"))
    out.append(_text(x_edge - 8, top - 22, unit, size=13, anchor="end", fill=SOFT))
    what = "A measuring jug with liquid in it" if style == "jug" else "A weighing scale with a pointer"
    return _svg(290, 300, "".join(out), what)


def coins(values):
    out = []
    per_row = 6
    for i, v in enumerate(values):
        v = int(v)
        r, c = divmod(i, per_row)
        cx, cy = 40 + c * 70, 40 + r * 70
        gold = v >= 25
        out.append(_circle(cx, cy, 30, fill="#e8c766" if gold else "#d1d5db", stroke=INK, width=2, cls="sv-coin"))
        if v == 50:
            out += [_text(cx, cy + 2, "½", size=18, weight="bold"), _text(cx, cy + 16, "dinar", size=10)]
        elif v == 25:
            out += [_text(cx, cy + 2, "¼", size=18, weight="bold"), _text(cx, cy + 16, "dinar", size=10)]
        else:
            out += [_text(cx, cy + 3, v, size=18, weight="bold"), _text(cx, cy + 16, "piastres", size=9)]
    rows = (len(values) + per_row - 1) // per_row
    return _svg(20 + min(len(values), per_row) * 70, 10 + rows * 70, "".join(out), "Coins")


# ------------------------------------------------------------------ time
def clock(times, labels=()):
    out = []
    for i, (h, m) in enumerate(times):
        h, m = int(h), int(m)
        cx, cy = 115 + i * 235, 112
        out.append(_circle(cx, cy, 100, fill=PAPER, stroke=INK, width=4, cls="sv-clock"))
        for t in range(60):
            a = t * 6
            r1 = 86 if t % 5 == 0 else 92
            x1, y1 = cx + r1 * sin(radians(a)), cy - r1 * cos(radians(a))
            x2, y2 = cx + 98 * sin(radians(a)), cy - 98 * cos(radians(a))
            out.append(_line(x1, y1, x2, y2, width=2.5 if t % 5 == 0 else 1))
        for n in range(1, 13):
            a = radians(n * 30)
            out.append(_text(cx + 72 * sin(a), cy - 72 * cos(a) + 7, n, size=19))
        ha = radians(((h % 12) + m / 60) * 30)
        ma = radians(m * 6)
        out.append(_line(cx, cy, cx + 50 * sin(ha), cy - 50 * cos(ha), width=8, cls="sv-hour-hand"))
        out.append(_line(cx, cy, cx + 80 * sin(ma), cy - 80 * cos(ma), width=4, stroke=BLUE, cls="sv-minute-hand"))
        out.append(_circle(cx, cy, 6, fill=INK, stroke=INK))
        if i < len(labels):
            out.append(_text(cx, 236, labels[i], size=15, weight="bold"))
    height = 246 if labels else 226
    return _svg(10 + 235 * len(times), height, "".join(out), "Clock face" if len(times) == 1 else "Clock faces")


WEEK_HEAD = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")


def calendar(month, days, start, marks=()):
    days, start = int(days), int(start) % 7
    marks = {int(m) for m in marks}
    cw, ch = 50, 38
    out = [_text(7 * cw / 2 + 10, 26, month, size=18, weight="bold")]
    for i, d in enumerate(WEEK_HEAD):
        out.append(_text(10 + i * cw + cw / 2, 56, d, size=12, fill=SOFT))
    for d in range(1, days + 1):
        idx = start + d - 1
        r, c = divmod(idx, 7)
        x, y = 10 + c * cw, 64 + r * ch
        out.append(_rect(x, y, cw, ch, fill=PAPER, stroke=GRID, width=1, cls="sv-cal-cell"))
        if d in marks:
            out.append(_circle(x + cw / 2, y + ch / 2, 16, fill="#fee2e2", stroke=RED, width=2))
        out.append(_text(x + cw / 2, y + ch / 2 + 5, d, size=14))
    rows = (start + days + 6) // 7
    return _svg(20 + 7 * cw, 74 + rows * ch, "".join(out), "A calendar page")


def compass(facing):
    dirs = {"north": 90, "east": 0, "south": 270, "west": 180}
    out = [_circle(130, 130, 100, fill=PAPER, stroke=INK, width=2, cls="sv-compass")]
    for name, a in dirs.items():
        x, y = _polar(130, 130, 116, a)
        out.append(_text(x, y + 6, name[0].upper(), size=18, weight="bold"))
        x1, y1 = _polar(130, 130, 92, a)
        x2, y2 = _polar(130, 130, 100, a)
        out.append(_line(x1, y1, x2, y2, width=2))
    a = dirs.get(str(facing), 90)
    tip = _polar(130, 130, 80, a)
    left = _polar(130, 130, 18, a + 140)
    right = _polar(130, 130, 18, a - 140)
    out.append(_poly([tip, left, (130, 130), right], fill=RED, stroke=RED, cls="sv-arrow"))
    out.append(_circle(130, 130, 7, fill=INK, stroke=INK))
    return _svg(260, 260, "".join(out), "A compass with an arrow showing which way the child faces")


# ------------------------------------------------------------------ geometry
def _regular(n, R, cx, cy, start_deg):
    return [(cx + R * cos(radians(start_deg + 360 * i / n)), cy + R * sin(radians(start_deg + 360 * i / n))) for i in range(n)]


def shape2d_points(shape, rot=0, size=2, kind="eq", aspect=2.0):
    """Vertices of a 2D shape (None for a circle), centred at (120, 120)."""
    cx, cy = 120, 120
    R = 50 + 18 * int(size)
    if shape == "circle":
        return None
    if shape == "triangle":
        if kind == "right":
            pts = [(cx - 0.8 * R, cy + 0.6 * R), (cx + 0.8 * R, cy + 0.6 * R), (cx - 0.8 * R, cy - 0.7 * R)]
        elif kind == "tall":
            pts = [(cx, cy - R), (cx + 0.5 * R, cy + 0.7 * R), (cx - 0.5 * R, cy + 0.7 * R)]
        else:
            pts = _regular(3, R, cx, cy + 0.15 * R, -90)
    elif shape == "square":
        a = 0.7 * R
        pts = [(cx - a, cy - a), (cx + a, cy - a), (cx + a, cy + a), (cx - a, cy + a)]
    elif shape == "rectangle":
        aspect = float(aspect)
        hw, hh = (0.9 * R, 0.9 * R / aspect) if aspect > 1 else (0.9 * R * aspect, 0.9 * R)
        pts = [(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh)]
    elif shape == "pentagon":
        pts = _regular(5, R, cx, cy, -90)
    elif shape == "hexagon":
        pts = _regular(6, R, cx, cy, 0)
    else:
        raise ValueError("unknown shape")
    a = radians(float(rot))
    return [(cx + (x - cx) * cos(a) - (y - cy) * sin(a), cy + (x - cx) * sin(a) + (y - cy) * cos(a)) for x, y in pts]


def shape2d(shape, rot=0, size=2, kind="eq", aspect=2.0):
    pts = shape2d_points(shape, rot, size, kind, aspect)
    if pts is None:
        body = _circle(120, 120, 50 + 18 * int(size), fill=FILL, stroke=INK, width=3, cls="sv-shape")
    else:
        body = _poly(pts, fill=FILL, stroke=INK, width=3, cls="sv-shape")
    return _svg(240, 240, body, "A flat shape")


# Symmetry figures, centred on (130, 120). Lines are given by two points.
_SYM_SHAPES = {
    "square": [(60, 50), (200, 50), (200, 190), (60, 190)],
    "rectangle": [(35, 65), (225, 65), (225, 175), (35, 175)],
    "isosceles": [(130, 30), (180, 205), (80, 205)],
    "equilateral": [(130, 40), (210, 40 + 80 * sqrt(3)), (50, 40 + 80 * sqrt(3))],
    "kite": [(130, 30), (185, 95), (130, 215), (75, 95)],
    "hexagon": _regular(6, 80, 130, 120, 0),
    "pentagon": _regular(5, 85, 130, 125, -90),
    "parallelogram": [(50, 180), (170, 180), (210, 60), (90, 60)],
    "trapezium": [(60, 180), (200, 180), (165, 60), (95, 60)],
}


def symmetry_figure(shape, line=None):
    """Return (points or None for circle, line as (x1, y1, x2, y2) or None)."""
    pts = None if shape == "circle" else [tuple(p) for p in _SYM_SHAPES[shape]]
    cx, cy = (130, 120) if shape != "equilateral" else (130, 40 + 160 / sqrt(3))
    if shape == "isosceles":
        cx, cy = 130, 117.5
    if shape == "kite":
        cx, cy = 130, 122.5
    seg = None
    if line == "vertical":
        seg = (cx, cy - 1, cx, cy + 1)
    elif line == "horizontal":
        seg = (cx - 1, cy, cx + 1, cy)
    elif line == "diagonal":
        if shape == "square":
            seg = (60, 50, 200, 190)
        elif shape == "rectangle":
            seg = (35, 65, 225, 175)
        elif shape == "parallelogram":
            seg = (50, 180, 210, 60)
        elif shape == "hexagon":
            p, q = _SYM_SHAPES["hexagon"][1], _SYM_SHAPES["hexagon"][4]
            seg = (p[0], p[1], q[0], q[1])
        else:  # circle
            seg = (cx - 1, cy - 1, cx + 1, cy + 1)
    elif line == "off":
        seg = (cx + 35, cy - 1, cx + 35, cy + 1)
    return pts, seg


def symmetry_shape(shape, line):
    pts, seg = symmetry_figure(shape, line)
    if pts is None:
        out = [_circle(130, 120, 80, fill=FILL, stroke=INK, width=3, cls="sv-shape")]
    else:
        out = [_poly(pts, fill=FILL, stroke=INK, width=3, cls="sv-shape")]
    if seg:
        x1, y1, x2, y2 = seg
        dx, dy = x2 - x1, y2 - y1
        n = sqrt(dx * dx + dy * dy)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ux, uy = dx / n, dy / n
        out.append(_line(mx - 125 * ux, my - 125 * uy, mx + 125 * ux, my + 125 * uy, stroke=RED, width=3, dash=True,
                         cls="sv-mirror"))
    return _svg(260, 245, "".join(out), "A shape" + (" with a dashed line" if seg else ""))


def solid3d(shape, size=2):
    s = 60 + 15 * int(size)
    cx, cy = 130, 125
    out = []
    dash = dict(stroke=SOFT, width=1.5, dash=True)
    if shape in ("cube", "cuboid"):
        w, h, d = (s, s, s * 0.55) if shape == "cube" else (s * 1.6, s * 0.8, s * 0.45)
        if shape == "cube":
            dx, dy = d * 0.8, -d * 0.6
        else:
            dx, dy = d * 0.9, -d * 0.7
        x0, y0 = cx - (w + dx) / 2, cy + (h - dy) / 2 - h + 10
        F = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]
        B = [(x + dx, y + dy) for x, y in F]
        out.append(_line(B[3][0], B[3][1], B[0][0], B[0][1], **dash))
        out.append(_line(B[3][0], B[3][1], B[2][0], B[2][1], **dash))
        out.append(_line(B[3][0], B[3][1], F[3][0], F[3][1], **dash))
        out.append(_poly([F[0], B[0], B[1], F[1]], fill="#dbeafe", stroke=INK))
        out.append(_poly([F[1], B[1], B[2], F[2]], fill="#93c5fd", stroke=INK))
        out.append(_poly(F, fill=FILL, stroke=INK))
    elif shape == "cylinder":
        rx, ry, h = s * 0.6, s * 0.2, s * 1.2
        top, bot = cy - h / 2, cy + h / 2
        out.append(_path(f"M {_num(cx - rx)} {_num(top)} L {_num(cx - rx)} {_num(bot)} "
                         f"A {_num(rx)} {_num(ry)} 0 0 0 {_num(cx + rx)} {_num(bot)} L {_num(cx + rx)} {_num(top)}",
                         fill=FILL, stroke=INK))
        out.append(_path(f"M {_num(cx - rx)} {_num(bot)} A {_num(rx)} {_num(ry)} 0 0 1 {_num(cx + rx)} {_num(bot)}", **dash))
        out.append(f'<ellipse cx="{_num(cx)}" cy="{_num(top)}" rx="{_num(rx)}" ry="{_num(ry)}" fill="#dbeafe" '
                   f'stroke="{INK}" stroke-width="2" class="sv-c"/>')
    elif shape == "cone":
        rx, ry, h = s * 0.6, s * 0.2, s * 1.3
        bot, apex = cy + h / 2, cy - h / 2
        out.append(_path(f"M {_num(cx - rx)} {_num(bot)} L {_num(cx)} {_num(apex)} L {_num(cx + rx)} {_num(bot)} "
                         f"A {_num(rx)} {_num(ry)} 0 0 1 {_num(cx - rx)} {_num(bot)}", fill=FILL, stroke=INK))
        out.append(_path(f"M {_num(cx - rx)} {_num(bot)} A {_num(rx)} {_num(ry)} 0 0 1 {_num(cx + rx)} {_num(bot)}", **dash))
    elif shape == "sphere":
        r = s * 0.75
        out.append(_circle(cx, cy, r, fill=FILL, stroke=INK, width=2))
        out.append(_path(f"M {_num(cx - r)} {_num(cy)} A {_num(r)} {_num(r * 0.28)} 0 0 0 {_num(cx + r)} {_num(cy)}",
                         stroke=INK, width=1.5))
        out.append(_path(f"M {_num(cx - r)} {_num(cy)} A {_num(r)} {_num(r * 0.28)} 0 0 1 {_num(cx + r)} {_num(cy)}", **dash))
    elif shape == "pyramid":
        w, d = s * 1.3, s * 0.5
        y = cy + s * 0.55
        A, B = (cx - w / 2 - d * 0.4, y), (cx + w / 2 - d * 0.4, y)
        C, D = (B[0] + d * 0.8, y - d * 0.6), (A[0] + d * 0.8, y - d * 0.6)
        P = (cx, cy - s * 0.85)
        out.append(_line(A[0], A[1], D[0], D[1], **dash))
        out.append(_line(D[0], D[1], C[0], C[1], **dash))
        out.append(_line(D[0], D[1], P[0], P[1], **dash))
        out.append(_poly([A, B, P], fill=FILL, stroke=INK))
        out.append(_poly([B, C, P], fill="#93c5fd", stroke=INK))
    elif shape == "prism":
        w, h, dx, dy = s * 0.9, s * 0.8, s * 0.8, -s * 0.45
        x0, y0 = cx - (w + dx) / 2, cy + h / 2 + 10
        T = [(x0, y0), (x0 + w, y0), (x0 + w / 2, y0 - h)]
        Bk = [(x + dx, y + dy) for x, y in T]
        out.append(_line(T[0][0], T[0][1], Bk[0][0], Bk[0][1], **dash))
        out.append(_line(Bk[0][0], Bk[0][1], Bk[1][0], Bk[1][1], **dash))
        out.append(_line(Bk[0][0], Bk[0][1], Bk[2][0], Bk[2][1], **dash))
        out.append(_poly([T[1], Bk[1], Bk[2], T[2]], fill="#93c5fd", stroke=INK))
        out.append(_poly(T, fill=FILL, stroke=INK))
    else:
        raise ValueError("unknown solid")
    return _svg(260, 250, "".join(out), "A solid shape")


POSITION_ICONS = {
    "apple": ("circle", "red"), "ball": ("circle", "blue"), "book": ("rect", "green"), "cup": ("rect", "orange"),
    "drum": ("rect", "purple"), "kite": ("diamond", "pink"), "star": ("diamond", "yellow"), "boat": ("tri", "blue"),
    "hat": ("tri", "brown"), "bell": ("tri", "yellow"), "clock": ("circle", "grey"), "plant": ("tri", "green"),
}


def position_row(rows):
    out = []
    for r, row in enumerate(rows):
        y = 20 + r * 100
        out.append(_line(10, y + 74, 30 + len(row) * 96, y + 74, stroke="#92400e", width=5, cls="sv-shelf"))
        for c, name in enumerate(row):
            x = 30 + c * 96
            shape, colour = POSITION_ICONS.get(str(name), ("circle", "grey"))
            fill = _col(colour)
            cx, cy = x + 40, y + 24
            if shape == "circle":
                out.append(_circle(cx, cy, 18, fill=fill))
            elif shape == "rect":
                out.append(_rect(cx - 18, cy - 16, 36, 32, fill=fill, rx=3))
            elif shape == "diamond":
                out.append(_poly([(cx, cy - 20), (cx + 18, cy), (cx, cy + 20), (cx - 18, cy)], fill=fill))
            else:
                out.append(_poly([(cx, cy - 20), (cx + 20, cy + 16), (cx - 20, cy + 16)], fill=fill))
            out.append(_text(cx, y + 66, name, size=14))
    width = 40 + max(len(r) for r in rows) * 96
    return _svg(width, 30 + len(rows) * 100, "".join(out), "Objects on shelves")


def angle(deg, rot=0, protractor=False, flip=False):
    deg = float(deg)
    if protractor:
        cx, cy, R = 170, 175, 145
        out = [_path(f"M {_num(cx - R)} {_num(cy)} A {_num(R)} {_num(R)} 0 0 1 {_num(cx + R)} {_num(cy)} Z",
                     fill="#eef2ff", stroke=SOFT, width=1.5, cls="sv-protractor")]
        for k in range(0, 181, 5):
            r1 = R - (12 if k % 10 == 0 else 6)
            x1, y1 = _polar(cx, cy, r1, k)
            x2, y2 = _polar(cx, cy, R, k)
            out.append(_line(x1, y1, x2, y2, stroke=SOFT, width=1))
            if k % 10 == 0:
                xo, yo = _polar(cx, cy, R - 24, k)
                xi, yi = _polar(cx, cy, R - 44, k)
                out.append(_text(xo, yo + 4, k, size=10, fill=INK))
                out.append(_text(xi, yi + 4, 180 - k, size=9, fill=SOFT))
        base = 180 if flip else 0
        other = 180 - deg if flip else deg
        bx, by = _polar(cx, cy, R + 12, base)
        ox, oy = _polar(cx, cy, R + 12, other)
        out.append(_line(cx, cy, bx, by, stroke=BLUE, width=4, cls="sv-arm"))
        out.append(_line(cx, cy, ox, oy, stroke=BLUE, width=4, cls="sv-arm"))
        out.append(_circle(cx, cy, 4, fill=INK, stroke=INK))
        return _svg(340, 195, "".join(out), "An angle on a protractor")
    cx, cy, L = 130, 130, 105
    r = float(rot)
    x1, y1 = _polar(cx, cy, L, r)
    x2, y2 = _polar(cx, cy, L, r + deg)
    out = [_line(cx, cy, x1, y1, stroke=INK, width=4, cls="sv-arm"), _line(cx, cy, x2, y2, stroke=INK, width=4, cls="sv-arm"),
           _path(_arc(cx, cy, 30, r, r + deg), stroke=BLUE, width=2.5), _circle(cx, cy, 4, fill=INK, stroke=INK)]
    return _svg(260, 260, "".join(out), "An angle")


def line_pair(lines):
    out = []
    for (x1, y1, x2, y2), col in zip(lines, (BLUE, WARM)):
        out.append(_line(x1, y1, x2, y2, stroke=col, width=5, cls="sv-line"))
    return _svg(240, 240, "".join(out), "Two straight lines")


def coord_grid(size, points=(), polygon=(), closed=False):
    size = int(size)
    c = 30
    ox, oy = 40, 20 + size * c
    out = []
    for i in range(size + 1):
        out.append(_line(ox + i * c, oy, ox + i * c, oy - size * c, stroke=GRID, width=1))
        out.append(_line(ox, oy - i * c, ox + size * c, oy - i * c, stroke=GRID, width=1))
        out.append(_text(ox + i * c, oy + 18, i, size=11))
        if i:
            out.append(_text(ox - 10, oy - i * c + 4, i, size=11, anchor="end"))
    out.append(_line(ox, oy, ox + size * c + 12, oy, width=2))
    out.append(_line(ox, oy, ox, oy - size * c - 12, width=2))
    out.append(_text(ox + size * c + 20, oy + 4, "x", size=13, weight="bold"))
    out.append(_text(ox, oy - size * c - 18, "y", size=13, weight="bold"))
    if polygon:
        pts = [(ox + float(x) * c, oy - float(y) * c) for x, y in polygon]
        out.append(_poly(pts, fill=FILL if closed else "none", stroke=BLUE, width=2.5, closed=closed))
    for x, y, lab in points:
        px, py = ox + float(x) * c, oy - float(y) * c
        out.append(_circle(px, py, 5, fill=RED, stroke=RED))
        out.append(_text(px + 9, py - 8, lab, size=14, anchor="start", weight="bold"))
    return _svg(ox + size * c + 36, oy + 30, "".join(out), "A coordinate grid")


def _triangle_from_angles(A, B):
    C = 180 - A - B
    b = sin(radians(B)) / sin(radians(C))  # side AC with AB = 1
    P = [(0.0, 0.0), (1.0, 0.0), (b * cos(radians(A)), b * sin(radians(A)))]
    xs, ys = [p[0] for p in P], [p[1] for p in P]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    k = min(330 / w, 200 / h)
    return [(35 + (x - min(xs)) * k, 230 - (y - min(ys)) * k) for x, y in P]


def angle_parts(kind, angles, unknown):
    angles = [float(a) for a in angles]
    unknown = int(unknown)
    labels = ["?" if i == unknown else f"{_num(a)}°" for i, a in enumerate(angles)]
    out = []
    if kind == "triangle":
        P = _triangle_from_angles(angles[0], angles[1])
        out.append(_poly(P, fill=FILL, stroke=INK, width=3))
        gx, gy = sum(p[0] for p in P) / 3, sum(p[1] for p in P) / 3
        for (x, y), lab in zip(P, labels):
            dx, dy = gx - x, gy - y
            n = sqrt(dx * dx + dy * dy)
            out.append(_text(x + dx / n * 38, y + dy / n * 38 + 5, lab, size=15, weight="bold"))
        return _svg(400, 260, "".join(out), "A triangle with its angles marked")
    cx, cy = 200, 150 if kind == "line" else 135
    if kind == "line":
        out.append(_line(20, cy, 380, cy, width=3))
    elif kind == "right":
        cx, cy = 80, 220
        out.append(_line(cx, cy, cx + 240, cy, width=3))
        out.append(_line(cx, cy, cx, cy - 190, width=3))
        out.append(_poly([(cx, cy - 16), (cx + 16, cy - 16), (cx + 16, cy)], fill="none", stroke=INK, width=1.5,
                         closed=False))
    bounds = [0.0]
    for a in angles:
        bounds.append(bounds[-1] + a)
    L = 150 if kind == "right" else 140
    for b in bounds[1:-1]:
        x, y = _polar(cx, cy, L, b)
        out.append(_line(cx, cy, x, y, width=3))
    if kind == "point":
        x, y = _polar(cx, cy, L, 0)
        out.append(_line(cx, cy, x, y, width=3))
    for i, a in enumerate(angles):
        mid = bounds[i] + a / 2
        r = 42 if a >= 40 else 70
        out.append(_path(_arc(cx, cy, 26 if kind != "right" else 40, bounds[i] + 2, bounds[i + 1] - 2), stroke=BLUE,
                         width=1.5))
        x, y = _polar(cx, cy, r + (30 if kind == "right" else 0), mid)
        out.append(_text(x, y + 5, labels[i], size=15, weight="bold"))
    out.append(_circle(cx, cy, 4, fill=INK, stroke=INK))
    return _svg(400, 260 if kind != "line" else 200, "".join(out), "Angles meeting at a point" if kind == "point"
                else "Angles on a line" if kind == "line" else "A right angle split into two angles")


# ------------------------------------------------------------------ area, perimeter, volume
def grid_cells(rows, cols, cells):
    rows, cols = int(rows), int(cols)
    s = 34
    out = []
    shaded = {(int(r), int(c)) for r, c in cells}
    for r in range(rows):
        for c in range(cols):
            on = (r, c) in shaded
            out.append(_rect(10 + c * s, 10 + r * s, s, s, fill="#93c5fd" if on else PAPER, stroke=INK if on else GRID,
                             width=1.5 if on else 1, cls="sv-cell"))
    return _svg(20 + cols * s, 20 + rows * s, "".join(out), "A shape drawn on squared paper")


def l_shape(W, H, cw, ch, unit="cm"):
    W, H, cw, ch = float(W), float(H), float(cw), float(ch)
    k = min(300 / W, 210 / H)
    ox, oy = 70, 40

    def p(x, y):
        return ox + x * k, oy + y * k

    pts = [p(0, 0), p(W - cw, 0), p(W - cw, ch), p(W, ch), p(W, H), p(0, H)]
    out = [_poly(pts, fill=FILL, stroke=INK, width=3)]
    x, y = p((W - cw) / 2, 0)
    out.append(_text(x, y - 10, f"{_num(W - cw)} {unit}", size=14))
    x, y = p(W, (ch + H) / 2)
    out.append(_text(x + 8, y + 5, f"{_num(H - ch)} {unit}", size=14, anchor="start"))
    x, y = p(W / 2, H)
    out.append(_text(x, y + 22, f"{_num(W)} {unit}", size=14))
    x, y = p(0, H / 2)
    out.append(_text(x - 8, y + 5, f"{_num(H)} {unit}", size=14, anchor="end"))
    return _svg(ox + W * k + 90, oy + H * k + 40, "".join(out), "A compound shape made of rectangles")


def area_shape(shape, base, height, offset, slant, unit="cm"):
    b, h, off, s = float(base), float(height), float(offset), float(slant)
    span = b + off if shape == "parallelogram" else b
    k = min(320 / span, 190 / h)
    ox, oy = 50, 30

    def p(x, y):
        return ox + x * k, oy + y * k

    if shape == "triangle":
        pts = [p(0, h), p(b, h), p(off, 0)]
    else:
        pts = [p(0, h), p(b, h), p(b + off, 0), p(off, 0)]
    out = [_poly(pts, fill=FILL, stroke=INK, width=3)]
    tx, ty = p(off, 0)
    fx, fy = p(off, h)
    out.append(_line(tx, ty, fx, fy, stroke=RED, width=2, dash=True, cls="sv-height"))
    out.append(_poly([(fx, fy - 12), (fx + 12, fy - 12), (fx + 12, fy)], fill="none", stroke=RED, width=1.5, closed=False))
    out.append(_text(fx + 8, (ty + fy) / 2, f"{_num(h)} {unit}", size=14, anchor="start", fill=RED))
    bx, by = p(b / 2, h)
    out.append(_text(bx, by + 22, f"{_num(b)} {unit}", size=14))
    sx, sy = p(off / 2, h / 2)
    out.append(_text(sx - 10, sy, f"{_num(s)} {unit}", size=14, anchor="end"))
    return _svg(ox + span * k + 70, oy + h * k + 40, "".join(out), "A " + ("triangle" if shape == "triangle"
                                                                          else "parallelogram") + " with measurements")


def cuboid(l, w, h, cubes=False, unit="cm"):
    l, w, h = int(l), int(w), int(h)
    u = min(240 / (l + 0.6 * w), 170 / (h + 0.45 * w), 40)
    dx, dy = 0.6 * u, -0.45 * u
    ox, oy = 50, 30 + w * 0.45 * u
    F = [(ox, oy), (ox + l * u, oy), (ox + l * u, oy + h * u), (ox, oy + h * u)]
    top = [F[0], F[1], (F[1][0] + w * dx, F[1][1] + w * dy), (F[0][0] + w * dx, F[0][1] + w * dy)]
    side = [F[1], (F[1][0] + w * dx, F[1][1] + w * dy), (F[2][0] + w * dx, F[2][1] + w * dy), F[2]]
    out = [_poly(top, fill="#dbeafe"), _poly(side, fill="#93c5fd"), _poly(F, fill=FILL)]
    if cubes:
        for i in range(1, l):
            out.append(_line(ox + i * u, oy, ox + i * u, oy + h * u, width=1))
            out.append(_line(ox + i * u, oy, ox + i * u + w * dx, oy + w * dy, width=1))
        for j in range(1, h):
            out.append(_line(ox, oy + j * u, ox + l * u, oy + j * u, width=1))
            out.append(_line(ox + l * u, oy + j * u, ox + l * u + w * dx, oy + j * u + w * dy, width=1))
        for k in range(1, w):
            out.append(_line(ox + k * dx, oy + k * dy, ox + l * u + k * dx, oy + k * dy, width=1))
            out.append(_line(ox + l * u + k * dx, oy + k * dy, ox + l * u + k * dx, oy + h * u + k * dy, width=1))
    out.append(_text(ox + l * u / 2, oy + h * u + 22, f"{l} {unit}", size=14))
    out.append(_text(ox - 8, oy + h * u / 2 + 5, f"{h} {unit}", size=14, anchor="end"))
    ex, ey = ox + l * u + w * dx / 2, oy + h * u + w * dy / 2
    out.append(_text(ex + 10, ey + 14, f"{w} {unit}", size=14, anchor="start"))
    return _svg(ox + l * u + w * dx + 80, oy + h * u + 40, "".join(out), "A cuboid" + (" made of cubes" if cubes else ""))


# ------------------------------------------------------------------ statistics
def _tally_marks(x, y, count):
    out = []
    groups, rest = divmod(int(count), 5)
    for g in range(groups):
        gx = x + g * 52
        for i in range(4):
            out.append(_line(gx + i * 9, y, gx + i * 9, y + 26, width=2.5))
        out.append(_line(gx - 4, y + 22, gx + 31, y + 4, width=2.5))
    gx = x + groups * 52
    for i in range(rest):
        out.append(_line(gx + i * 9, y, gx + i * 9, y + 26, width=2.5))
    return out


def tally_chart(rows, title=""):
    out = []
    y0 = 40 if title else 10
    if title:
        out.append(_text(10, 26, title, size=15, anchor="start", weight="bold"))
    for i, (label, count) in enumerate(rows):
        y = y0 + i * 44
        out.append(_rect(10, y, 130, 44, fill="#f8fafc", stroke=GRID, width=1))
        out.append(_rect(140, y, 260, 44, fill=PAPER, stroke=GRID, width=1))
        out.append(_text(20, y + 28, label, size=14, anchor="start"))
        out += _tally_marks(158, y + 9, count)
    return _svg(410, y0 + len(rows) * 44 + 10, "".join(out), "A tally chart")


def _icon(cx, cy, half=False):
    if half:
        return _path(f"M {_num(cx)} {_num(cy - 13)} A 13 13 0 0 0 {_num(cx)} {_num(cy + 13)} Z", fill=WARM, stroke=INK,
                     width=1.5, cls="sv-icon")
    return _circle(cx, cy, 13, fill=WARM, stroke=INK, cls="sv-icon")


def pictogram(rows, key, unit="", title=""):
    key = int(key)
    out = []
    y0 = 40 if title else 10
    if title:
        out.append(_text(10, 26, title, size=15, anchor="start", weight="bold"))
    for i, (label, value) in enumerate(rows):
        y = y0 + i * 40
        out.append(_rect(10, y, 120, 40, fill="#f8fafc", stroke=GRID, width=1))
        out.append(_rect(130, y, 300, 40, fill=PAPER, stroke=GRID, width=1))
        out.append(_text(18, y + 26, label, size=14, anchor="start"))
        full, rest = divmod(int(value), key)
        for j in range(full):
            out.append(_icon(152 + j * 32, y + 20))
        if rest:
            out.append(_icon(152 + full * 32, y + 20, half=True))
    yk = y0 + len(rows) * 40 + 26
    out.append(_icon(28, yk))
    out.append(_text(48, yk + 5, f"= {key} {unit}".rstrip(), size=14, anchor="start"))
    return _svg(440, yk + 22, "".join(out), "A pictogram with a key")


def _axes(top, step, label_every, ylabel, ox, oy, H, plot_w):
    out = []
    n = int(top) // int(step)
    for i in range(n + 1):
        y = oy - i * H / n
        out.append(_line(ox, y, ox + plot_w, y, stroke=GRID, width=1))
        if i % label_every == 0:
            out.append(_text(ox - 8, y + 4, i * int(step), size=12, anchor="end"))
    out.append(_line(ox, oy, ox + plot_w, oy, width=2))
    out.append(_line(ox, oy, ox, oy - H - 8, width=2))
    if ylabel:
        out.append(_text(16, oy - H / 2, ylabel, size=12, rotate=-90, fill=SOFT))
    return out


def bar_chart(bars, step, top, ylabel="", label_every=1):
    ox, oy, H = 64, 250, 220
    bw, gap = 46, 26
    plot_w = len(bars) * (bw + gap) + gap
    out = _axes(top, step, int(label_every), ylabel, ox, oy, H, plot_w)
    for i, (label, value) in enumerate(bars):
        x = ox + gap + i * (bw + gap)
        hh = float(value) / float(top) * H
        out.append(_rect(x, oy - hh, bw, hh, fill=BLUE, stroke=INK, width=1, cls="sv-bar"))
        out.append(_text(x + bw / 2, oy + 18, label, size=12))
    return _svg(ox + plot_w + 16, oy + 30, "".join(out), "A bar chart")


def line_graph(points, step, top, ylabel="", label_every=1):
    ox, oy, H = 64, 250, 220
    gap = 56
    plot_w = (len(points) - 1) * gap + 40
    out = _axes(top, step, int(label_every), ylabel, ox, oy, H, plot_w)
    pts = []
    for i, (label, value) in enumerate(points):
        x = ox + 20 + i * gap
        y = oy - float(value) / float(top) * H
        pts.append((x, y))
        out.append(_line(x, oy, x, oy - H, stroke=GRID, width=1))
        out.append(_text(x, oy + 18, label, size=11))
    out.append(_poly(pts, stroke=RED, width=3, closed=False))
    for x, y in pts:
        out.append(_circle(x, y, 4.5, fill=RED, stroke=RED))
    return _svg(ox + plot_w + 16, oy + 30, "".join(out), "A line graph")


def data_table(headers, rows, title=""):
    cols = len(headers)
    widths = []
    for c in range(cols):
        longest = max([len(str(headers[c]))] + [len(str(r[c])) for r in rows])
        widths.append(max(60, 9 * longest + 24))
    out = []
    y0 = 40 if title else 10
    if title:
        out.append(_text(10, 26, title, size=15, anchor="start", weight="bold"))
    for r, row in enumerate([headers] + list(rows)):
        x = 10
        for c in range(cols):
            out.append(_rect(x, y0 + r * 36, widths[c], 36, fill="#e2e8f0" if r == 0 else PAPER, stroke=SOFT, width=1))
            out.append(_text(x + widths[c] / 2, y0 + r * 36 + 23, row[c], size=14, weight="bold" if r == 0 else None))
            x += widths[c]
    return _svg(20 + sum(widths), y0 + 36 * (len(rows) + 1) + 10, "".join(out), "A table")


def spinner(sectors):
    n = len(sectors)
    cx, cy, R = 130, 130, 110
    out = []
    for i, colour in enumerate(sectors):
        a1, a2 = 90 - i * 360 / n, 90 - (i + 1) * 360 / n
        x1, y1 = _polar(cx, cy, R, a1)
        x2, y2 = _polar(cx, cy, R, a2)
        out.append(_path(f"M {cx} {cy} L {_num(x1)} {_num(y1)} A {R} {R} 0 0 1 {_num(x2)} {_num(y2)} Z",
                         fill=_col(colour, "#e5e7eb"), stroke=INK, width=2, cls="sv-sector"))
        tx, ty = _polar(cx, cy, R * 0.66, (a1 + a2) / 2)
        out.append(_text(tx, ty + 4, colour, size=11, fill=PAPER if colour not in ("yellow", "white") else INK,
                         weight="bold"))
    out.append(_poly([(cx, cy - 60), (cx + 8, cy), (cx - 8, cy)], fill=INK, stroke=INK))
    out.append(_circle(cx, cy, 8, fill=INK, stroke=INK))
    return _svg(260, 260, "".join(out), "A spinner with equal sections")


def counter_bag(counts):
    items = [str(c) for c, n in counts for _ in range(int(n))]
    per_row = 5
    rows = max(1, (len(items) + per_row - 1) // per_row)
    w, h = 40 + per_row * 44, 60 + rows * 44
    out = [_path(f"M 20 40 Q 20 {h} {w / 2} {h} Q {w - 20} {h} {w - 20} 40 Z", fill="#fef3c7", stroke=INK, width=2.5,
                 cls="sv-bag"),
           _rect(w / 2 - 40, 22, 80, 18, fill="#fde68a", stroke=INK, rx=6)]
    for i, colour in enumerate(items):
        r, c = divmod(i, per_row)
        cx, cy = 42 + c * 44, 68 + r * 44
        out.append(_circle(cx, cy, 17, fill=_col(colour, "#e5e7eb"), stroke=INK, width=1.5, cls="sv-counter"))
        out.append(_text(cx, cy + 5, colour[0].upper(), size=13, weight="bold",
                         fill=PAPER if colour not in ("yellow", "white") else INK))
    return _svg(w, h + 20, "".join(out), "A bag of coloured counters")


# ------------------------------------------------------------------ algebra
def _pattern_shape(kind, cx, cy, fill):
    if kind == "circle":
        return _circle(cx, cy, 20, fill=fill, stroke=INK, width=2)
    if kind == "square":
        return _rect(cx - 19, cy - 19, 38, 38, fill=fill, stroke=INK, width=2)
    if kind == "triangle":
        return _poly([(cx, cy - 22), (cx + 22, cy + 18), (cx - 22, cy + 18)], fill=fill, stroke=INK)
    pts = []
    for i in range(10):
        r = 22 if i % 2 == 0 else 9
        pts.append(_polar(cx, cy, r, 90 + 36 * i))
    return _poly(pts, fill=fill, stroke=INK)


def pattern_row(items, blanks=0):
    out = []
    n = len(items) + int(blanks)
    for i, it in enumerate(items):
        colour, _, kind = str(it).partition("-")
        cx = 36 + i * 58
        out.append(_pattern_shape(kind, cx, 36, _col(colour, "#e5e7eb")))
        out.append(_text(cx, 78, colour, size=10, fill=SOFT))
    for j in range(int(blanks)):
        cx = 36 + (len(items) + j) * 58
        out.append(_rect(cx - 24, 12, 48, 48, fill=PAPER, stroke=SOFT, width=2, dash=True, rx=6))
        out.append(_text(cx, 44, "?", size=22, weight="bold", fill=SOFT))
    return _svg(10 + n * 58, 90, "".join(out), "A pattern of shapes")


# ------------------------------------------------------------------ dispatch
_RENDERERS = {
    "ruler": lambda v: ruler(v["max"], v["start"], v["end"], v.get("unit", "cm"), v.get("label", "")),
    "measure_scale": lambda v: measure_scale(v["style"], v["step"], v["label_every"], v["ticks"], v["value"], v["unit"]),
    "coins": lambda v: coins(v["coins"]),
    "clock": lambda v: clock(v["times"], v.get("labels", ())),
    "calendar": lambda v: calendar(v["month"], v["days"], v["start"], v.get("marks", ())),
    "compass": lambda v: compass(v["facing"]),
    "shape2d": lambda v: shape2d(v["shape"], v.get("rot", 0), v.get("size", 2), v.get("kind", "eq"), v.get("aspect", 2.0)),
    "symmetry_shape": lambda v: symmetry_shape(v["shape"], v.get("line")),
    "solid3d": lambda v: solid3d(v["shape"], v.get("size", 2)),
    "position_row": lambda v: position_row(v["rows"]),
    "angle": lambda v: angle(v["deg"], v.get("rot", 0), v.get("protractor", False), v.get("flip", False)),
    "line_pair": lambda v: line_pair(v["lines"]),
    "coord_grid": lambda v: coord_grid(v.get("size", 10), v.get("points", ()), v.get("polygon", ()), v.get("closed", False)),
    "angle_parts": lambda v: angle_parts(v["kind"], v["angles"], v["unknown"]),
    "grid_cells": lambda v: grid_cells(v["rows"], v["cols"], v["cells"]),
    "l_shape": lambda v: l_shape(v["W"], v["H"], v["cw"], v["ch"], v.get("unit", "cm")),
    "area_shape": lambda v: area_shape(v["shape"], v["base"], v["height"], v["offset"], v["slant"], v.get("unit", "cm")),
    "cuboid": lambda v: cuboid(v["l"], v["w"], v["h"], v.get("cubes", False), v.get("unit", "cm")),
    "tally_chart": lambda v: tally_chart(v["rows"], v.get("title", "")),
    "pictogram": lambda v: pictogram(v["rows"], v["key"], v.get("unit", ""), v.get("title", "")),
    "bar_chart": lambda v: bar_chart(v["bars"], v["step"], v["top"], v.get("ylabel", ""), v.get("label_every", 1)),
    "line_graph": lambda v: line_graph(v["points"], v["step"], v["top"], v.get("ylabel", ""), v.get("label_every", 1)),
    "data_table": lambda v: data_table(v["headers"], v["rows"], v.get("title", "")),
    "spinner": lambda v: spinner(v["sectors"]),
    "counter_bag": lambda v: counter_bag(v["counts"]),
    "pattern_row": lambda v: pattern_row(v["items"], v.get("blanks", 0)),
}
SPACE_VISUAL_TYPES = frozenset(_RENDERERS)


def render(visual, interactive=False):  # noqa: ARG001  (same signature as visuals.render)
    """Return an inline SVG string for one of ``SPACE_VISUAL_TYPES`` ("" otherwise)."""
    if not visual:
        return ""
    fn = _RENDERERS.get(visual.get("type"))
    return fn(visual) if fn else ""
