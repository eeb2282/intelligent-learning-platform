"""Server-side SVG for maths visuals. Only integers from generated items are
interpolated, so no user text ever reaches the markup."""
from html import escape


def _svg(w, h, body, label):
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}" class="mvis" '
            f'xmlns="http://www.w3.org/2000/svg">{body}</svg>')


def numberline(lo=0, hi=20, mark=(), interactive=False):
    w, pad = 640, 20
    step = (w - 2 * pad) / (hi - lo)
    parts = [f'<line x1="{pad}" y1="40" x2="{w - pad}" y2="40" class="nl-axis"/>']
    for n in range(lo, hi + 1):
        x = pad + (n - lo) * step
        big = n % 5 == 0
        cls = "nl-tick nl-mark" if n in mark else "nl-tick"
        parts.append(f'<line x1="{x:.1f}" y1="{30 if big else 34}" x2="{x:.1f}" y2="{50 if big else 46}" class="{cls}"/>')
        parts.append(f'<text x="{x:.1f}" y="70" class="nl-num{" nl-mark" if n in mark else ""}">{n}</text>')
        if interactive:
            parts.append(f'<circle cx="{x:.1f}" cy="40" r="13" class="nl-hit" data-n="{n}" tabindex="0" '
                         f'role="button" aria-label="{n}"/>')
    parts.append('<g class="nl-jumps"></g>')
    return _svg(w, 90, "".join(parts), f"Number line from {lo} to {hi}")


def dots(count):
    per_row = 5
    parts = []
    for i in range(count):
        r, c = divmod(i, per_row)
        x = 30 + c * 44 + (r // 2) * 0
        y = 30 + r * 44
        parts.append(f'<text x="{x}" y="{y + 10}" class="dot-star" text-anchor="middle">★</text>')
    rows = (count + per_row - 1) // per_row
    return _svg(250, 20 + rows * 44, "".join(parts), "Stars to count")


def tenframe(filled):
    s = 46
    parts = []
    for i in range(10):
        r, c = divmod(i, 5)
        x, y = 8 + c * s, 8 + r * s
        parts.append(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" class="tf-cell"/>')
        if i < filled:
            parts.append(f'<circle cx="{x + s / 2}" cy="{y + s / 2}" r="15" class="tf-dot"/>')
    return _svg(16 + 5 * s, 16 + 2 * s, "".join(parts), f"Ten-frame with {filled} filled")


def array(rows, cols):
    s = 22
    parts = [f'<circle cx="{15 + c * s}" cy="{15 + r * s}" r="8" class="arr-dot"/>' for r in range(rows) for c in range(cols)]
    return _svg(10 + cols * s, 10 + rows * s, "".join(parts), f"{rows} rows of {cols}")


def fraction_bars(bars):
    w, h = 400, 34
    parts = []
    for i, (num, den) in enumerate(bars):
        y = 6 + i * (h + 12)
        seg = w / den
        for k in range(den):
            cls = "fb-on" if k < num else "fb-off"
            parts.append(f'<rect x="{6 + k * seg:.1f}" y="{y}" width="{seg:.1f}" height="{h}" class="{cls}"/>')
        parts.append(f'<text x="{w + 18}" y="{y + 23}" class="fb-lab">{num}/{den}</text>')
    return _svg(w + 70, 6 + len(bars) * (h + 12), "".join(parts), "Fraction bars")


def bar_model(parts_, labels, total):
    box = 46
    out, y = [], 10
    for n, lab in zip(parts_, labels):
        out.append(f'<text x="4" y="{y + 28}" class="bm-lab">{escape(lab)}</text>')
        for k in range(n):
            out.append(f'<rect x="{80 + k * box}" y="{y}" width="{box}" height="40" class="bm-box"/>')
        y += 52
    out.append(f'<text x="80" y="{y + 14}" class="bm-lab">Total: {total}</text>')
    width = 100 + max(parts_) * box
    return _svg(width, y + 24, "".join(out), "Bar model")


def rectangle(l, w):
    scale = min(28, 300 // max(l, w))
    W, H = l * scale, w * scale
    body = (f'<rect x="30" y="20" width="{W}" height="{H}" class="rect-shape"/>'
            f'<text x="{30 + W / 2}" y="14" class="rect-lab" text-anchor="middle">{l}</text>'
            f'<text x="{38 + W}" y="{24 + H / 2}" class="rect-lab">{w}</text>')
    return _svg(W + 70, H + 40, body, f"Rectangle {l} by {w}")


def place_value(number, highlight=None):
    digits = str(number)
    names = ("hundreds", "tens", "ones")
    out = []
    for i, d in enumerate(digits):
        cls = "pv-cell pv-hi" if i == highlight else "pv-cell"
        out.append(f'<rect x="{10 + i * 90}" y="10" width="80" height="60" class="{cls}"/>'
                   f'<text x="{50 + i * 90}" y="52" class="pv-digit" text-anchor="middle">{d}</text>'
                   f'<text x="{50 + i * 90}" y="90" class="pv-name" text-anchor="middle">{names[i]}</text>')
    return _svg(290, 100, "".join(out), f"Place value chart for {number}")


def render(visual, interactive=False):
    if not visual:
        return ""
    t = visual.get("type")
    from . import visuals_space
    if t in visuals_space.SPACE_VISUAL_TYPES:
        return visuals_space.render(visual)
    if t == "numberline":
        return numberline(visual.get("min", 0), visual.get("max", 20), visual.get("mark", ()), interactive)
    if t == "dots":
        return dots(visual["count"])
    if t == "tenframe":
        return tenframe(visual["filled"])
    if t == "array":
        return array(visual["rows"], visual["cols"])
    if t == "fraction_bars":
        return fraction_bars(visual["bars"])
    if t == "bar_model":
        return bar_model(visual["parts"], visual["labels"], visual["total"])
    if t == "rectangle":
        return rectangle(visual["l"], visual["w"])
    if t == "place_value":
        return place_value(visual["number"], visual.get("highlight"))
    return ""
