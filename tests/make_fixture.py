"""Build tests/fixtures/multilingual.wav: a short "film" of macOS voices in known
languages with silence between them, plus its answer key. macOS only (uses `say`).

Usage: python3 tests/make_fixture.py
"""

import json
import subprocess
import tempfile
from pathlib import Path

# (ISO 639-1, voice, line). Each line is long enough for 8-15 s of speech.
SCRIPT = [
    ("en", "Samantha (English (US))", "We waited at the station for almost an hour, and nobody told us the train had been cancelled. "
     "By the time the last bus came, the whole platform was empty and the café had closed."),
    ("de", "Anna", "Wir haben fast eine Stunde am Bahnhof gewartet, und niemand hat uns gesagt, dass der Zug ausfällt. "
     "Als der letzte Bus kam, war der ganze Bahnsteig leer."),
    ("fr", "Thomas", "Nous avons attendu à la gare pendant presque une heure, et personne ne nous a dit que le train était annulé. "
     "Quand le dernier bus est arrivé, le quai était vide."),
    ("ko", "Yuna", "우리는 역에서 거의 한 시간 동안 기다렸지만 아무도 기차가 취소되었다고 말해 주지 않았어요. "
     "마지막 버스가 왔을 때 승강장은 텅 비어 있었어요."),
    ("es", "Eddy (Spanish (Spain))", "Esperamos en la estación casi una hora y nadie nos dijo que el tren estaba cancelado. "
     "Cuando llegó el último autobús, el andén estaba vacío."),
    ("en", "Daniel (English (UK))", "In the end we walked home along the river, which took longer than the train ever would have, "
     "but it was the best part of the whole trip."),
]
SILENCE_SECONDS = 3.0
RATE = 16000


def main():
    out_dir = Path(__file__).resolve().parent / "fixtures"
    out_dir.mkdir(exist_ok=True)
    key, parts, cursor = [], [], SILENCE_SECONDS
    with tempfile.TemporaryDirectory() as tmp:
        silence = Path(tmp) / "silence.wav"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", f"anullsrc=r={RATE}:cl=mono",
                        "-t", str(SILENCE_SECONDS), silence], check=True)
        parts.append(silence)
        for i, (language, voice, line) in enumerate(SCRIPT):
            aiff, wav = Path(tmp) / f"{i}.aiff", Path(tmp) / f"{i}.wav"
            subprocess.run(["say", "-v", voice, "-o", aiff, line], check=True)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-i", aiff, "-ar", str(RATE), "-ac", "1", wav], check=True)
            length = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                           "-of", "csv=p=0", wav], check=True, capture_output=True, text=True).stdout)
            key.append({"language": language, "start": round(cursor, 2), "end": round(cursor + length, 2)})
            cursor += length + SILENCE_SECONDS
            parts += [wav, silence]
        listing = Path(tmp) / "parts.txt"
        listing.write_text("".join(f"file '{p}'\n" for p in parts))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", listing,
                        "-c", "copy", out_dir / "multilingual.wav"], check=True)
    (out_dir / "multilingual.json").write_text(json.dumps(key, indent=1) + "\n")
    print(f"{len(key)} segments, {cursor:.1f} s")


if __name__ == "__main__":
    main()
