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

NONE, ENGLISH = ".", "e"  # in a strip, one character per minute; other characters name a language (DATA.langs)
MIN_SPEECH = 2.0  # seconds of labeled speech a minute needs before it gets a language
DECADES = [(1970, 1979, "1970s"), (1980, 1989, "1980s"), (1990, 1999, "1990s"), (2000, 2009, "2000s"),
           (2010, 2019, "2010s"), (2020, 2025, "2020-25")]
NAMES = {"it": "Italian", "fr": "French", "pt": "Portuguese", "ko": "Korean", "de": "German", "es": "Spanish",
         "ja": "Japanese", "sv": "Swedish", "no": "Norwegian", "zh": "Mandarin", "ru": "Russian", "ar": "Arabic",
         "so": "Somali", "hi": "Hindi", "la": "Latin", "he": "Hebrew", "yi": "Yiddish", "fa": "Persian",
         "km": "Khmer", "tr": "Turkish", "hu": "Hungarian", "da": "Danish", "nl": "Dutch", "pl": "Polish",
         "el": "Greek", "cs": "Czech", "vi": "Vietnamese", "th": "Thai", "mi": "Maori", "tl": "Tagalog",
         "sw": "Swahili", "hy": "Armenian", "ta": "Tamil", "bn": "Bengali", "zu": "Zulu",
         "other:by-ear": "not English (by ear)", "other:unknown": "not English (unnamed)"}
MEMBERSHIP = [[2016, 0.13, "Screen Daily (Kay 2019)"], [2019, 0.20, "Screen Daily (Kay 2019)"],
              [2020, 0.22, "Screen Daily (Kay 2020)"], [2025, 0.21, "AP 2025"], [2026, 0.22, "AP 2026"]]
CHARS = "abcdfghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"


def name(code):
    """A language's name; the judges' own labels ("other:lakota") name it after the colon."""
    if code in NAMES:
        return NAMES[code]
    return code.split(":", 1)[1].capitalize() if code.startswith("other:") else code


def minute_languages(segments, duration):
    """Per started minute: "en" if labeled English speech outweighs other languages in it, else the
    non-English language heard most, or None under MIN_SPEECH seconds of labeled speech (silence, music,
    only uncertain windows). A window crossing a minute boundary is split between the two minutes."""
    minutes = [defaultdict(float) for _ in range(math.ceil(duration / 60))]
    for s in segments:
        if s["label"] in NOT_LANGUAGES - {"en"}:
            continue
        t = s["start"]
        while t < s["end"]:
            m = min(int(t // 60), len(minutes) - 1)
            edge = min(s["end"], (m + 1) * 60)
            minutes[m][s["label"]] += edge - t
            t = edge
    out = []
    for seconds in minutes:
        english = seconds.pop("en", 0.0)
        other = sum(seconds.values())
        if english + other < MIN_SPEECH:
            out.append(None)
        else:
            out.append(max(seconds, key=seconds.get) if other > english else "en")
    return out


def decade_of(year):
    return next(label for a, b, label in DECADES if a <= year <= b)


def main(out):
    details = {r["imdb_id"]: r for r in csv.DictReader(open(ROOT / "data/film-details.csv"))}
    for r in csv.DictReader(open(ROOT / "lists/best-picture-nominees.csv")):
        details.setdefault(r["imdb_id"], {}).update(won=r["won"], year=r["release_year"])
    shares = {r["imdb_id"]: r for r in csv.DictReader(open(ROOT / "analysis/shares.csv"))}
    heard = hand_labels()
    films, codes_by_film = [], []
    minutes_by_language = defaultdict(lambda: defaultdict(float))
    films_by_cell = defaultdict(list)
    for imdb in sorted(shares):
        f = load_film(imdb, details, heard)
        row = shares[imdb]
        year = int(row["year"])
        langs = sorted(((c, sec / 60) for c, sec in f["languages"].items() if sec >= 6), key=lambda x: -x[1])
        films.append({"title": row["title"], "year": year, "share": float(row["non_english"] or 0),
                      "langs": [[name(c), round(m, 1)] for c, m in langs[:3]]})
        codes_by_film.append(minute_languages(f["segments"], f["duration"]))
        for code, seconds in f["languages"].items():
            minutes_by_language[code][decade_of(year)] += seconds / 60
            films_by_cell[(code, decade_of(year))].append((seconds / 60, row["title"]))

    totals = defaultdict(float)
    for codes in codes_by_film:
        for c in codes:
            if c and c != "en":
                totals[c] += 1
    chars = {c: CHARS[i] for i, c in enumerate(sorted(totals, key=lambda c: -totals[c]))}
    for film, codes in zip(films, codes_by_film):
        film["strip"] = "".join(NONE if c is None else ENGLISH if c == "en" else chars[c] for c in codes)
    order = sorted(range(len(films)), key=lambda i: (films[i]["year"], films[i]["title"]))
    films = [films[i] for i in order]

    top = sorted(minutes_by_language, key=lambda c: -sum(minutes_by_language[c].values()))
    languages = [{"code": c, "name": name(c),
                  "minutes": {label: round(minutes_by_language[c][label], 1) for _, _, label in DECADES},
                  "films": {label: [[t, round(m, 1)] for m, t in sorted(films_by_cell[(c, label)], reverse=True)[:3]
                                    if m >= 0.5] for _, _, label in DECADES}}
                 for c in top if not c.startswith("other")][:8]

    per_ceremony = defaultdict(list)
    for f in films:
        if f["share"] > 0.5:
            per_ceremony[f["year"] + 1].append([f["title"], f["langs"][0][0] if f["langs"] else "", round(f["share"], 3)])
    rq6 = json.loads((ROOT / "analysis/rq6/rq6.json").read_text())["films"]
    scripts = [{"title": f["title"], "year": f["year"], "planned": round(f["planned_share"], 4),
                "measured": round(f["measured_share"], 4), "marked": f["marked_lines"],
                "unmatched": f["marked_lines_unmatched"], "plannedLines": round(f["planned_share_lines"], 4)}
               for f in rq6 if f["status"] == "aligned" and f["measured_non_english_minutes"] >= 1]

    data = {
        "source": "Babel Strip, dataset-v1 with judges, hand labels and language corrections; 351 Best Picture "
                  "nominees released 1970-2025",
        "decades": [label for _, _, label in DECADES],
        "langs": {ch: name(c) for c, ch in chars.items()} | {ENGLISH: "English"},
        "films": [[f["title"], f["year"], round(f["share"], 4), f["strip"], f["langs"]] for f in films],
        "perCeremony": [[y, per_ceremony.get(y, [])] for y in range(1971, 2027)],
        "membership": MEMBERSHIP,
        "scripts": scripts,
        "languages": languages,
    }
    Path(out).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"{len(films)} films, {len(scripts)} script films, {len(languages)} languages, {len(chars)} minute languages -> {out}")


if __name__ == "__main__":
    main(sys.argv[1])
