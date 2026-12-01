"""Layer 3: what's said, by whom, how fast and how loud, for each window in strip.json.

Per window (same windows as strip.json):
- transcript: Whisper large-v3 in the window's language (its label, or Whisper's top guess
  when the label is "uncertain"). Machine output on short clips: good for counting words
  and spotting token phrases ("gracias"), not for quoting.
- translation: Whisper's English translation, only for windows labeled non-English.
- words, chars: for speech rate (chars for languages written without spaces: ja, zh).
- dialogue_db: RMS level of the dialogue (center channel), dBFS.
- speaker: a cluster of similar voices (ECAPA speaker embeddings, average-linkage
  clustering). Approximate: one window can hold two voices. The embeddings are saved
  to speakers.npy so clustering can be redone without rerunning the model.
Per film: mix_db_per_minute, the full soundtrack's RMS level each minute, from surround.opus.

Usage: .venv/bin/python scripts/enrich.py films/<imdb>   (writes enrich.json and speakers.npy)
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from babel_strip import RATE

SPEAKER_MODEL = "speechbrain/spkrec-ecapa-voxceleb"
SPEAKER_DISTANCE = 0.6  # cosine distance under which two voices join one cluster; TODO(#1): untuned, recluster from speakers.npy


def decode(path, channels=1):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", str(channels), "-ar", str(RATE), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def db(samples):
    rms = float(np.sqrt(np.mean(np.square(samples, dtype=np.float64)))) if len(samples) else 0.0
    return round(20 * np.log10(rms), 1) if rms > 0 else None


def db_per_minute(audio):
    return [db(audio[i:i + 60 * RATE]) for i in range(0, len(audio), 60 * RATE)]


def cluster_speakers(embeddings, max_distance=SPEAKER_DISTANCE):
    """Embeddings (n x d) -> a speaker number per row, numbered by first appearance."""
    from scipy.cluster.hierarchy import fcluster, linkage
    if len(embeddings) < 2:
        return [0] * len(embeddings)
    raw = fcluster(linkage(embeddings, method="average", metric="cosine"), max_distance, criterion="distance")
    order = {}
    return [order.setdefault(c, len(order)) for c in raw]


def main():
    film = Path(sys.argv[1])
    strip = json.loads((film / "strip.json").read_text())
    audio = decode(film / "dialogue.opus")

    from faster_whisper import WhisperModel
    from speechbrain.inference.speaker import EncoderClassifier
    import torch
    from gpu_yield import BATCH, WHISPER_MIB, wait_for_memory, yield_gpu
    loaded = {}

    def load_whisper():
        loaded["whisper"] = WhisperModel("large-v3", device="mps" if sys.platform == "darwin" else "auto",
                                         compute_type="float16" if sys.platform == "darwin" else "default")

    def free_models():
        loaded.clear()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    speaker_model = EncoderClassifier.from_hparams(source=SPEAKER_MODEL, savedir=str(Path(__file__).parent.parent / "models/spkrec"))

    def text(clip, lang, task="transcribe"):
        segments, _ = loaded["whisper"].transcribe(clip, language=lang, task=task, beam_size=1, temperature=0,
                                         condition_on_previous_text=False, without_timestamps=True)
        return " ".join(s.text.strip() for s in segments).strip()

    windows, embeddings = [], []
    for i, seg in enumerate(strip["segments"]):
        if i % BATCH == 0 and (yield_gpu(free_models) or not loaded):  # step aside for video work on a shared GPU
            wait_for_memory(WHISPER_MIB)
            load_whisper()
        clip = audio[int(seg["start"] * RATE):int(seg["end"] * RATE)]
        lang = seg["whisper"][0] if seg["label"] == "uncertain" else seg["label"]
        transcript = text(clip, lang)
        window = {"start": seg["start"], "end": seg["end"], "label": seg["label"], "transcript_language": lang,
                  "transcript": transcript, "words": len(transcript.split()), "chars": len(transcript.replace(" ", "")),
                  "dialogue_db": db(clip)}
        if seg["label"] not in ("en", "uncertain"):
            window["translation"] = text(clip, lang, "translate")
        with torch.no_grad():
            embeddings.append(speaker_model.encode_batch(torch.from_numpy(clip.copy()).unsqueeze(0)).squeeze().cpu().numpy())
        windows.append(window)
        print(f"\r{i + 1}/{len(strip['segments'])} windows", end="", file=sys.stderr)
    print(file=sys.stderr)

    embeddings = np.array(embeddings)
    np.save(film / "speakers.npy", embeddings)
    for window, speaker in zip(windows, cluster_speakers(embeddings)):
        window["speaker"] = speaker
    mix = film / "surround.opus"
    (film / "enrich.json").write_text(json.dumps({
        "pipeline": {"strip_commit": strip.get("pipeline", {}).get("commit"), "whisper": "large-v3",
                     "speaker_model": SPEAKER_MODEL, "speaker_distance": SPEAKER_DISTANCE},
        "speakers": len({w["speaker"] for w in windows}),
        "mix_db_per_minute": db_per_minute(decode(mix)) if mix.exists() else None,
        "windows": windows}, ensure_ascii=False, indent=1))
    print(f"{film.name}: {len(windows)} windows, {len({w['speaker'] for w in windows})} speaker clusters")


if __name__ == "__main__":
    main()
