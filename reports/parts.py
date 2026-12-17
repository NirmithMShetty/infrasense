"""Small HTML and SVG pieces shared by the three PDFs."""
from html import escape as esc

G, SAGE, TAN, RUST, INK, MUTE, LINE = "#1f6f63", "#82aa9d", "#d8c89f", "#b5522f", "#1c2624", "#69716e", "#cfcab9"
TIER = [G, SAGE, TAN, RUST]
RAMP = ["#ece2c8", "#c6cfba", "#9dbbac", "#6f9c90", "#3f7a6d", "#174f47"]


def mix(t):
    t = max(0, min(1, t))
    i = min(4, int(t * 5))
    f = t * 5 - i
    a, b = ([int(c[k:k + 2], 16) for k in (1, 3, 5)] for c in (RAMP[i], RAMP[i + 1]))
    return "#" + "".join(f"{round(x + (y - x) * f):02x}" for x, y in zip(a, b))


def text(x, y, s, size=11, fill=INK, anchor="start", weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{esc(str(s))}</text>'


def rect(x, y, w, h, fill):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, .8):.1f}" height="{h:.1f}" fill="{fill}"/>'


def svg(w, h, body):
    return f'<svg viewBox="0 0 {w} {h}" width="100%">{body}</svg>'


def grid_v(x, y1, y2):
    return f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y1}" y2="{y2}" stroke="{LINE}" stroke-width=".7"/>'


def grid_h(y, x1, x2):
    return f'<line x1="{x1}" x2="{x2}" y1="{y:.1f}" y2="{y:.1f}" stroke="{LINE}" stroke-width=".7"/>'


def kmap(m, values):
    v = [x for k, x in values.items() if k in m["paths"]]
    lo, hi = min(v), max(v)
    return svg(m["w"], m["h"], "".join(f'<path d="{d}" fill="{mix((values[k] - lo) / (hi - lo))}" stroke="#fbfaf5" stroke-width="1"/>'
                                       for k, d in m["paths"].items() if k in values))


def legend_ramp(lo, mid, hi):
    return f'<div class="ramp"><i style="background:linear-gradient(90deg,{",".join(RAMP)})"></i><span>{lo}</span><span>{mid}</span><span>{hi}</span></div>'


def bars(rows, label_w=150, w=440, row=24, fmt="{:.1f}", right=46):
    """rows: (label, value, colour)"""
    k = (w - label_w - right) / max(r[1] for r in rows)
    b = ""
    for i, (n, v, c) in enumerate(rows):
        y = i * row
        b += text(label_w - 8, y + row * .66, n, 11, anchor="end") + rect(label_w, y + row * .2, v * k, row * .62, c) + text(label_w + v * k + 6, y + row * .66, fmt.format(v), 10, MUTE)
    return svg(w, len(rows) * row, b)


def pair_bars(rows, w=720, label_w=160, row=19, top=80, grid=10, mark=50):
    """rows: (label, first, second); the first is drawn above the second, in red when over `mark`"""
    k, h = (w - label_w - 70) / top, len(rows) * row
    b = "".join(grid_v(label_w + g * k, 16, h + 18) + text(label_w + g * k, 10, f"{g}%", 9, MUTE, "middle") for g in range(0, top + 1, grid))
    for i, (n, p, q) in enumerate(rows):
        y, hot = 18 + i * row, p > mark
        b += text(label_w - 9, y + row * .63, n, 11, RUST if hot else INK, "end", 600 if hot else 400)
        b += rect(label_w, y + 1, p * k, row * .42, RUST if hot else TAN) + rect(label_w, y + 1 + row * .42, q * k, row * .38, G)
        b += text(label_w + max(p, q) * k + 6, y + row * .63, f"{p:.0f}% / {q:.0f}%", 9, MUTE)
    return svg(w, h + 20, b)


def columns(groups, colours, w=400, h=210, top=25, step=5):
    """groups: (label, [values]); None leaves a gap"""
    X, B, bw = 28, 22, 32

    def Y(v):
        return h - B - v / top * (h - B - 14)
    b = "".join(grid_h(Y(g), X, w) + text(X - 6, Y(g) + 3, g, 9, MUTE, "end") for g in range(0, top + 1, step))
    gw = (w - X) / len(groups)
    for i, (n, vs) in enumerate(groups):
        x0 = X + gw * i + (gw - bw * len(vs) - 4) / 2
        for j, v in enumerate(vs):
            if v is not None:
                x = x0 + j * (bw + 4)
                b += rect(x, Y(v), bw, Y(0) - Y(v), colours[j]) + text(x + bw / 2, Y(v) - 4, f"{v:.1f}", 9.5, INK, "middle")
        b += text(X + gw * i + gw / 2, h - 6, n, 10.5, INK, "middle")
    return svg(w, h, b)


def lines(series, years, lo, hi, w=600, h=210, step=.1):
    """series: (label, values, colour)"""
    X, R, T, B = 34, 130, 10, 24
    xs = [X + 14 + i * (w - X - R - 14) / (len(years) - 1) for i in range(len(years))]

    def Y(v):
        return h - B - (v - lo) / (hi - lo) * (h - B - T)
    ticks = [lo + i * step for i in range(round((hi - lo) / step) + 1)]
    b = "".join(grid_h(Y(t), X, w - R) + text(X - 6, Y(t) + 3, f"{t:.1f}", 9, MUTE, "end") for t in ticks)
    b += "".join(text(x, h - 6, y, 9.5, MUTE, "middle") for x, y in zip(xs, years))
    for name, v, c in series:
        b += f'<polyline fill="none" stroke="{c}" stroke-width="2" points="{" ".join(f"{x:.1f},{Y(q):.1f}" for x, q in zip(xs, v))}"/>'
        b += "".join(f'<circle cx="{x:.1f}" cy="{Y(q):.1f}" r="3" fill="{c}"/>' + text(x, Y(q) - 7, f"{q:.2f}", 9, INK, "middle") for x, q in zip(xs, v))
        b += text(xs[-1] + 16, Y(v[-1]) + 4, name, 10.5, c, weight=600)
    return svg(w, h, b)


def ranges(rows, w=360, row=17):
    """rows: (rank, low, high): the span of ranks under other weightings"""
    def X(r):
        return 8 + (r - 1) / 30 * (w - 20)
    h = len(rows) * row + 18
    b = "".join(grid_v(X(g), 0, h - 16) + text(X(g), h - 4, g, 9, MUTE, "middle") for g in (1, 5, 10, 15, 20, 25, 31))
    for i, (r, a, z) in enumerate(rows):
        y = i * row + row / 2
        b += f'<line x1="{X(a):.1f}" x2="{X(z):.1f}" y1="{y}" y2="{y}" stroke="{SAGE}" stroke-width="5" stroke-linecap="round"/><circle cx="{X(r):.1f}" cy="{y}" r="3.6" fill="{G}"/>'
    return svg(w, h, b)


def scatter(pts, w=420, h=330, top=8):
    """pts: (actual, predicted) in lakh rupees"""
    def X(v):
        return 44 + v / top * (w - 56)

    def Y(v):
        return h - 36 - v / top * (h - 48)
    b = "".join(grid_h(Y(g), 44, w - 12) + text(38, Y(g) + 3, g, 9, MUTE, "end") + text(X(g), h - 22, g, 9, MUTE, "middle") for g in range(0, top + 1, 2))
    b += f'<line x1="{X(0)}" y1="{Y(0)}" x2="{X(top)}" y2="{Y(top)}" stroke="{MUTE}" stroke-dasharray="4 4"/>'
    b += "".join(f'<circle cx="{X(a):.1f}" cy="{Y(p):.1f}" r="3.5" fill="{G}" fill-opacity=".7"/>' for a, p in pts)
    b += text(w / 2 + 16, h - 5, "Actual income (₹ lakh per person)", 10, INK, "middle")
    b += f'<text transform="translate(11 {h / 2}) rotate(-90)" font-size="10" text-anchor="middle" fill="{INK}">Predicted income (₹ lakh per person)</text>'
    return svg(w, h, b)


def diverge(rows, w=350, row=24, label_w=150):
    """rows: (label, signed percentage); falls are red, rises green"""
    top = max(abs(v) for _, v in rows)
    neg, pos = any(v < 0 for _, v in rows), any(v > 0 for _, v in rows)
    room = w - label_w - 44 - (40 if neg and pos else 0)
    k = room / (2 if neg and pos else 1) / top
    zero = label_w + (44 + top * k if neg else 0)
    b = ""
    for i, (n, v) in enumerate(rows):
        y = i * row
        b += text(label_w - 6, y + row * .66, n, 10.5, anchor="end") + rect(zero if v > 0 else zero + v * k, y + row * .2, abs(v) * k, row * .6, G if v > 0 else RUST)
        b += text(zero + v * k + (5 if v > 0 else -5), y + row * .66, f"{v:+.1f}%".replace("-", "−"), 9.5, MUTE, "start" if v > 0 else "end")
    return svg(w, len(rows) * row, b)


def box(title, note, cls=""):
    return f'<div class="box {cls}"><b>{title}</b><span>{note}</span></div>'


def flow(steps, hot=None):
    """steps: (title, note); hot = index of the highlighted box, the last one by default"""
    hot = len(steps) - 1 if hot is None else hot
    return '<div class="flow">' + '<i class="arr"></i>'.join(box(t, n, "hot" if i == hot else "") for i, (t, n) in enumerate(steps)) + "</div>"


def system():
    down = '<i class="down"></i>'
    rows = [box("Yearbook PDFs", "6 editions, 2018-19 to 2024-25"), box("Clean dataset", "184 rows · 139 indicators"),
            box("36 features", "rates per person, per area, shares"), box("Development index", "0-100 · nine parameter scores", "hot"),
            '<div class="rowx">' + box("K-means", "4 tiers") + box("3 models", "income") + box("SHAP", "drivers") + box("PCA, Moran", "robustness") + "</div>",
            '<div class="rowx">' + box("Dashboard", "map · simulator") + box("SDG 9 planner", "state budget", "hot") + box("REST API", "and database") + "</div>"]
    return f'<div class="sys">{down.join(rows)}</div>'


def table(head, rows, cls="", num=(), caption=""):
    def c(i):
        return ' class="n"' if i in num else ""
    cap = f"<caption>{caption}</caption>" if caption else ""
    th = "".join(f"<th{c(i)}>{h}</th>" for i, h in enumerate(head))
    tr = "".join("<tr>" + "".join(f"<td{c(i)}>{v}</td>" for i, v in enumerate(r)) + "</tr>" for r in rows)
    return f'<table class="{cls}">{cap}<thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'
