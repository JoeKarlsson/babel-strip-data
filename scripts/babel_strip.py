"""Layer 2: which language is spoken, minute by minute, measured from a film's audio.

1. Pick the original-language audio track (fails if that's ambiguous: a dub would
   quietly ruin the result) and take the center channel of 5.1, where dialogue sits.
2. Find speech with Silero VAD and cut it into windows of at most 10 seconds.
3. Label each window with two models: Whisper large-v3's language ID and Qwen2.5-Omni-7B,
   an audio LLM asked which language it hears. They must agree, and Whisper's probability
   must be >= 0.5, or the window is "uncertain". Nothing is guessed. (Qwen replaced
   VoxLingua107 ECAPA, which misread film dialogue: on Babel it confirmed Whisper's English
   only 44% of the time.)
4. Sum the seconds of each label per minute.

Usage: .venv/bin/python scripts/babel_strip.py FILM [--original-language ger] [--track N] > film.json
"""

import argparse
import re
import json
import subprocess
import sys

import numpy as np

RATE = 16000
MAX_WINDOW, MIN_WINDOW = 10.0, 1.0
MIN_PROBABILITY = 0.5
MIN_PAUSE_MS = 1000
# Second pass: a window the two models don't agree on takes Whisper's best guess among the film's own
# languages (any language both models agreed on for MIN_AGREED_SECONDS, plus English) when that guess has
# at least RESTRICTED_MIN_PROBABILITY. Qwen misreads Italian as Portuguese or Spanish; this recovers it.
MIN_AGREED_SECONDS = 10
RESTRICTED_MIN_PROBABILITY = 0.4
QWEN = "Qwen/Qwen2.5-Omni-7B"
# No "none" option: VAD already found speech here, and offering one made Qwen skip 12 of Babel's 25 minutes.
QWEN_PROMPT = "Which language is spoken in this audio clip? Answer with only its two-letter ISO 639-1 code."


def audio_streams(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                          "stream=index,channels:stream_tags=language,title:stream_disposition=default", "-of", "json", path],
                         check=True, capture_output=True, text=True).stdout
    return json.loads(out)["streams"]


UNTAGGED = {None, "und", "unk", ""}


class NoOriginalTrack(SystemExit):
    """No audio track can be taken as the original language: the worker tries another release."""
NOT_THE_FILM = re.compile(r"commentary|description|descriptive|\bAD\b|narrat", re.I)  # commentary, audio description


def language_tags(code):
    """Every tag a file may use for a language: 'sv' -> {'sv', 'swe'}; 'de' -> {'de', 'deu', 'ger'}.
    Takes ISO 639-1 (TMDB) or 639-2 (ffprobe) codes."""
    import pycountry
    lang = pycountry.languages.get(alpha_2=code) or pycountry.languages.get(alpha_3=code) \
        or pycountry.languages.get(bibliographic=code)
    if lang is None:
        return {code}
    return {code} | {getattr(lang, a) for a in ("alpha_2", "alpha_3", "bibliographic") if hasattr(lang, a)}


def choose_stream(streams, original_language=None, track=None):
    """Return the audio stream to measure, or raise if the choice isn't clear (or looks like a dub)."""
    if track is not None:
        return streams[track]
    streams = [s for s in streams if "commentary" not in (s.get("tags", {}).get("title") or "").lower()] or streams
    tag = lambda s: (s.get("tags", {}).get("language") or "").lower() or None
    wanted = language_tags(original_language) if original_language else set()
    if len(streams) == 1:
        if wanted and tag(streams[0]) not in UNTAGGED and tag(streams[0]) not in wanted:
            raise NoOriginalTrack(f"The only audio track is tagged {tag(streams[0])!r}, not the original language "
                             f"{original_language!r}: probably a dub; pass --track to use it anyway.")
        return streams[0]
    if wanted:
        matches = [s for s in streams if tag(s) in wanted]
        if len(matches) > 1:  # e.g. a remix and the original mono: skip commentary and audio description,
            title = lambda s: s.get("tags", {}).get("title") or ""  # then the default track, else the first
            matches = [s for s in matches if not NOT_THE_FILM.search(title(s))] or matches
            matches = [s for s in matches if (s.get("disposition") or {}).get("default")] or matches
        if matches:
            return matches[0]
    tracks = [(i, s.get("tags", {}).get("language"), s.get("tags", {}).get("title")) for i, s in enumerate(streams)]
    raise NoOriginalTrack(f"Can't tell which audio track is the original language; pass --track. Tracks: {tracks}")


SILENT_CENTER_DB = -60.0  # Gravity's .avi (2026-11-27): stereo in a 5.1 track, its center peaking at -91 dB
CENTER_CHECK_SECONDS = 1800  # a real 5.1 mix has dialogue in its center within the first half hour


def dialogue_filter(path, stream):
    """The center channel of 5.1/7.1 (where film dialogue sits), else a plain downmix. A silent center
    falls back to the first two channels, which are front left and right in 5.1/7.1 too."""
    channels = stream.get("channels", 1)
    stereo = "pan=mono|c0=0.5*c0+0.5*c1"
    if channels < 6:
        return stereo if channels == 2 else "anull"
    err = subprocess.run(["ffmpeg", "-nostats", "-i", path, "-map", f"0:{stream['index']}", "-t", str(CENTER_CHECK_SECONDS),
                          "-af", "pan=mono|c0=FC,volumedetect", "-f", "null", "-"], check=True, capture_output=True, text=True).stderr
    peak = float(re.search(r"max_volume: (\S+) dB", err).group(1))
    if peak >= SILENT_CENTER_DB:
        return "pan=mono|c0=FC"
    print(f"center channel silent (peak {peak} dB): using front left and right", file=sys.stderr)
    return stereo


def load_dialogue(path, stream):
    """16 kHz mono float32 of the stream's dialogue."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", f"0:{stream['index']}", "-af", dialogue_filter(path, stream),
                          "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def speech_windows(spans, max_len=MAX_WINDOW, min_len=MIN_WINDOW):
    """Cut speech spans [(start, end)] in seconds into windows of at most max_len.
    Leftovers shorter than min_len join the previous window of the same span; whole
    spans shorter than min_len are dropped (too short to identify)."""
    windows = []
    for start, end in spans:
        if end - start < min_len:
            continue
        cuts = list(np.arange(start, end, max_len)) + [end]
        pieces = list(zip(cuts, cuts[1:]))
        if len(pieces) > 1 and pieces[-1][1] - pieces[-1][0] < min_len:
            pieces[-2:] = [(pieces[-2][0], pieces[-1][1])]
        windows += [(round(a, 2), round(b, 2)) for a, b in pieces]
    return windows


def combine(whisper, qwen, min_probability=MIN_PROBABILITY):
    """Whisper's (language, probability) and Qwen's answer -> the window's label.
    Qwen gives no calibrated probability, so only Whisper's is thresholded."""
    agree = whisper[0] == qwen.strip().lower()
    return whisper[0] if agree and whisper[1] >= min_probability else "uncertain"


def film_languages(segments):
    seconds = {}
    for seg in segments:
        agreed = seg.get("agreed", seg["label"])
        seconds[agreed] = seconds.get(agreed, 0) + seg["end"] - seg["start"]
    return sorted({lang for lang, sec in seconds.items() if sec >= MIN_AGREED_SECONDS and lang != "uncertain"} | {"en"})


def relabel(segments):
    """Set each window's final label from the film's languages; keep the two-model label as "agreed".
    Safe to run again: it always starts from "agreed"."""
    languages = film_languages(segments)
    for seg in segments:
        seg.setdefault("agreed", seg["label"])
        guesses = [(lang, p) for lang, p in seg["whisper_top3"] if lang in languages]
        best = max(guesses, key=lambda g: g[1], default=(None, 0))
        seg["label"] = best[0] if best[1] >= RESTRICTED_MIN_PROBABILITY else "uncertain"
    return languages


def summarize(segments, duration):
    totals = {}
    for seg in segments:
        totals[seg["label"]] = round(totals.get(seg["label"], 0) + seg["end"] - seg["start"], 2)
    return {"totals": totals, "non_english": non_english_summary(segments), "minutes": minute_buckets(segments, duration)}


def relabel_file(path):
    strip = json.loads(open(path).read())
    strip["film_languages"] = relabel(strip["segments"])
    strip.update(summarize(strip["segments"], strip["duration"]))
    strip["pipeline"].update({"min_agreed_seconds": MIN_AGREED_SECONDS, "restricted_min_probability": RESTRICTED_MIN_PROBABILITY})
    open(path, "w").write(json.dumps(strip, indent=1))


def ask_qwen(model, processor, clip, device, prompt=QWEN_PROMPT):
    """Qwen2.5-Omni's answer to QWEN_PROMPT for one clip: its first word (it runs on into an invented next turn)."""
    conv = [{"role": "user", "content": [{"type": "audio", "audio": "clip"}, {"type": "text", "text": prompt}]}]
    text = processor.apply_chat_template(conv, add_generation_prompt=True, tokenize=False)
    inputs = processor(text=text, audio=[clip], sampling_rate=RATE, return_tensors="pt", padding=True).to(device)
    ids = model.generate(**inputs, max_new_tokens=8, do_sample=False)
    reply = processor.batch_decode(ids[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0].split()
    return reply[0].strip(".,'\"") if reply else ""


def minute_buckets(segments, duration):
    """Seconds of each label in every minute of the film."""
    minutes = [{} for _ in range(int(np.ceil(duration / 60)))]
    for seg in segments:
        t = seg["start"]
        while t < seg["end"]:
            minute = int(t // 60)
            step = min(seg["end"], (minute + 1) * 60) - t
            minutes[minute][seg["label"]] = round(minutes[minute].get(seg["label"], 0) + step, 2)
            t += step
    return minutes


def non_english_summary(segments):
    """How much of the speech is non-English, as a range, and whether the uncertain
    windows lean non-English (if they do, the low end of the range understates it).
    - low: labeled non-English speech / all speech (every uncertain window counted as English)
    - high: (labeled non-English + all uncertain) / all speech
    - uncertain_whisper_non_english: share of uncertain time Whisper alone calls non-English,
      to compare with labeled_non_english, the non-English share of the labeled speech."""
    seconds = lambda segs: sum(s["end"] - s["start"] for s in segs)
    labeled = [s for s in segments if s["label"] != "uncertain"]
    uncertain = [s for s in segments if s["label"] == "uncertain"]
    total, non_english = seconds(segments), seconds([s for s in labeled if s["label"] != "en"])
    share = lambda part, whole: round(part / whole, 3) if whole else None
    return {"low": share(non_english, total), "high": share(non_english + seconds(uncertain), total),
            "labeled_non_english": share(non_english, seconds(labeled)),
            "uncertain_whisper_non_english": share(seconds([s for s in uncertain if s["whisper"][0] != "en"]),
                                                   seconds(uncertain))}


def pipeline_version(args):
    """What produced these numbers, so every figure in the paper traces to a commit and settings."""
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, cwd=sys.path[0]).stdout.strip()
    return {"commit": git("rev-parse", "--short", "HEAD") + ("-dirty" if git("status", "--porcelain", ".") else ""),
            "whisper": args.whisper_model, "qwen": QWEN, "min_probability": MIN_PROBABILITY,
            "min_pause_ms": MIN_PAUSE_MS, "max_window": MAX_WINDOW, "min_window": MIN_WINDOW,
            "min_agreed_seconds": MIN_AGREED_SECONDS, "restricted_min_probability": RESTRICTED_MIN_PROBABILITY}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("film")
    parser.add_argument("--original-language", help="the film's original language, ISO 639-1 or 639-2 (sv, swe, de, ger)")
    parser.add_argument("--track", type=int, help="audio track number (0 = first audio track)")
    parser.add_argument("--whisper-model", default="large-v3")
    parser.add_argument("--relabel", action="store_true", help="FILM is a strip.json: redo its final labels in place")
    args = parser.parse_args()
    if args.relabel:
        return relabel_file(args.film)

    import gc
    from faster_whisper import WhisperModel
    from gpu_yield import BATCH, QWEN_INT8_MIB, WHISPER_MIB, wait_for_memory, yield_gpu
    from silero_vad import get_speech_timestamps, load_silero_vad
    from transformers import Qwen2_5OmniProcessor, Qwen2_5OmniThinkerForConditionalGeneration
    import torch

    stream = choose_stream(audio_streams(args.film), args.original_language, args.track)
    audio = load_dialogue(args.film, stream)
    # Silero's default splits at 100 ms pauses, leaving film dialogue in ~1.6 s clips too short to identify.
    spans = get_speech_timestamps(torch.from_numpy(audio.copy()), load_silero_vad(), sampling_rate=RATE,
                                  min_silence_duration_ms=MIN_PAUSE_MS, return_seconds=True)
    windows = speech_windows([(s["start"], s["end"]) for s in spans])

    # Apple's GPU (MPS) is about 14x faster than its CPU here (0.33 s vs 4.6 s a window); "auto" never picks it.
    device = "mps" if sys.platform == "darwin" else "auto"
    clips = [audio[int(start * RATE):int(end * RATE)] for start, end in windows]
    qwen_device = device if device == "mps" else "cuda" if torch.cuda.is_available() else "cpu"
    loaded = {}

    def load_whisper():
        loaded["whisper"] = WhisperModel(args.whisper_model, device=device,
                                         compute_type="float16" if device == "mps" else "default")

    def load_qwen():
        qwen = Qwen2_5OmniThinkerForConditionalGeneration.from_pretrained(QWEN, dtype=torch.bfloat16).eval()
        if qwen_device == "cuda":
            # 8-bit weights (9.5 GB instead of 16): same answer as bf16 on 195 of Joe's 197 hand-labeled windows.
            from torchao.quantization import Int8WeightOnlyConfig, quantize_
            quantize_(qwen, Int8WeightOnlyConfig())
        loaded["qwen"] = qwen.to(qwen_device)

    def free_models():
        loaded.clear()
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def batches(load, model_mib):
        """Window index batches; before each, step aside for video work on a shared GPU."""
        for first in range(0, len(clips), BATCH):
            if yield_gpu(free_models) or not loaded:
                wait_for_memory(model_mib)
                load()
            yield range(first, min(first + BATCH, len(clips)))

    # One model at a time: Whisper and Qwen together don't fit on a 16 GB card shared with other work.
    detected = []
    for batch in batches(load_whisper, WHISPER_MIB):
        detected += [loaded["whisper"].detect_language(audio=clips[i]) for i in batch]
    free_models()
    processor = Qwen2_5OmniProcessor.from_pretrained(QWEN)
    qwen_weights = "int8" if qwen_device == "cuda" else "bf16"
    segments = []
    for batch in batches(load_qwen, QWEN_INT8_MIB):
        for i in batch:
            (start, end), (w_lang, w_prob, w_all) = windows[i], detected[i]
            with torch.no_grad():
                q_lang = ask_qwen(loaded["qwen"], processor, clips[i], qwen_device)
            segments.append({"start": start, "end": end, "label": combine((w_lang, w_prob), q_lang),
                             "whisper": [w_lang, round(w_prob, 3)],
                             "whisper_top3": [[l, round(p, 3)] for l, p in w_all[:3]], "qwen": q_lang})
            print(f"\r{i + 1}/{len(windows)} windows", end="", file=sys.stderr)
    print(file=sys.stderr)

    duration = len(audio) / RATE
    languages = relabel(segments)
    json.dump({"film": args.film.rsplit("/", 1)[-1], "duration": round(duration, 2), "pipeline": {**pipeline_version(args), "qwen_weights": qwen_weights},
               "audio_track": stream, "film_languages": languages, **summarize(segments, duration),
               "segments": segments}, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
