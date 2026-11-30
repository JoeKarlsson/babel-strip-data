"""Ask three cloud audio models which language each uncertain window is in, to narrow a film's range.

The local pipeline (strip.json) stays the measurement. This is a check layer: windows the local
models left "uncertain" (plus any labels named with --also, e.g. zh in a film where Whisper hears
Vietnamese as Chinese) go to three judges blind, with no film context. A window's "judged" language
is the answer at least two judges give; otherwise it stays unresolved.
Judges run on OpenRouter (zero data retention set on the account), reached through the LiteLLM gateway,
which tracks the spend.

Usage: .venv/bin/python scripts/judge.py films/<imdb> [--also zh]   (writes judged.json)
Gateway: LLM_URL (an OpenAI-compatible chat/completions URL) and LLM_API_KEY in the environment.
"""

import argparse
import base64
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

JUDGES = {"~google/gemini-pro-latest": 8, "thinkingmachines/inkling": 4, "meta/muse-spark-open": 1}  # model -> parallel requests
# Exit code when the judges' OpenRouter key is out of credit (HTTP 402, or 403 at the key's limit). No judged.json is written, so the
# worker keeps the film queued and judges it again once credit returns (12 films were saved with every
# window "error:402" when the key hit its monthly cap, 2026-11-23).
OUT_OF_CREDIT_EXIT = 3
out_of_credit = threading.Event()
PROMPT = ('Which language is spoken in this audio clip? Reply with JSON only: {"language": "<ISO 639-1 code, or '
          '\'other:<name>\' if it has none, \'mixed\' if two languages, \'none\' if no speech>", "confidence": <0-1>}')


def majority(answers):
    """Two of three judges agreeing, ignoring errors; else None."""
    votes = Counter(a for a in answers if a and not a.startswith("error"))
    language, count = votes.most_common(1)[0] if votes else (None, 0)
    return language if count >= 2 else None


def clip_wav(film, seg):
    with tempfile.TemporaryDirectory() as tmp:  # a file, not a pipe: piped WAV has no data length, which some judges reject
        wav = Path(tmp) / "clip.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(seg["start"]), "-to", str(seg["end"]), "-i",
                        film / "dialogue.opus", "-ac", "1", "-ar", "16000", wav], check=True)
        return wav.read_bytes()


def ask(model, wav):
    if out_of_credit.is_set():  # one 402 is enough: don't spend the rest of the film's calls on more
        return "error:402", 0
    body = {"model": model, "temperature": 0, "messages": [{"role": "user", "content": [
        {"type": "text", "text": PROMPT},
        {"type": "input_audio", "input_audio": {"data": base64.b64encode(wav).decode(), "format": "wav"}}]}]}
    request = urllib.request.Request(os.environ["LLM_URL"], json.dumps(body).encode(),
                                     {"Authorization": f"Bearer {os.environ['LLM_API_KEY']}",
                                      "Content-Type": "application/json"})
    # Retry what is usually transient: rate limits (429), server errors (5xx), timeouts, dropped connections
    # and unreadable replies (empty content, broken JSON). Through 2026-11-24 these were never retried:
    # 425 failed calls across 177 films, 80% of them from muse-spark-open.
    for wait in (30, 90, None):
        try:
            with urllib.request.urlopen(request, timeout=180) as reply:
                cost = float(reply.headers.get("x-litellm-response-cost") or 0)
                response = json.load(reply)
            text = response["choices"][0]["message"]["content"]
            answer = json.loads(text[text.find("{"):text.rfind("}") + 1])["language"]
            return str(answer).lower(), cost
        except urllib.error.HTTPError as error:
            # a full key: 402 through 2026-11-23, then 403 "Key limit exceeded" (Sinners lost every window, 2026-11-29)
            if error.code == 402 or (error.code == 403 and b"limit exceeded" in error.read().lower()):
                out_of_credit.set()
            if (error.code != 429 and error.code < 500) or wait is None:
                return f"error:{error.code}", 0
            failure = f"error:{error.code}"
        except Exception as error:
            if wait is None:
                return f"error:{type(error).__name__}", 0
            failure = f"error:{type(error).__name__}"
        if out_of_credit.is_set():
            return failure, 0
        time.sleep(wait)


def retry_errors(film):
    """Re-ask only the failed or unasked calls in windows left without a verdict, keeping every other answer."""
    path = film / "judged.json"
    judged = json.loads(path.read_text())
    redo = [(w, m) for w in judged["windows"] if w["judged"] is None
            for m, a in w["judges"].items() if a is None or a.startswith("error")]
    clips = {w["start"]: clip_wav(film, w) for w, _ in redo}
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda job: ask(job[1], clips[job[0]["start"]])[0], redo))
    if out_of_credit.is_set():
        print(f"{film.name}: judges are out of credit (HTTP 402); nothing written", file=sys.stderr)
        sys.exit(OUT_OF_CREDIT_EXIT)
    for (window, model), answer in zip(redo, answers):
        window["judges"][model] = answer
    for window, _ in redo:
        window["judged"] = majority(window["judges"].values())
    path.write_text(json.dumps(judged, indent=1))
    resolved = sum(w["judged"] is not None for w in {id(w): w for w, _ in redo}.values())
    print(f"{film.name}: {len(redo)} calls re-asked in {len(clips)} windows, {resolved} windows now resolved")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("film", type=Path)
    parser.add_argument("--also", nargs="*", default=[], help="labels to check besides uncertain")
    parser.add_argument("--retry-errors", action="store_true",
                        help="re-ask only failed calls in unresolved windows of an existing judged.json")
    args = parser.parse_args()
    if args.retry_errors:
        return retry_errors(args.film)
    segments = json.loads((args.film / "strip.json").read_text())["segments"]
    windows = [s for s in segments if s["label"] in ("uncertain", *args.also)]
    clips = [clip_wav(args.film, s) for s in windows]
    def ask_all(model, wavs):
        with ThreadPoolExecutor(JUDGES[model]) as pool:
            return list(pool.map(lambda wav: ask(model, wav), wavs))
    # The tie-breaker (muse-spark-open, about 70% of the cost) is asked only where the first two don't
    # agree: two matching answers are already the majority, so the verdicts are the same as asking all three.
    *first, tie_breaker = JUDGES
    with ThreadPoolExecutor(len(first)) as pool:
        results = dict(zip(first, pool.map(lambda m: ask_all(m, clips), first)))
    open_windows = [i for i in range(len(clips)) if majority([results[m][i][0] for m in first]) is None]
    results[tie_breaker] = [(None, 0)] * len(clips)
    for i, result in zip(open_windows, ask_all(tie_breaker, [clips[i] for i in open_windows])):
        results[tie_breaker][i] = result
    if out_of_credit.is_set():
        print(f"{args.film.name}: judges are out of credit (HTTP 402); nothing written", file=sys.stderr)
        sys.exit(OUT_OF_CREDIT_EXIT)
    answers = {model: [a for a, _ in r] for model, r in results.items()}
    cost = sum(c for r in results.values() for _, c in r)
    judged = [{"start": s["start"], "end": s["end"], "label": s["label"],
               "judges": {m: answers[m][i] for m in JUDGES},
               "judged": majority([answers[m][i] for m in JUDGES])} for i, s in enumerate(windows)]
    (args.film / "judged.json").write_text(json.dumps({"judges": list(JUDGES), "windows": judged}, indent=1))
    seconds = Counter()
    for w in judged:
        seconds[w["judged"] or "unresolved"] += w["end"] - w["start"]
    errors = sum(bool(a and a.startswith("error")) for m in JUDGES for a in answers[m])
    print(f"{args.film.name}: {len(windows)} windows, ${cost:.3f}, {errors} judge errors; "
          + ", ".join(f"{k} {v:.0f}s" for k, v in seconds.most_common()))


if __name__ == "__main__":
    main()
