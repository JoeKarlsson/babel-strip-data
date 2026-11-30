import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "paper"))
import export_figures  # noqa: E402


class MinuteStripTest(unittest.TestCase):
    def test_minutes_take_the_larger_language_and_split_windows_at_the_boundary(self):
        segments = [
            {"start": 0, "end": 10, "label": "en"},
            {"start": 50, "end": 70, "label": "de"},   # 10 s in minute 0, 10 s in minute 1
            {"start": 125, "end": 135, "label": "uncertain"},  # uncertain alone: no color
            {"start": 190, "end": 191, "label": "fr"},  # under the 2 s floor
        ]
        self.assertEqual(export_figures.minute_strip(segments, 200), "1200")


if __name__ == "__main__":
    unittest.main()
