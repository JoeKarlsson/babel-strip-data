import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import fold_judges
from fold_judges import correct, fold


def seg(start, label):
    return {"start": start, "end": start + 10, "label": label, "whisper": ["en", 0.5], "qwen": "en"}


class FoldJudgesTest(unittest.TestCase):
    def test_judges_resolve_only_uncertain_windows(self):
        segments = [seg(0, "en"), seg(10, "uncertain"), seg(20, "uncertain"), seg(30, "uncertain"),
                    seg(40, "uncertain"), seg(50, "fr")]
        judged = [{"start": 10, "label": "uncertain", "judged": "other:lakota"},
                  {"start": 20, "label": "uncertain", "judged": "none"},
                  {"start": 30, "label": "uncertain", "judged": "mixed"},
                  {"start": 40, "label": "uncertain", "judged": None},
                  {"start": 50, "label": "fr", "judged": "en"}]  # an --also check never overrides a local label
        self.assertEqual([(s["start"], s["label"]) for s in fold(segments, judged)],
                         [(0, "en"), (10, "other:lakota"), (30, "uncertain"), (40, "uncertain"), (50, "fr")])

    def test_hand_labels_settle_what_the_judges_left_uncertain(self):
        segments = [seg(0, "uncertain"), seg(10, "uncertain"), seg(20, "uncertain"), seg(30, "uncertain")]
        judged = [{"start": 0, "label": "uncertain", "judged": "fr"},
                  {"start": 10, "label": "uncertain", "judged": None}]
        heard = {0: "en", 10: "other", 20: "unsure", 30: "none"}  # the judges' 2-of-3 beats the ear
        self.assertEqual([(s["start"], s["label"]) for s in fold(segments, judged, heard)],
                         [(0, "fr"), (10, "other:by-ear"), (20, "uncertain")])

    def test_a_correction_renames_only_its_language(self):
        segments = [seg(0, "ar"), seg(10, "en"), seg(20, "uncertain")]
        self.assertEqual([s["label"] for s in correct(segments, {"ar": "so"})], ["so", "en", "uncertain"])

    def test_every_correction_on_file_renames_one_non_english_language_to_another(self):
        for renames in fold_judges.language_corrections().values():
            self.assertFalse({"en", "uncertain"} & (set(renames) | set(renames.values())))


if __name__ == "__main__":
    unittest.main()
