import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "analysis/confirm")]
import confirm  # noqa: E402

SRT = """1
00:00:01,000 --> 00:00:03,000
[speaking German]

2
00:00:05,000 --> 00:00:07,500
<i>Where is the train?</i>

3
00:01:00,000 --> 00:01:02,000
(IN FRENCH) Yes, of course.
"""


class SubtitleCuesTest(unittest.TestCase):
    def test_a_cue_that_only_names_the_language_does_not_count_as_a_translation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "2-eng.srt"
            path.write_text(SRT)
            self.assertEqual(confirm.cues(path), [(1.0, 3.0, False), (5.0, 7.5, True), (60.0, 62.0, True)])


class FirstFifthTest(unittest.TestCase):
    def test_only_non_english_speech_starting_in_the_first_fifth_counts(self):
        film = {"duration": 100.0, "non_en": 10.0, "segments": [
            {"start": 5, "end": 8, "label": "de"}, {"start": 10, "end": 15, "label": "en"},
            {"start": 19, "end": 21, "label": "uncertain"}, {"start": 50, "end": 57, "label": "de"}]}
        self.assertAlmostEqual(confirm.first_fifth(film), 0.3)

    def test_counting_uncertain_windows_as_non_english_moves_them_into_the_share(self):
        film = {"imdb": "tt1", "duration": 1000.0, "non_en": 70.0, "segments": [
            {"start": 10, "end": 60, "label": "uncertain"}, {"start": 500, "end": 570, "label": "de"}]}
        result = confirm.h5_sensitivity([film], lambda imdb: film["segments"])
        self.assertEqual(result["high"], {"n": 1, "median_first_fifth": 0.417, "over_half": 0.0})
        self.assertEqual(result["local only"]["median_first_fifth"], 0.0)


class HandLabelAgreementTest(unittest.TestCase):
    def test_only_clearly_heard_windows_the_pipeline_labeled_count_toward_agreement(self):
        heard = {"tt1": {1.0: "en", 2.0: "other", 3.0: "other", 4.0: "unsure", 5.0: "en", 6.0: "other"},
                 "redux-tt1": {1.0: "en"}}
        pipeline = {1.0: ("en", "en"), 2.0: ("uncertain", "en"), 3.0: ("uncertain", "uncertain"), 4.0: ("de", "de"),
                    5.0: ("mixed", "mixed"), 6.0: ("fr", "fr")}
        result = confirm.hand_label_agreement(heard, {"tt1": 1985}, lambda film: pipeline)
        self.assertEqual(result["1980-1989"], {"films": 1, "clear": 3, "agree": 2, "heard_not_english": 2, "caught_not_english": 1, "missed_via_judges": 1,
                                                       "uncertain_heard": 1, "uncertain_not_english": 1})
        self.assertEqual(result["1970-1979"]["clear"], 0)


if __name__ == "__main__":
    unittest.main()
