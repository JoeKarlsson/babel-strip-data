"""Headline numbers for the research post that no analysis script already writes.

Film counts by amount of non-English (any, 1+ min) come from analysis/confirm/results.json,
which sums exact window seconds; shares.csv rounds each language to 0.1 min.

Reads analysis/shares.csv, data/film-details.csv each film's films/<id>/probe.json and analysis/rq6/rq6.json; writes paper/headline.json.
Run: python3 paper/headline.py
"""
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent


def language_minutes(field):
    """'sv 14.2; de 0.1' -> {'sv': 14.2, 'de': 0.1}"""
    out = {}
    for part in filter(None, (p.strip() for p in field.split(";"))):
        code, minutes = part.rsplit(" ", 1)
        out[code] = float(minutes)
    return out


def has_forced_subtitles(probe):
    """A subtitle track flagged forced, or with "forced" in its tags (some releases only name it)."""
    subs = [s for s in probe.get("streams", []) if s.get("codec_type") == "subtitle"]
    return any(s.get("disposition", {}).get("forced") or "forced" in " ".join(s.get("tags", {}).values()).lower()
               for s in subs)


def forced_subtitle_releases(imdb_ids, films_dir):
    """How many releases carry a forced subtitle track, or None when any probe.json is missing: the public dataset
    leaves them out, since they name the original file."""
    probes = [films_dir / i / "probe.json" for i in imdb_ids]
    if not all(p.exists() for p in probes):
        return None
    return sum(has_forced_subtitles(json.loads(p.read_text())) for p in probes)


def rq6_selection(rq6_films):
    """RQ6 beyond its 1-minute floor: does the film's measured share beat the script's planned share?"""
    def planned(f):
        return f["planned_share"] if f["status"] == "aligned" else f["planned_share_lines"]

    def count(films):
        return {"films": len(films), "measured_exceeds_planned": sum(f["measured_share"] > planned(f) for f in films)}

    return {
        "aligned_any_non_english": count([f for f in rq6_films if f["status"] == "aligned" and f["measured_share"] > 0]),
        "script_marks_any_line": count([f for f in rq6_films if f["marked_lines"] > 0]),
        "script_marks_any_line_under_1_min": count(
            [f for f in rq6_films if f["marked_lines"] > 0 and f["measured_non_english_minutes"] < 1]),
    }


def mostly_non_english(films, split_year=2016):
    """Nominees with over half their labeled speech not in English, before and from the Academy's 2016 membership
    push (by release year)."""
    by_year = defaultdict(list)
    for f in films:
        by_year[int(f["year"])].append(f)
    def period(years):
        fs = [f for y in years for f in by_year[y]]
        return {"nominees": len(fs), "mostly_non_english": sum(f["share"] > 0.5 for f in fs)}
    years = sorted(by_year)
    return {
        "per_year": {y: sum(f["share"] > 0.5 for f in by_year[y]) for y in years},
        f"before_{split_year}": period([y for y in years if y < split_year]),
        f"from_{split_year}": period([y for y in years if y >= split_year]),
    }


def main():
    films = list(csv.DictReader(open(ROOT / "analysis/shares.csv")))
    details = {r["imdb_id"]: r for r in csv.DictReader(open(ROOT / "data/film-details.csv"))}
    for f in films:
        f["speech"] = float(f["speech_minutes"])
        f["share"] = float(f["non_english"])
        f["langs"] = {k: v for k, v in language_minutes(f["languages"]).items() if k != "en"}
        f["non_en_min"] = sum(f["langs"].values())
        f["english_original"] = details[f["imdb_id"]]["tmdb_original_language"] == "en"

    english_original = [f for f in films if f["english_original"]]
    by_lang = defaultdict(lambda: {"minutes": 0.0, "films_1min": 0, "top": []})
    for f in films:
        for code, m in f["langs"].items():
            by_lang[code]["minutes"] += m
            if m >= 1:
                by_lang[code]["films_1min"] += 1
                by_lang[code]["top"].append((m, f["title"]))
    languages = sorted(
        ({"code": c, "minutes": round(v["minutes"], 1), "films_1min": v["films_1min"],
          "top": [t for _, t in sorted(v["top"], reverse=True)[:3]]} for c, v in by_lang.items()),
        key=lambda x: -x["minutes"])

    total_non_en = sum(f["non_en_min"] for f in films)
    eo_non_en = sum(f["non_en_min"] for f in english_original)
    top_films = sorted(films, key=lambda f: -f["non_en_min"])[:15]

    out = {
        "films": len(films),
        "english_original_films": len(english_original),
        "speech_hours": round(sum(f["speech"] for f in films) / 60, 1),
        "median_speech_minutes": median(f["speech"] for f in films),
        "non_english_minutes": round(total_non_en, 1),
        "non_english_share_of_all_speech": round(total_non_en / sum(f["speech"] for f in films), 4),
        "non_english_minutes_english_original": round(eo_non_en, 1),
        "languages_1min_somewhere": sum(1 for l in languages if l["films_1min"]),
        "releases_with_forced_subtitles": forced_subtitle_releases([f["imdb_id"] for f in films], ROOT / "films"),
        "rq6_selection": rq6_selection(json.loads((ROOT / "analysis/rq6/rq6.json").read_text())["films"]),
        "english_original_2020s_over_10pct": sorted(
            f["title"] for f in english_original if int(f["year"]) >= 2020 and f["share"] > 0.10),
        "mostly_non_english": mostly_non_english(films),
        "languages_top": languages[:15],
        "top_films": [{"title": f["title"], "year": int(f["year"]), "non_en_min": round(f["non_en_min"], 1),
                       "share": f["share"], "english_original": f["english_original"]} for f in top_films],
        "top_english_original": [{"title": f["title"], "year": int(f["year"]), "non_en_min": round(f["non_en_min"], 1),
                                  "share": f["share"]}
                                 for f in sorted(english_original, key=lambda f: -f["non_en_min"])[:10]],
    }
    (ROOT / "paper/headline.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
