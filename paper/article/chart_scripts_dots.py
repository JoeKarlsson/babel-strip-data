"""The short article's script-vs-screen chart: one named row per English-language film, how much of its
dialogue the script marks as being in another language (open circle) against how much you hear in
the finished film (blue dot), on a plain percent scale.

It replaces the blog's slope chart, which a reader couldn't decode without hover. Films made in
another language are left out: their scripts are written in English translation, so the
comparison says nothing about them (the caption says so). Data: the blog figures' data.json
(`scripts`), written by paper/export_figures.py from the frozen dataset.

Usage: python3 chart_scripts_dots.py <data.json> <out.svg>
"""
import json
import sys
from html import escape

PAGE, INK, MUTED, GRID, LINE, BLUE = "#f4f2ee", "#1a1a1a", "#5c5c5c", "#dcd8d0", "#a8a299", "#0072bc"
FONT = "Montserrat, sans-serif"
W, ROW = 640, 16
L, R = 190, 600  # x range of the scale; film names sit left of L
TOP = 0.35  # Lion, the highest English-language film, is 33%
TICKS = [0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35]


def x(share):
    return L + share / TOP * (R - L)


def text(tx, ty, s, size=11, color=INK, weight=400, anchor="start", halo=False):
    # a page-colored halo keeps a label readable where it crosses a line
    h = f' stroke="{PAGE}" stroke-width="4" paint-order="stroke"' if halo else ""
    return (f'<text x="{tx:.1f}" y="{ty:.1f}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}"{h} text-anchor="{anchor}" dominant-baseline="central">{escape(s)}</text>')


def pct(v):
    return f"{v * 100:.0f}%" if v >= 0.095 else f"{v * 100:.1f}%"


def chart(films):
    english = sorted([f for f in films if f["measured"] <= 0.5], key=lambda f: -f["measured"])
    more = sum(f["measured"] > f["planned"] for f in english)
    out, y = [], 124
    rows_top = y
    for f in english:
        less = f["measured"] < f["planned"]
        out.append(text(L - 10, y, f["title"], weight=700 if less else 400, anchor="end"))
        x1, x2 = x(f["planned"]), x(f["measured"])
        out.append(f'<line x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" stroke="{LINE}" stroke-width="1.5"/>')
        out.append(f'<circle cx="{x1:.1f}" cy="{y:.1f}" r="4" fill="{PAGE}" stroke="{INK}" stroke-width="1.2"/>')
        out.append(f'<circle cx="{x2:.1f}" cy="{y:.1f}" r="4.5" fill="{BLUE}"/>')
        label_x = max(x1, x2) + 9
        out.append(text(label_x, y, pct(f["measured"]), size=10, color=MUTED, halo=True))
        # one row read out, so the rest read themselves, and the one exception named
        note = {"Schindler's List": "← the script marks none of its German",
                "Life of Pi": "← the only film with less than its script marks"}.get(f["title"])
        if note:
            out.append(text(label_x + 34, y, note, size=10, color=INK, weight=700))
        y += ROW
    rows_bottom = y - ROW / 2
    grid = []
    for t in TICKS:
        grid.append(f'<line x1="{x(t):.1f}" y1="{rows_top - 10}" x2="{x(t):.1f}" y2="{rows_bottom}" stroke="{GRID}" stroke-width="1"/>')
        grid.append(text(x(t), rows_bottom + 12, f"{t * 100:.0f}%", color=MUTED, anchor="middle"))
    axis = text((L + R) / 2, rows_bottom + 30, "How much of the film's dialogue isn't in English", color=MUTED, anchor="middle")
    H = rows_bottom + 66
    head = [
        text(16, 22, "Films have more foreign dialogue than their scripts mark", size=20, weight=700),
        # the 24 are the films whose scripts lined up with their subtitles, not every such nominee
        text(16, 46, f"{more} of {len(english)} English-language nominees with a minute or more of foreign dialogue,",
             size=12, color=MUTED),
        text(16, 62, "among those whose scripts could be lined up with their subtitles", size=12, color=MUTED),
        f'<circle cx="22" cy="88" r="4" fill="{PAGE}" stroke="{INK}" stroke-width="1.2"/>',
        text(32, 88, "in the script", size=11),
        f'<circle cx="142" cy="88" r="4.5" fill="{BLUE}"/>',
        text(152, 88, "in the finished film", size=11),
    ]
    foot = text(16, H - 16, "Sources: screenplays lined up with subtitles; Babel Strip, measured from the audio",
                color=MUTED)
    body = "".join(head + grid + out + [axis, foot])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
            f'<rect width="{W}" height="{H}" fill="{PAGE}"/>{body}</svg>'), len(english), more


if __name__ == "__main__":
    films = json.load(open(sys.argv[1]))["scripts"]
    svg, n, more = chart(films)
    # the counts in the chart and the caption, checked against the data the chart draws (claims.md)
    assert (len(films), n, more) == (29, 24, 23), (len(films), n, more)
    assert max(f["measured"] for f in films if f["measured"] <= 0.5) < TOP
    open(sys.argv[2], "w").write(svg)
    print(sys.argv[2])
