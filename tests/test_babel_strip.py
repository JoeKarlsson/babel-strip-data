import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from babel_strip import language_tags, choose_stream, combine, relabel, dialogue_filter, minute_buckets, non_english_summary, speech_windows  # noqa: E402


class PureFunctionsTest(unittest.TestCase):
    def test_windows_split_long_speech_and_drop_blips(self):
        self.assertEqual(speech_windows([(0.0, 0.5), (3.0, 24.5), (30.0, 32.0)]),
                         [(3.0, 13.0), (13.0, 23.0), (23.0, 24.5), (30.0, 32.0)])
        # a leftover under a second joins the window before it
        self.assertEqual(speech_windows([(3.0, 23.5)]), [(3.0, 13.0), (13.0, 23.5)])

    def test_label_needs_both_models_to_agree_confidently(self):
        self.assertEqual(combine(("de", 0.9), " DE\n"), "de")
        self.assertEqual(combine(("es", 0.99), "oc"), "uncertain")
        self.assertEqual(combine(("fr", 0.4), "fr"), "uncertain")
        self.assertEqual(combine(("ar", 0.9), "Arabic"), "uncertain")  # a name instead of a code is not agreement

    def test_minutes_split_a_segment_across_the_boundary(self):
        minutes = minute_buckets([{"start": 50.0, "end": 70.0, "label": "de"}], 120)
        self.assertEqual(minutes, [{"de": 10.0}, {"de": 10.0}])

    def test_non_english_range_and_uncertain_lean(self):
        segs = [{"start": 0, "end": 6, "label": "en", "whisper": ["en", 0.9]},
                {"start": 6, "end": 8, "label": "de", "whisper": ["de", 0.9]},
                {"start": 8, "end": 10, "label": "uncertain", "whisper": ["de", 0.3]}]
        self.assertEqual(non_english_summary(segs), {"low": 0.2, "high": 0.4, "labeled_non_english": 0.25,
                                                     "uncertain_whisper_non_english": 1.0})

    def test_takes_the_center_channel_of_surround_sound_unless_it_is_silent(self):
        # Gravity's .avi (2026-11-27): stereo carried in a 5.1 track, its center silent, so no speech was found
        with tempfile.TemporaryDirectory() as tmp:
            def surround(path, center_volume):
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=440:d=2", "-af",
                                f"pan=5.1|FL=c0|FR=c0|FC={center_volume}*c0|LFE=c0|BL=c0|BR=c0", path], check=True)
                return path
            speech_in_center, stereo_in_5_1 = surround(f"{tmp}/c.wav", 1), surround(f"{tmp}/s.wav", 0)
            self.assertEqual(dialogue_filter(speech_in_center, {"index": 0, "channels": 6}), "pan=mono|c0=FC")
            self.assertEqual(dialogue_filter(stereo_in_5_1, {"index": 0, "channels": 6}), "pan=mono|c0=0.5*c0+0.5*c1")
        self.assertEqual(dialogue_filter("unread.mkv", {"index": 0, "channels": 2}), "pan=mono|c0=0.5*c0+0.5*c1")

    def test_refuses_to_guess_between_audio_tracks(self):
        streams = [{"index": 1, "tags": {"language": "eng"}}, {"index": 2, "tags": {"language": "ger"}}]
        self.assertEqual(choose_stream(streams, "ger")["index"], 2)
        with self.assertRaises(SystemExit):
            choose_stream(streams)

    def test_matches_tmdb_two_letter_codes_to_the_files_three_letter_tags(self):
        # Cries and Whispers, 2026-11-18: Tracks: [(0, 'swe', None), (1, 'eng', None)], TMDB says "sv"
        streams = [{"index": 0, "tags": {"language": "swe"}}, {"index": 1, "tags": {"language": "eng"}}]
        self.assertEqual(choose_stream(streams, "sv")["index"], 0)
        self.assertEqual(choose_stream([{"index": 0, "tags": {"language": "fre"}}, {"index": 1, "tags": {"language": "eng"}}],
                                       "fr")["index"], 0)  # 639-2/B
        self.assertEqual(language_tags("de"), {"de", "deu", "ger"})
        self.assertEqual(language_tags("zh"), {"zh", "zho", "chi"})

    def test_several_tracks_in_the_original_language_take_the_film_not_extras(self):
        # Jaws, 2026-11-18: [(0, 'eng', 'Dolby Atmos 5.1'), (1, 'eng', 'Original Dual Mono (Laserdisc...)')]
        jaws = [{"index": 0, "tags": {"language": "eng", "title": "Dolby Atmos 5.1"}},
                {"index": 1, "tags": {"language": "eng", "title": "Original Dual Mono (Laserdisc...)"}}]
        self.assertEqual(choose_stream(jaws, "en")["index"], 0)
        with_default = [{"index": 0, "tags": {"language": "eng", "title": "Audio Description"}, "disposition": {"default": 1}},
                        {"index": 1, "tags": {"language": "eng", "title": "Stereo"}, "disposition": {"default": 0}},
                        {"index": 2, "tags": {"language": "eng", "title": "5.1"}, "disposition": {"default": 1}},
                        {"index": 3, "tags": {"language": "fre"}}]
        self.assertEqual(choose_stream(with_default, "en")["index"], 2)  # description skipped, then the default

    def test_a_lone_track_in_another_language_is_refused_as_a_likely_dub(self):
        with self.assertRaises(SystemExit):
            choose_stream([{"index": 0, "tags": {"language": "eng"}}], "sv")
        self.assertEqual(choose_stream([{"index": 0, "tags": {"language": "und"}}], "sv")["index"], 0)

    def test_relabel_resolves_disagreements_within_the_films_languages(self):
        seg = lambda start, end, label, top3: {"start": start, "end": end, "label": label, "whisper_top3": top3}
        segments = [seg(0, 12, "it", [["it", 0.9]]),                       # 12 s agreed Italian: a film language
                    seg(12, 15, "pt", [["pt", 0.6], ["it", 0.3]]),         # agreed, but Portuguese is not (3 s)
                    seg(15, 20, "uncertain", [["pt", 0.5], ["it", 0.45]]),  # Qwen said es: Italian is the film's best
                    seg(20, 25, "uncertain", [["ja", 0.6], ["it", 0.2]])]   # too weak among the film's languages
        self.assertEqual(relabel(segments), ["en", "it"])
        self.assertEqual([s["label"] for s in segments], ["it", "uncertain", "it", "uncertain"])
        self.assertEqual(relabel(segments), ["en", "it"])  # running it again changes nothing
        self.assertEqual([s["agreed"] for s in segments], ["it", "pt", "uncertain", "uncertain"])

    def test_ignores_commentary_tracks(self):
        streams = [{"index": 1, "tags": {"language": "eng", "title": ""}},
                   {"index": 2, "tags": {"language": "eng", "title": "Commentary by the director"}}]
        self.assertEqual(choose_stream(streams)["index"], 1)


@unittest.skipUnless(os.environ.get("RUN_SLOW") and (ROOT / "tests/fixtures/multilingual.wav").exists(),
                     "set RUN_SLOW=1 and build the clip with tests/make_fixture.py (macOS)")
class FixtureTest(unittest.TestCase):
    def test_never_mislabels_the_known_clip(self):
        out = subprocess.run([str(ROOT / ".venv/bin/python"), str(ROOT / "scripts/babel_strip.py"),
                              str(ROOT / "tests/fixtures/multilingual.wav")],
                             check=True, capture_output=True, text=True, cwd=ROOT).stdout
        key = json.loads((ROOT / "tests/fixtures/multilingual.json").read_text())
        correct = 0.0
        for seg in json.loads(out)["segments"]:
            truth = [k for k in key if k["start"] - 0.5 <= seg["start"] and seg["end"] <= k["end"] + 0.5]
            self.assertEqual(len(truth), 1, f"window {seg} falls in silence or across two lines")
            self.assertIn(seg["label"], (truth[0]["language"], "uncertain"), f"mislabeled {seg}")
            correct += (seg["end"] - seg["start"]) * (seg["label"] == truth[0]["language"])
        speech = sum(k["end"] - k["start"] for k in key)
        self.assertGreater(correct / speech, 0.75)


if __name__ == "__main__":
    unittest.main()
