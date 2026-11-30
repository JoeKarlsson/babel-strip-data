"""Phase 3, confirmatory: H1-H5 from hypotheses.md, tested as written on all 351 nominees (dataset-v1).

Every headline number is also computed four other ways (sensitivity): with every uncertain window counted as
English (low) or as not English (high), with the local models only (no judges, no hand labels), and without the
films measured from another cut. RQ6 is in analysis/rq6/.

Usage: .venv/bin/python analysis/confirm/confirm.py   (reads analysis/shares.csv, films/, data/; writes results.json)
"""

import csv
import json
import random
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis/explore"))
from explore import NOT_LANGUAGES, load_film  # noqa: E402
from fold_judges import fold, hand_labels  # noqa: E402
from sanity import language_codes  # noqa: E402

SEED = 20261129
REPS = 10_000
# Measured from a cut other than the nominated one (STATUS item 9, DECISIONS 2026-11-18 and 2026-11-23)
OTHER_CUT = {"tt0099674", "tt0172495", "tt0102138", "tt0067919", "tt0080009", "tt0067328", "tt0101414", "tt0076759"}
SHARE_COLUMNS = {"main": "non_english", "low": "low", "high": "high", "local only": "local_non_english"}
DECADES = [(1970, 1979), (1980, 1989), (1990, 1999), (2000, 2009), (2010, 2019), (2020, 2025)]
EARLY, LATE = (1970, 1989), (2010, 2025)
ONE_MINUTE = 60


def bootstrap(values, statistic, rng):
    """95% percentile interval of a statistic over films resampled with replacement."""
    draws = sorted(statistic(rng.choices(values, k=len(values))) for _ in range(REPS))
    return [round(draws[int(0.025 * REPS)], 4), round(draws[int(0.975 * REPS) - 1], 4)]


def in_years(rows, span):
    return [r for r in rows if span[0] <= r["year"] <= span[1]]


def h1(rows, column, rng):
    """Median non-English share by decade; prediction holds if the 2010-25 median is at least double the 1970-89
    one and the two bootstrap intervals don't overlap."""
    shares = lambda rs: [r[column] for r in rs]
    early, late = shares(in_years(rows, EARLY)), shares(in_years(rows, LATE))
    early_ci, late_ci = bootstrap(early, statistics.median, rng), bootstrap(late, statistics.median, rng)
    early_median, late_median = statistics.median(early), statistics.median(late)
    return {
        "n": len(rows),
        "by_decade": [{"decade": f"{a}-{b}", "n": len(d), "median": round(statistics.median(d), 4),
                       "mean": round(statistics.mean(d), 4), "over_10pct": round(sum(x > 0.10 for x in d) / len(d), 3)}
                      for a, b in DECADES for d in [shares(in_years(rows, (a, b)))]],
        "early": {"n": len(early), "median": early_median, "ci": early_ci},
        "late": {"n": len(late), "median": late_median, "ci": late_ci},
        "doubled": late_median >= 2 * early_median and late_median > 0,
        "intervals_overlap": early_ci[1] >= late_ci[0],
        "supported": late_median >= 2 * early_median and late_median > 0 and early_ci[1] < late_ci[0],
    }


def h2(rows, column, min_seconds, rng):
    """Among films with non-English speech, the share with it under 5% of their speech; prediction: over half."""
    with_any = [r for r in rows if r["non_en_seconds"] >= min_seconds]
    under = [r[column] < 0.05 for r in with_any]
    return {"n": len(with_any), "under_5pct": sum(under), "share": round(sum(under) / len(under), 3),
            "ci": bootstrap(under, lambda xs: sum(xs) / len(xs), rng), "supported": sum(under) / len(under) > 0.5}


def h4(films, rows_by_id, imdb_lists):
    """H4a: share of IMDb-listed non-English languages heard for under a minute (prediction: at least 30%), over
    the listed languages Whisper can name; the ones it can't (Sioux, Sicilian) are counted apart.
    H4b: films over 10% non-English whose IMDb list is English only (prediction: at least one)."""
    names = lambda i: [n.strip() for n in imdb_lists[i].split(",") if n.strip()]
    listed = [(f["imdb"], lang, f["languages"].get(lang, 0)) for f in films for lang in sorted(f["listed"] - {"en"})]
    unheard = [x for x in listed if x[2] < ONE_MINUTE]
    english_only = [{"title": f["title"], "year": f["year"], "share": rows_by_id[f["imdb"]]["non_english"]}
                    for f in films if names(f["imdb"]) == ["English"] and rows_by_id[f["imdb"]]["non_english"] > 0.10]
    unnamed = {n for f in films for n in names(f["imdb"]) if not language_codes(n)}
    return {"h4a": {"listed": len(listed), "under_1_min": len(unheard), "share": round(len(unheard) / len(listed), 3),
                    "supported": len(unheard) / len(listed) >= 0.30,
                    "listed_whisper_cannot_name": sum(n in unnamed for f in films for n in names(f["imdb"])),
                    "names_whisper_cannot_name": sorted(unnamed)},
            "h4b": {"films": english_only, "supported": bool(english_only)},
            "unlisted_heard_over_1_min": sorted(
                [(f["title"], lang, round(sec / 60, 1)) for f in films for lang, sec in f["languages"].items()
                 if lang not in f["listed"] and sec >= ONE_MINUTE and not lang.startswith("other")], key=lambda x: -x[2])}


def first_fifth(film):
    """Share of a film's non-English speech that starts in the first 20% of its runtime."""
    cut = 0.2 * film["duration"]
    return sum(s["end"] - s["start"] for s in film["segments"]
               if s["label"] not in NOT_LANGUAGES and s["start"] < cut) / film["non_en"]


def with_labels(film, segments):
    """The film with its windows relabeled; non_en recomputed to match."""
    return film | {"segments": segments,
                   "non_en": sum(s["end"] - s["start"] for s in segments if s["label"] not in NOT_LANGUAGES)}


def h5_sensitivity(films, local_segments_of):
    """Median first-fifth share among films with 1+ min, with uncertain windows counted as non-English (high), with
    the local models alone (local only), and without the other cuts. The low version (uncertain as English) is the
    main result: uncertain windows never count as non-English there."""
    versions = {
        "high": [with_labels(f, [s | {"label": "xx"} if s["label"] == "uncertain" else s for s in f["segments"]])
                 for f in films],
        "local only": [with_labels(f, local_segments_of(f["imdb"])) for f in films],
        "without other cuts": [f for f in films if f["imdb"] not in OTHER_CUT],
    }
    out = {}
    for name, fs in versions.items():
        shares = [first_fifth(f) for f in fs if f["non_en"] >= ONE_MINUTE]
        out[name] = {"n": len(shares), "median_first_fifth": round(statistics.median(shares), 3),
                     "over_half": round(sum(x > 0.5 for x in shares) / len(shares), 3)}
    return out


def local_segments(film):
    return json.loads((ROOT / "films" / film / "strip.json").read_text())["segments"]


def h5(films, rng):
    """Read as written, the first 20% holds more of a film's non-English speech than the other 80% (over half).
    The weaker reading, more than its 20% of runtime, is reported next to it. Second prediction: weaker after 2000."""
    with_foreign = [f for f in films if f["non_en"] >= ONE_MINUTE]
    shares = [first_fifth(f) for f in with_foreign]
    before = [first_fifth(f) for f in with_foreign if f["year"] < 2000]
    after = [first_fifth(f) for f in with_foreign if f["year"] >= 2000]
    rate = lambda xs, bar: sum(x > bar for x in xs) / len(xs)
    return {
        "n": len(with_foreign), "median_first_fifth": round(statistics.median(shares), 3),
        "median_ci": bootstrap(shares, statistics.median, rng),
        "over_half": round(rate(shares, 0.5), 3), "over_half_ci": bootstrap(shares, lambda xs: rate(xs, 0.5), rng),
        "over_fifth": round(rate(shares, 0.2), 3), "over_fifth_ci": bootstrap(shares, lambda xs: rate(xs, 0.2), rng),
        "pooled": round(sum(s * f["non_en"] for s, f in zip(shares, with_foreign)) / sum(f["non_en"] for f in with_foreign), 3),
        "supported_as_written": statistics.median(shares) > 0.5,
        "before_2000": {"n": len(before), "median": round(statistics.median(before), 3),
                        "ci": bootstrap(before, statistics.median, rng), "over_fifth": round(rate(before, 0.2), 3)},
        "from_2000": {"n": len(after), "median": round(statistics.median(after), 3),
                      "ci": bootstrap(after, statistics.median, rng), "over_fifth": round(rate(after, 0.2), 3)},
    }


TAG_ONLY = re.compile(r"^\W*[\[(][^\])]*[\])]\W*$")  # a cue that is only "[speaking German]" or "(in French)"


def cues(path):
    """[(start, end, translates)] from an SRT; translates is False for a cue that's only a bracketed tag."""
    stamp = r"(\d+):(\d+):(\d+)[,.](\d+)"
    text = path.read_text(errors="replace").replace("\r", "")
    out = []
    for block in re.split(r"\n\s*\n", text):
        m = re.search(stamp + r"\s*-->\s*" + stamp, block)
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        words = re.sub(r"<[^>]+>|\{[^}]+\}", "", block[m.end():]).strip()
        out.append((g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000, g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000,
                    not TAG_ONLY.match(words.replace("\n", " ")) if words else False))
    return out


def subtitle_coverage(film):
    """Of a film's non-English speech, the share under an English subtitle that translates it, and the share
    under a cue that only names the language. Uses the largest English text track of the measured release, which
    is in sync with the measured audio. None when the release has no English text track."""
    tracks = sorted((ROOT / "films" / film["imdb"]).glob("subtitles/*eng*.srt"), key=lambda p: -p.stat().st_size)
    if not tracks:
        return None
    spans = cues(tracks[0])
    translated = tagged = 0.0
    for s in film["segments"]:
        if s["label"] in NOT_LANGUAGES:
            continue
        mid = (s["start"] + s["end"]) / 2
        hit = [t for a, b, t in spans if a - 0.5 <= mid <= b + 0.5]
        seconds = s["end"] - s["start"]
        translated += seconds if any(hit) else 0
        tagged += seconds if hit and not any(hit) else 0
    return {"translated": translated / film["non_en"], "tagged": tagged / film["non_en"], "track": tracks[0].name}


def h3(films, rng):
    """Over time, more of the non-English speech in English-original films is translated on screen, and less is
    left as a bare "[speaking German]" tag. Measured on films with 1+ minute of non-English speech whose release
    carries an English text subtitle track (Dune: Part Two and Sinners have none, so they drop out); analysis/findings.md
    says why this replaces the forced-track count."""
    rows = []
    for f in films:
        if f["original_en"] and f["non_en"] >= ONE_MINUTE:
            c = subtitle_coverage(f)
            if c:
                rows.append({"title": f["title"], "year": f["year"], **{k: round(v, 3) if isinstance(v, float) else v
                                                                          for k, v in c.items()}})
    period = lambda a, b: [r for r in rows if a <= r["year"] <= b]
    out = {"n": len(rows), "films": sorted(rows, key=lambda r: r["year"])}
    for name, (a, b) in {"1970-1999": (1970, 1999), "2000-2025": (2000, 2025)}.items():
        rs = period(a, b)
        out[name] = {"n": len(rs),
                     "median_translated": round(statistics.median([r["translated"] for r in rs]), 3) if rs else None,
                     "median_translated_ci": bootstrap([r["translated"] for r in rs], statistics.median, rng) if rs else None,
                     "median_tagged": round(statistics.median([r["tagged"] for r in rs]), 3) if rs else None,
                     "any_tag": round(sum(r["tagged"] > 0 for r in rs) / len(rs), 3) if rs else None}
    return out


def pipeline_labels(film):
    """{window start: (local label, final label)}: the local models alone, and with the judges folded in,
    both before any hand label."""
    d = ROOT / "films" / film
    segments = json.loads((d / "strip.json").read_text())["segments"]
    local = {s["start"]: s["label"] for s in segments}
    return {s["start"]: (local[s["start"]], s["label"])
            for s in fold(segments, json.loads((d / "judged.json").read_text())["windows"])}


def hand_label_agreement(heard, years, labels_of=pipeline_labels):
    """Per decade, how often the pipeline agrees with the labeler on English vs not, over windows the labeler heard
    clearly and the pipeline labeled, and of those the labeler heard as not English, how many the pipeline caught
    (heard_not_english, caught_not_english; missed_via_judges counts misses the judges called English after the
    local models left them uncertain), and how many films the clips came from. Also, of the windows the pipeline left uncertain, how many the labeler heard
    as not English."""
    by_decade = {f"{a}-{b}": {"films": 0, "clear": 0, "agree": 0, "heard_not_english": 0, "caught_not_english": 0,
                                 "missed_via_judges": 0,
                                 "uncertain_heard": 0, "uncertain_not_english": 0} for a, b in DECADES}
    for film, labels in heard.items():
        if film not in years:  # alternate cuts kept for comparison
            continue
        pair = labels_of(film)
        local = {start: loc for start, (loc, _) in pair.items()}
        label = {start: final for start, (_, final) in pair.items()}
        row = next(v for (a, b), v in zip(DECADES, by_decade.values()) if a <= years[film] <= b)
        row["films"] += 1
        for start, ear in labels.items():
            if ear not in ("en", "other") or start not in label:
                continue
            if label[start] == "uncertain":
                row["uncertain_heard"] += 1
                row["uncertain_not_english"] += ear == "other"
            elif label[start] not in ("mixed", "none"):
                row["clear"] += 1
                row["agree"] += (ear == "en") == (label[start] == "en")
                row["heard_not_english"] += ear == "other"
                row["caught_not_english"] += ear == "other" and label[start] != "en"
                row["missed_via_judges"] += ear == "other" and label[start] == "en" and local[start] == "uncertain"
    return by_decade


def main():
    rng = random.Random(SEED)
    details = {r["imdb_id"]: r for r in csv.DictReader(open(ROOT / "data/film-details.csv"))}
    for r in csv.DictReader(open(ROOT / "lists/best-picture-nominees.csv")):
        details.setdefault(r["imdb_id"], {}).update(won=r["won"], year=r["release_year"])  # the list's year, as shares.csv
    heard = hand_labels()
    films = [load_film(i, details, heard) for i in sorted(details)]
    rows = []
    for r in csv.DictReader(open(ROOT / "analysis/shares.csv")):
        rows.append({"imdb": r["imdb_id"], "year": int(r["year"]),
                     "original_en": details[r["imdb_id"]].get("tmdb_original_language", "en") == "en",
                     **{c: float(r[c] or 0) for c in SHARE_COLUMNS.values()}})
    non_en = {f["imdb"]: f["non_en"] for f in films}
    for r in rows:
        r["non_en_seconds"] = non_en[r["imdb"]]
    assert len(rows) == len(films) == 351, (len(rows), len(films))
    subsets = {"all": rows, "English-original": [r for r in rows if r["original_en"]],
               "without other cuts": [r for r in rows if r["imdb"] not in OTHER_CUT]}
    results = {
        "dataset": "dataset-v1", "seed": SEED, "bootstrap_reps": REPS,
        "H1": {f"{subset} / {label}": h1(rs, column, rng) for subset, rs in subsets.items()
               for label, column in SHARE_COLUMNS.items() if subset == "all" or label == "main"},
        "H2": {f"{label} / {name}": h2(rows, column, seconds, rng)
               for name, seconds in {"1+ min": 60, "10+ s": 10, "any": 1e-9}.items()
               for label, column in SHARE_COLUMNS.items() if name == "1+ min" or label == "main"},
        "H3": h3(films, rng),
        "H4": h4(films, {r["imdb"]: r for r in rows}, {i: d.get("imdb_languages", "") for i, d in details.items()}),
        "H5": h5(films, rng),
        "H5 sensitivity": h5_sensitivity(films, local_segments),
        "accuracy_by_decade": [{"decade": f"{a}-{b}", "median_uncertain_share": round(statistics.median(
            [f["uncertain_share"] for f in films if a <= f["year"] <= b]), 4)} for a, b in DECADES],
        # only the rounds that sampled windows at random; the suspect and Dances with Wolves rounds picked hard windows
        "hand_label_agreement_by_decade": hand_label_agreement(hand_labels(skip=("suspect", "wolves")),
                                                               {f["imdb"]: f["year"] for f in films}),
    }
    (ROOT / "analysis/confirm/results.json").write_text(json.dumps(results, indent=1, default=list))
    for key, value in results["H1"].items():
        print(f"H1 {key:32} early {value['early']['median']:.4f} {value['early']['ci']}  late {value['late']['median']:.4f} "
              f"{value['late']['ci']}  supported={value['supported']}")
    for key, value in results["H2"].items():
        print(f"H2 {key:20} {value['under_5pct']}/{value['n']} = {value['share']} {value['ci']}")
    h = results["H4"]
    print(f"H4a {h['h4a']['under_1_min']}/{h['h4a']['listed']} = {h['h4a']['share']}   H4b {h['h4b']['films']}")
    print("H5", {k: v for k, v in results["H5"].items()})
    print("H3", {k: v for k, v in results["H3"].items() if k != "films"})
    print("uncertain by decade", results["accuracy_by_decade"])
    print("hand labels by decade", results["hand_label_agreement_by_decade"])


if __name__ == "__main__":
    main()
