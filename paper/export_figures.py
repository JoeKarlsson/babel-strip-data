"""Data for the research post's charts, from the frozen data with judges, hand labels and language corrections applied.

Writes the joekarlsson.com figure folder's data.json (scripts/diagrams/best-picture-languages/). Every number in it
comes from the same folded windows as analysis/shares.csv and the post's other numbers.

Usage: .venv/bin/python paper/export_figures.py <path to data.json>
"""
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "analysis/explore")]
from explore import NOT_LANGUAGES, load_film  # noqa: E402
from fold_judges import hand_labels  # noqa: E402

NONE, ENGLISH, OTHER = "0", "1", "2"  # one character per minute in a strip
MIN_SPEECH = 2.0  # seconds of labeled speech a minute needs before it gets a color
DECADES = [(1970, 1979, "1970s"), (1980, 1989, "1980s"), (1990, 1999, "1990s"), (2000, 2009, "2000s"),
           (2010, 2019, "2010s"), (2020, 2025, "2020-25")]
NAMES = {"it": "Italian", "fr": "French", "pt": "Portuguese", "ko": "Korean", "de": "German", "es": "Spanish",
         "ja": "Japanese", "sv": "Swedish", "no": "Norwegian", "zh": "Mandarin", "ru": "Russian", "ar": "Arabic",
         "so": "Somali", "hi": "Hindi"}
MEMBERSHIP = [[2016, 0.13, "Kay 2019"], [2019, 0.20, "Kay 2019"], [2020, 0.22, "Kay 2020"],
              [2025, 0.21, "AP 2025"], [2026, 0.22, "AP 2026"]]


def minute_strip(segments, duration):
    """One character per started minute: 2 if labeled non-English speech outweighs English in it, 1 if English
    does, 0 if it has under MIN_SPEECH seconds of labeled speech (silence, music, or only uncertain windows).
    A window crossing a minute boundary is split between the two minutes."""
    minutes = math.ceil(duration / 60)
    english, other = [0.0] * minutes, [0.0] * minutes
    for s in segments:
        if s["label"] in NOT_LANGUAGES - {"en"}:
            continue
        bucket = english if s["label"] == "en" else other
        t = s["start"]
        while t < s["end"]:
            m = min(int(t // 60), minutes - 1)
            edge = min(s["end"], (m + 1) * 60)
            bucket[m] += edge - t
            t = edge
    return "".join(NONE if e + o < MIN_SPEECH else OTHER if o > e else ENGLISH for e, o in zip(english, other))


def decade_of(year):
    return next(label for a, b, label in DECADES if a <= year <= b)


def main(out):
    details = {r["imdb_id"]: r for r in csv.DictReader(open(ROOT / "data/film-details.csv"))}
    for r in csv.DictReader(open(ROOT / "lists/best-picture-nominees.csv")):
        details.setdefault(r["imdb_id"], {}).update(won=r["won"], year=r["release_year"])
    shares = {r["imdb_id"]: r for r in csv.DictReader(open(ROOT / "analysis/shares.csv"))}
    heard = hand_labels()
    films = []
    minutes_by_language = defaultdict(lambda: defaultdict(float))
    for imdb in sorted(shares):
        f = load_film(imdb, details, heard)
        row = shares[imdb]
        year = int(row["year"])
        films.append({"title": row["title"], "year": year, "share": float(row["non_english"] or 0),
                      "strip": minute_strip(f["segments"], f["duration"])})
        for code, seconds in f["languages"].items():
            minutes_by_language[code][decade_of(year)] += seconds / 60
    films.sort(key=lambda f: (f["year"], f["title"]))

    top = sorted(minutes_by_language, key=lambda c: -sum(minutes_by_language[c].values()))
    languages = [{"code": c, "name": NAMES.get(c, c),
                  "minutes": {label: round(minutes_by_language[c][label], 1) for _, _, label in DECADES}}
                 for c in top if not c.startswith("other")][:8]

    per_ceremony = defaultdict(int)
    for f in films:
        per_ceremony[f["year"] + 1] += f["share"] > 0.5
    rq6 = json.loads((ROOT / "analysis/rq6/rq6.json").read_text())["films"]
    scripts = [{"title": f["title"], "year": f["year"], "planned": round(f["planned_share"], 4),
                "measured": round(f["measured_share"], 4)}
               for f in rq6 if f["status"] == "aligned" and f["measured_non_english_minutes"] >= 1]

    data = {
        "source": "Babel Strip, dataset-v1 with judges, hand labels and language corrections; 351 Best Picture "
                  "nominees released 1970-2025",
        "decades": [label for _, _, label in DECADES],
        "films": [[f["title"], f["year"], round(f["share"], 4), f["strip"]] for f in films],
        "perCeremony": [[y, per_ceremony.get(y, 0)] for y in range(1971, 2027)],
        "membership": MEMBERSHIP,
        "scripts": scripts,
        "languages": languages,
    }
    Path(out).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{len(films)} films, {len(scripts)} script films, {len(languages)} languages -> {out}")


if __name__ == "__main__":
    main(sys.argv[1])
