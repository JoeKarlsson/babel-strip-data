"""Phase 2 exploration: candidate findings measured on the exploration half, then checked on the held-out half.

Every finding here is exploratory. Each is one function that turns a list of films into one number, so the
same function runs on both halves (analysis/explore/split.csv). A finding counts only if the held-out half
points the same way. Decade trends (H1) are left to Phase 3 on purpose.

Usage: .venv/bin/python analysis/explore/explore.py   (reads films/ and data/, writes analysis/explore/findings.json)
"""

import csv
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from fold_judges import correct, fold, hand_labels, language_corrections  # noqa: E402
from sanity import language_codes  # noqa: E402

KEPT = ROOT / "films"
FIXES = language_corrections()
NOT_LANGUAGES = {"en", "uncertain", "none", "mixed"}
SCENE_GAP = 60  # seconds: non-English windows closer than this count as one scene


def scenes(segments):
    """Merge non-English windows into scenes: [(start, end, seconds of non-English speech)]."""
    out = []
    for s in segments:
        if s["label"] in NOT_LANGUAGES:
            continue
        if out and s["start"] - out[-1][1] <= SCENE_GAP:
            out[-1] = (out[-1][0], s["end"], out[-1][2] + s["end"] - s["start"])
        else:
            out.append((s["start"], s["end"], s["end"] - s["start"]))
    return out


def subtitled_seconds(film_dir):
    """Total time an English text subtitle track is on screen, or None without one."""
    tracks = sorted(film_dir.glob("subtitles/*eng*.srt"), key=lambda p: -p.stat().st_size)
    if not tracks:
        return None
    stamp = r"(\d+):(\d+):(\d+)[,.](\d+)"
    spans = []
    for m in re.finditer(stamp + r"\s*-->\s*" + stamp, tracks[0].read_text(errors="replace")):
        g = [int(x) for x in m.groups()]
        spans.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000))
    total, end = 0.0, 0.0
    for a, b in sorted(spans):
        a = max(a, end)
        if b > a:
            total, end = total + b - a, b
    return total or None


def load_film(imdb, details, heard):
    d = KEPT / imdb
    strip = json.loads((d / "strip.json").read_text())
    judged = json.loads((d / "judged.json").read_text())["windows"]
    enrich = json.loads((d / "enrich.json").read_text())
    segs = correct(fold(strip["segments"], judged, heard.get(imdb, {})), FIXES.get(imdb, {}))
    seconds = Counter()
    for s in segs:
        seconds[s["label"]] += s["end"] - s["start"]
    speech = sum(seconds.values())
    non_en = sum(v for k, v in seconds.items() if k not in NOT_LANGUAGES)
    labeled = speech - seconds["uncertain"]
    duration = strip["duration"]
    thirds = [0.0, 0.0, 0.0]
    for s in segs:
        if s["label"] not in NOT_LANGUAGES:
            thirds[min(2, int(3 * s["start"] / duration))] += s["end"] - s["start"]
    by_label = {w["start"]: w for w in enrich["windows"]}
    db = defaultdict(list)
    for s in segs:
        w = by_label.get(s["start"])
        if w and w.get("dialogue_db") is not None and s["label"] != "uncertain":
            db["en" if s["label"] == "en" else "other"].append(w["dialogue_db"])
    speaker_langs = defaultdict(Counter)
    for s in segs:
        w = by_label.get(s["start"])
        if w and s["label"] not in ("uncertain",):
            speaker_langs[w["speaker"]]["en" if s["label"] == "en" else "other"] += s["end"] - s["start"]
    det = details.get(imdb, {})
    return {
        "imdb": imdb, "title": det.get("title", imdb), "year": int(det.get("year") or 0),
        "speech": speech, "non_en": non_en, "share": non_en / labeled if labeled else 0.0,
        "uncertain_share": seconds["uncertain"] / speech if speech else 0.0,
        "languages": {k: v for k, v in seconds.items() if k not in NOT_LANGUAGES},
        "scenes": scenes(segs), "thirds": thirds, "segments": segs, "duration": duration,
        "db_en": statistics.median(db["en"]) if db["en"] else None,
        "db_other": statistics.median(db["other"]) if len(db["other"]) >= 5 else None,
        "bilingual_other": sum(c["other"] for c in speaker_langs.values() if c["en"] >= 10),
        "subtitled": subtitled_seconds(d),
        "listed": language_codes(det.get("imdb_languages", "")) if det.get("imdb_languages") else set(),
        "genres": {g.strip() for g in det.get("genres", "").split(",") if g.strip()},
        # set partly outside the US, from Wikidata's setting countries; None when Wikidata has no setting country
        "abroad": (lambda c: None if not c else bool(c - {"United States"}))(
            {x.strip() for x in det.get("narrative_countries", "").split(";") if x.strip()}),
        "original_en": det.get("tmdb_original_language", "en") == "en",
        "box_office": float(det["box_office_us"]) if det.get("box_office_us", "").replace(".", "").isdigit() else None,
        "won": det.get("won") == "yes",
    }


def median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def spearman(pairs):
    pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
    if len(pairs) < 10:
        return None
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            for k in range(i, j + 1):
                r[order[k]] = (i + j) / 2
            i = j + 1
        return r
    x, y = ranks([a for a, _ in pairs]), ranks([b for _, b in pairs])
    mx, my = statistics.mean(x), statistics.mean(y)
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    den = (sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y)) ** 0.5
    return num / den if den else None


def with_foreign(films, minutes=1):
    return [f for f in films if f["non_en"] >= 60 * minutes]


def en_original(films):
    return [f for f in films if f["original_en"]]


def gap(films, in_group):
    """Percentage points: share of films with 1+ min of non-English in the group minus outside it.
    Shares are mostly near zero, so medians can't tell groups apart; how often a film has any can."""
    def rate(fs):
        return len(with_foreign(fs)) / len(fs) if fs else 0.0
    return 100 * (rate([f for f in films if in_group(f)]) - rate([f for f in films if not in_group(f)]))


# Each candidate: (key, description, function of a list of films -> one number, touches a pre-registered prediction)
CANDIDATES = [
    ("any_foreign", "Share of films with at least 1 minute of non-English speech",
     lambda fs: len(with_foreign(fs)) / len(fs), None),
    ("over_10pct", "Share of films with over 10% of labeled speech not in English",
     lambda fs: sum(f["share"] > 0.10 for f in fs) / len(fs), None),
    ("top10_concentration", "Share of all non-English minutes held by the top 10% of films",
     lambda fs: sum(sorted((f["non_en"] for f in fs), reverse=True)[:max(1, len(fs) // 10)]) / sum(f["non_en"] for f in fs), None),
    ("one_scene", "Median share of a film's non-English speech that falls in its single biggest scene (films with 1+ min)",
     lambda fs: median([max(s[2] for s in f["scenes"]) / f["non_en"] for f in with_foreign(fs)]), None),
    ("scene_count", "Median number of non-English scenes per film (films with 1+ min; windows under 60 s apart join)",
     lambda fs: median([len(f["scenes"]) for f in with_foreign(fs)]), None),
    ("first_third", "Share of films (1+ min) with more non-English in the first third than the last third",
     lambda fs: sum(f["thirds"][0] > f["thirds"][2] for f in with_foreign(fs)) / len(with_foreign(fs)), "H5"),
    ("listed_unheard", "Share of IMDb-listed non-English languages heard for under 1 minute",
     lambda fs: (lambda pairs: sum(p for p in pairs) / len(pairs))(
         [f["languages"].get(l, 0) < 60 for f in fs for l in f["listed"] - {"en"}]), "H4a"),
    ("war_vs_rest", "Films with 1+ min of non-English: War films minus all others (percentage points)",
     lambda fs: gap(fs, lambda f: "War" in f["genres"]), None),
    ("abroad_vs_us", "Films with 1+ min of non-English: set partly outside the US minus set only in the US (percentage points)",
     lambda fs: gap([f for f in fs if f["abroad"] is not None], lambda f: f["abroad"]), None),
    ("any_foreign_en_original", "Share of English-original films (TMDB) with at least 1 minute of non-English speech",
     lambda fs: len(with_foreign(en_original(fs))) / len(en_original(fs)), None),
    ("abroad_still_english", "Share of English-original films set partly outside the US with under 1 minute of non-English",
     lambda fs: (lambda g: 1 - len(with_foreign(g)) / len(g))([f for f in en_original(fs) if f["abroad"]]), None),
    ("abroad_vs_us_en_original", "As abroad_vs_us, English-original films only (percentage points)",
     lambda fs: gap([f for f in en_original(fs) if f["abroad"] is not None], lambda f: f["abroad"]), None),
    ("box_office_rho", "Rank correlation of US box office with non-English share",
     lambda fs: spearman([(f["box_office"], f["share"]) for f in fs]), None),
    ("winners_vs_rest", "Films with 1+ min of non-English: winners minus other nominees (percentage points)",
     lambda fs: gap(fs, lambda f: f["won"]), None),
    ("winners_vs_rest_en_original", "As winners_vs_rest, English-original films only (percentage points)",
     lambda fs: gap(en_original(fs), lambda f: f["won"]), None),
    ("quieter_foreign", "Median dB difference, non-English minus English windows within a film (films with 5+ non-English windows)",
     lambda fs: median([f["db_other"] - f["db_en"] for f in fs if f["db_other"] is not None and f["db_en"] is not None]), None),
    ("bilingual_voices", "Share of non-English speech spoken by voices also heard in English (10+ s) (films with 1+ min)",
     lambda fs: sum(f["bilingual_other"] for f in with_foreign(fs)) / sum(f["non_en"] for f in with_foreign(fs)), None),
    ("speech_coverage", "Median measured speech as a share of English-subtitled time",
     lambda fs: median([f["speech"] / f["subtitled"] for f in fs if f["subtitled"]]), None),
    ("uncertain_median", "Median share of speech left uncertain after judges and hand labels",
     lambda fs: median([f["uncertain_share"] for f in fs]), None),
]


def language_table(fs):
    minutes, films = Counter(), Counter()
    top = defaultdict(list)
    for f in fs:
        for lang, sec in f["languages"].items():
            minutes[lang] += sec / 60
            if sec >= 60:
                films[lang] += 1
            top[lang].append((sec, f["title"]))
    return [(lang, round(m, 1), films[lang], [t for _, t in sorted(top[lang], reverse=True)[:3]])
            for lang, m in minutes.most_common(15)]


def main():
    details = {r["imdb_id"]: r for r in csv.DictReader(open(ROOT / "data/film-details.csv"))}
    for r in csv.DictReader(open(ROOT / "lists/best-picture-nominees.csv")):
        details.setdefault(r["imdb_id"], {})["won"] = r["won"]
    halves = defaultdict(list)
    for r in csv.DictReader(open(ROOT / "analysis/explore/split.csv")):
        halves[r["half"]].append(r["imdb_id"])
    heard = hand_labels()
    films = {h: [load_film(i, details, heard) for i in ids] for h, ids in halves.items()}
    results = []
    for key, text, fn, prediction in CANDIDATES:
        values = {h: fn(fs) for h, fs in films.items()}
        results.append({"key": key, "finding": text, "touches": prediction,
                        **{h: None if v is None else round(v, 3) for h, v in values.items()}})
    out = {"candidates": results, "languages_explore": language_table(films["explore"]),
           "languages_holdout": language_table(films["holdout"]),
           "surprises_explore": {
               "near_zero_speech": [(f["title"], round(f["speech"] / 60, 1)) for f in films["explore"] if f["speech"] < 20 * 60],
               "low_coverage": sorted(((f["title"], round(f["speech"] / f["subtitled"], 2)) for f in films["explore"]
                                       if f["subtitled"] and f["speech"] / f["subtitled"] < 0.45), key=lambda x: x[1]),
               "unlisted_heard": sorted(((f["title"], l, round(s / 60, 1)) for f in films["explore"] for l, s in f["languages"].items()
                                         if l not in f["listed"] and s >= 180), key=lambda x: -x[2])}}
    (ROOT / "analysis/explore/findings.json").write_text(json.dumps(out, indent=1, default=list))
    for r in results:
        print(f"{r['key']:22} explore {r['explore']!s:>8}  holdout {r['holdout']!s:>8}  {r['touches'] or ''}")


if __name__ == "__main__":
    main()
