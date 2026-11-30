"""Compare two runs of babel_strip on the same audio, window by window (e.g. the Mac's strip.json
against a rerun on another machine's strip.server.json). Usage: compare_strips.py A.json B.json"""

import json
import sys

NOT_LANGUAGES = {"uncertain", "none", "mixed"}


def english_or_not(label):
    return None if label in NOT_LANGUAGES else label == "en"


def compare(a, b):
    """Windows are matched by start time. Returns agreement shares and seconds per label on each side."""
    b_by_start = {round(s["start"], 1): s for s in b["segments"]}
    pairs = [(s, b_by_start[round(s["start"], 1)]) for s in a["segments"] if round(s["start"], 1) in b_by_start]
    n = len(pairs) or 1
    flips = sum(1 for x, y in pairs if None not in (english_or_not(x["label"]), english_or_not(y["label"]))
                and english_or_not(x["label"]) != english_or_not(y["label"]))
    return {
        "windows": [len(a["segments"]), len(b["segments"]), len(pairs)],
        "same_label": round(sum(x["label"] == y["label"] for x, y in pairs) / n, 4),
        "same_qwen": round(sum(x["qwen"] == y["qwen"] for x, y in pairs) / n, 4),
        "same_whisper": round(sum(x["whisper"][0] == y["whisper"][0] for x, y in pairs) / n, 4),
        "english_flips": round(flips / n, 4),
        "seconds": [a["totals"], b["totals"]],
    }


if __name__ == "__main__":
    print(json.dumps(compare(*(json.load(open(p)) for p in sys.argv[1:3])), indent=1))
