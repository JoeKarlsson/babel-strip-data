import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from make_labeling import suspects  # noqa: E402


def seg(start, label, whisper=0.9):
    return {"start": start, "end": start + 5, "label": label, "whisper": ["en", whisper]}


class SuspectsTest(unittest.TestCase):
    def test_takes_windows_the_judges_left_open_and_the_least_sure_english(self):
        segments = [seg(0, "uncertain"), seg(10, "uncertain"), seg(20, "uncertain"), seg(30, "ko"),
                    seg(40, "en", 0.99), seg(50, "en", 0.41), seg(60, "en", 0.55)]
        judged = [{"start": 0, "judged": "xh"}, {"start": 10, "judged": None}, {"start": 20, "judged": "mixed"}]
        chosen = suspects(segments, judged, random.Random(1), unresolved=5, least_sure=2)
        self.assertEqual(sorted(s["start"] for s in chosen), [10, 20, 50, 60])


if __name__ == "__main__":
    unittest.main()
