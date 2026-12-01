"""The short article's decades chart: one bar per release decade, splitting its Best Picture nominees by
how much of their dialogue isn't English (under 1%, 1-10%, over 10%).

It replaces the blog's dot plot (351 dots on a square-root scale with the medians crowded near
0%), which a reader couldn't take in without hover. Data: the blog figures' data.json (`films`,
each [title, year, share, strip, langs]), written by paper/export_figures.py from the frozen data.

Usage: python3 chart_decades_bars.py <data.json> <out.svg>
"""
import json
import sys
from html import escape

PAGE, INK, MUTED, GRAY, SOFT, BLUE = "#f4f2ee", "#1a1a1a", "#5c5c5c", "#cbc6bd", "#9cc4e4", "#0072bc"
FONT = "Montserrat, sans-serif"
W, BAR, GAP = 640, 30, 14
L, R = 96, 560
BANDS = [("under 1%: less than half a minute", GRAY, INK), ("1 to 10%", SOFT, INK), ("over 10%", BLUE, "#ffffff")]
DECADES = ["1970s", "1980s", "1990s", "2000s", "2010s", "2020-25"]


def decade(year):
    return "2020-25" if year >= 2020 else f"{year // 10 * 10}s"


def band(share):
    return 0 if share < 0.01 else 1 if share <= 0.10 else 2


def text(tx, ty, s, size=11, color=INK, weight=400, anchor="start"):
    return (f'<text x="{tx:.1f}" y="{ty:.1f}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{anchor}" dominant-baseline="central">{escape(s)}</text>')


def counts(films):
    out = {d: [0, 0, 0] for d in DECADES}
    for _, year, share, *_ in films:
        out[decade(year)][band(share)] += 1
    return out


def chart(films):
    by = counts(films)
    out, y = [], 128
    for d in DECADES:
        n = sum(by[d])
        out.append(text(L - 10, y + BAR / 2, d, size=12, weight=700, anchor="end"))
        x = L
        for (_, fill, label_color), k in zip(BANDS, by[d]):
            w = k / n * (R - L)
            out.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{BAR}" fill="{fill}" stroke="{PAGE}" stroke-width="1"/>')
            if w >= 30:  # inside the slice where it fits, else just past the bar's end
                out.append(text(x + w / 2, y + BAR / 2, f"{round(k / n * 100)}%", size=11, color=label_color,
                                weight=700, anchor="middle"))
            elif k:
                out.append(text(R + 6, y + BAR / 2, f"{round(k / n * 100)}%", size=11, color=fill, weight=700))
            x += w
        out.append(text(R + 36, y + BAR / 2, f"{n} films", size=10, color=MUTED))
        y += BAR + GAP
    bottom = y - GAP
    H = bottom + 50
    key, kx = [], 16
    for name, fill, _ in BANDS:
        key.append(f'<rect x="{kx}" y="{82}" width="12" height="12" fill="{fill}"/>')
        key.append(text(kx + 18, 88, name, size=11))
        kx += 18 + len(name) * 6.6 + 22
    head = [
        text(16, 22, "In every decade, most nominees are almost all English", size=20, weight=700),
        text(16, 50, "Best Picture nominees by how much of their dialogue isn't in English, by release decade",
             size=12, color=MUTED),
    ]
    foot = text(16, H - 16, "Source: Babel Strip, measured from the audio", color=MUTED)
    body = "".join(head + key + out + [foot])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
            f'<rect width="{W}" height="{H}" fill="{PAGE}"/>{body}</svg>'), by


if __name__ == "__main__":
    films = json.load(open(sys.argv[1]))["films"]
    svg, by = chart(films)
    # matches the post's decade table: nominees per decade and the share over 10% (claims.md, H1)
    assert [sum(by[d]) for d in DECADES] == [50, 50, 50, 55, 88, 58], by
    assert [by[d][2] for d in DECADES] == [7, 1, 4, 8, 6, 14], by
    open(sys.argv[2], "w").write(svg)
    print(sys.argv[2])
