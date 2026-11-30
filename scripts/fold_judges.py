"""Fold the cloud judges' verdicts and hand labels into each film's language shares, next to the local-only figures.

strip.json stays the local measurement and is never changed. Here, each window the local models left
"uncertain" takes the language at least two of three judges agreed on (judged.json). Judged "none"
(no speech) leaves the speech total. "mixed" and unresolved windows stay uncertain, so they still
widen the range. Windows the local models labeled are never overridden.
Windows still uncertain after the judges take a hand label from analysis/hand-labels-*.json when there
is one (a second listen, the *-review files, wins over the first). By ear a labeler can only tell English
from not English, so "other" counts as non-English with no language name.
Last, analysis/language-corrections.json renames a misnamed language in one film (Somali heard as Arabic in Captain
Phillips). It only swaps one non-English name for another, so no share changes, only the language names.

Usage: .venv/bin/python scripts/fold_judges.py   (reads films/*/, writes analysis/shares.csv)
"""

import csv
import json
from collections import Counter
from pathlib import Path

from babel_strip import non_english_summary

ROOT = Path(__file__).resolve().parent.parent
KEEP_UNCERTAIN = {None, "mixed"}
BY_EAR = {"en": "en", "other": "other:by-ear", "none": "none"}  # "mixed" and "unsure" stay uncertain


def fold(segments, judged_windows, heard=None):
    verdicts = {w["start"]: w["judged"] for w in judged_windows if w["label"] == "uncertain"}
    folded = []
    for seg in segments:
        verdict = verdicts.get(seg["start"]) if seg["label"] == "uncertain" else None
        if seg["label"] == "uncertain" and verdict in KEEP_UNCERTAIN:
            verdict = BY_EAR.get((heard or {}).get(seg["start"]), verdict)
        if verdict == "none":
            continue
        folded.append({**seg, "label": verdict} if verdict not in KEEP_UNCERTAIN else seg)
    return folded


def seconds_by_language(segments):
    totals = Counter()
    for seg in segments:
        totals[seg["label"]] += seg["end"] - seg["start"]
    return totals


def hand_labels(skip=()):
    """{film: {window start: what the labeler heard}}, review files applied last; files whose name holds a word in
    skip are left out."""
    files = sorted((p for p in (ROOT / "analysis").glob("hand-labels-*.json") if not any(w in p.name for w in skip)),
                   key=lambda p: ("-review" in p.name, p.name))
    heard = {}
    for path in files:
        for item in json.loads(path.read_text()):
            heard.setdefault(item["film"], {})[item["start"]] = item["heard"]
    return heard


def language_corrections():
    """{film: {wrong code: right code}} from analysis/language-corrections.json."""
    fixes = {}
    for item in json.loads((ROOT / "analysis/language-corrections.json").read_text()):
        if "en" in (item["from"], item["to"]):
            raise ValueError(f"a correction may only rename a non-English language: {item}")
        fixes.setdefault(item["film"], {})[item["from"]] = item["to"]
    return fixes


def correct(segments, renames):
    return [{**s, "label": renames.get(s["label"], s["label"])} for s in segments]


def row(imdb, film, segments, judged_windows, heard, renames=None):
    folded_segments = correct(fold(segments, judged_windows, heard), renames or {})
    local, folded = non_english_summary(segments), non_english_summary(folded_segments)
    languages = seconds_by_language(folded_segments)
    top = sorted(((l, s) for l, s in languages.items() if l not in ("en", "uncertain")), key=lambda x: -x[1])
    return {"imdb_id": imdb, "year": film.get("release_year", ""), "title": film.get("title", imdb),
            "won": film.get("won", ""), "speech_minutes": round(sum(languages.values()) / 60, 1),
            "local_non_english": local["labeled_non_english"], "local_low": local["low"], "local_high": local["high"],
            "non_english": folded["labeled_non_english"], "low": folded["low"], "high": folded["high"],
            "uncertain_minutes": round(languages.get("uncertain", 0) / 60, 1),
            "languages": "; ".join(f"{l} {s / 60:.1f}" for l, s in top)}


def main():
    films = {r["imdb_id"]: r for r in csv.DictReader(open(ROOT / "lists/best-picture-nominees.csv"))}
    heard, fixes, rows = hand_labels(), language_corrections(), []
    for strip in sorted((ROOT / "films").glob("tt*/strip.json")):
        judged = strip.with_name("judged.json")
        windows = json.loads(judged.read_text())["windows"] if judged.exists() else []
        rows.append(row(strip.parent.name, films.get(strip.parent.name, {}), json.loads(strip.read_text())["segments"], windows,
                        heard.get(strip.parent.name, {}), fixes.get(strip.parent.name, {})))
    rows.sort(key=lambda r: -(r["non_english"] or 0))
    out = ROOT / "analysis/shares.csv"
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} films -> {out}")


if __name__ == "__main__":
    main()
