"""Build the hand-labeling page: a blind sample of speech windows for a person to label by ear.

The labeler hears each clip with no model label shown and picks English, Not English, Mixed, No speech
or Can't tell. A labeler who doesn't speak the other language can still answer English vs not
English reliably (see DECISIONS.md, 2026-11-16), and that split is what the non-English share rests on.
Per film: half the clips from windows the pipeline called English, half from the rest (other
languages and uncertain), in random order across films, so the labeler can't guess from position.

Usage: .venv/bin/python scripts/make_labeling.py tt0361748 tt0071562 ...   (writes media/labeling/)
       .venv/bin/python scripts/make_labeling.py --page decades tt0068646 ...   (writes media/labeling/decades.html,
       with its own saved labels, so a second round doesn't mix with the first;
       --page decades --per-film 15 tt... takes 15 windows a film instead of 40)
       .venv/bin/python scripts/make_labeling.py --suspect tt1825683 ...   (writes media/labeling/suspect.html: per film,
       windows still uncertain after the judges and the English windows Whisper was least sure of, to find
       non-English speech hiding as English or uncertain, e.g. Xhosa in Black Panther, which Whisper doesn't know)
       .venv/bin/python scripts/make_labeling.py --review labels.json   (writes media/labeling/review.html:
       only the clips where the labeler and the pipeline disagree, each showing both earlier answers)
Labels are saved in the browser as you go; "Download labels" writes labels.json for analysis/.
"""

import json
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "media/labeling"
PER_FILM = 40
SEED = 20261117


def sample(segments, rng, per_film=PER_FILM):
    english = [s for s in segments if s["label"] == "en" and s["end"] - s["start"] >= 2]
    other = [s for s in segments if s["label"] != "en" and s["end"] - s["start"] >= 2]
    half = per_film // 2
    return rng.sample(english, min(half, len(english))) + rng.sample(other, min(per_film - half, len(other)))


def suspects(segments, judged_windows, rng, unresolved=15, least_sure=8):
    verdicts = {w["start"]: w["judged"] for w in judged_windows}
    still_uncertain = [s for s in segments if s["label"] == "uncertain" and verdicts.get(s["start"]) in (None, "mixed")]
    english = sorted((s for s in segments if s["label"] == "en"), key=lambda s: s["whisper"][1])
    return rng.sample(still_uncertain, min(unresolved, len(still_uncertain))) + english[:least_sure]


NAMES = {"en": "English", "other": "Not English", "ar": "Arabic", "de": "German", "es": "Spanish", "fr": "French",
         "hi": "Hindi", "it": "Italian", "ja": "Japanese", "uncertain": "uncertain"}
HEARD = {"en": "English", "other": "Not English", "mixed": "Both in one clip", "none": "No speech", "unsure": "Can't tell"}


def disagreements(labels, strips):
    """Clips heard clearly (English or not) where the pipeline's label says the opposite."""
    out = []
    for item in labels:
        seg = next(s for s in strips[item["film"]] if s["start"] == item["start"])
        pipeline = "en" if seg["label"] == "en" else "other"
        if item["heard"] in ("en", "other") and seg["label"] != "uncertain" and pipeline != item["heard"]:
            out.append({**{k: item[k] for k in ("id", "film", "start", "end", "clip")},
                        "note": f"Last time you said: {HEARD[item['heard']]}. "
                                f"The pipeline said: {NAMES.get(seg['label'], seg['label'])} "
                                f"(Whisper: {NAMES.get(seg['whisper'][0], seg['whisper'][0])} {seg['whisper'][1]:.0%}; "
                                f"Qwen: {NAMES.get(seg['qwen'], seg['qwen'])})."})
    return out


def write_page(items, name, key):
    page = (Path(__file__).parent / "labeling.html").read_text()
    (OUT / name).write_text(page.replace("/*ITEMS*/[]", json.dumps(items)).replace("/*KEY*/", key))
    print(f"{len(items)} clips -> {OUT / name}")


def main():
    if sys.argv[1] == "--review":
        labels = json.loads(Path(sys.argv[2]).read_text())
        strips = {f: json.loads((ROOT / "films" / f / "strip.json").read_text())["segments"] for f in {i["film"] for i in labels}}
        return write_page(disagreements(labels, strips), "review.html", "review-")
    if sys.argv[1] == "--suspect":
        page, films = "suspect", sys.argv[2:]
    else:
        page, films = ("index", sys.argv[1:]) if sys.argv[1] != "--page" else (sys.argv[2], sys.argv[3:])
    per_film = PER_FILM
    if films[:1] == ["--per-film"]:
        per_film, films = int(films[1]), films[2:]
    rng = random.Random(SEED)
    (OUT / "clips").mkdir(parents=True, exist_ok=True)
    items = []
    for imdb in films:
        film = ROOT / "films" / imdb
        segments = json.loads((film / "strip.json").read_text())["segments"]
        chosen = (suspects(segments, json.loads((film / "judged.json").read_text())["windows"], rng)
                  if page == "suspect" else sample(segments, rng, per_film))
        for seg in chosen:
            clip = f"clips/{imdb}-{seg['start']:07.1f}.m4a"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(seg["start"]), "-to", str(seg["end"]), "-i",
                            film / "dialogue.opus", "-c:a", "aac", "-b:a", "64k", OUT / clip], check=True)
            items.append({"id": f"{imdb}-{seg['start']:.1f}", "film": imdb, "start": seg["start"], "end": seg["end"],
                          "clip": clip})
    rng.shuffle(items)
    write_page(items, f"{page}.html", "" if page == "index" else f"{page}-")


if __name__ == "__main__":
    main()
