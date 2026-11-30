import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "paper"))
import headline  # noqa: E402


class LanguageMinutesTest(unittest.TestCase):
    def test_codes_with_a_colon_keep_their_full_name(self):
        self.assertEqual(headline.language_minutes("other:by-ear 6.2; other:lakota 1.2; de 0.1"),
                         {"other:by-ear": 6.2, "other:lakota": 1.2, "de": 0.1})


class ForcedSubtitlesTest(unittest.TestCase):
    def test_a_track_counts_if_flagged_or_only_named_forced(self):
        flagged = {"streams": [{"codec_type": "subtitle", "disposition": {"forced": 1}}]}
        named = {"streams": [{"codec_type": "subtitle", "disposition": {"forced": 0}, "tags": {"title": "English (Forced)"}}]}
        audio = {"streams": [{"codec_type": "audio", "disposition": {"forced": 1}}]}
        self.assertEqual([headline.has_forced_subtitles(p) for p in (flagged, named, audio)], [True, True, False])


class Rq6SelectionTest(unittest.TestCase):
    def test_unaligned_films_compare_by_line_count_and_the_floor_is_one_minute(self):
        films = [
            {"status": "aligned", "marked_lines": 2, "planned_share": 0.02, "planned_share_lines": 0.0,
             "measured_share": 0.01, "measured_non_english_minutes": 0.5},
            {"status": "line count: no subtitles downloaded", "marked_lines": 1, "planned_share": 0.0,
             "planned_share_lines": 0.01, "measured_share": 0.05, "measured_non_english_minutes": 3.0},
        ]
        result = headline.rq6_selection(films)
        self.assertEqual(result["aligned_any_non_english"], {"films": 1, "measured_exceeds_planned": 0})
        self.assertEqual(result["script_marks_any_line"], {"films": 2, "measured_exceeds_planned": 1})
        self.assertEqual(result["script_marks_any_line_under_1_min"], {"films": 1, "measured_exceeds_planned": 0})


class MostlyNonEnglishTest(unittest.TestCase):
    def test_films_split_by_release_year_at_2016(self):
        films = [{"year": "2015", "share": 0.9}, {"year": "2016", "share": 0.4}, {"year": "2019", "share": 0.99}]
        result = headline.mostly_non_english(films)
        self.assertEqual(result["before_2016"], {"nominees": 1, "mostly_non_english": 1})
        self.assertEqual(result["from_2016"], {"nominees": 2, "mostly_non_english": 1})
        self.assertEqual(result["per_year"], {2015: 1, 2016: 0, 2019: 1})


class ForcedSubtitleReleasesTest(unittest.TestCase):
    def test_a_missing_probe_gives_none_not_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "tt1").mkdir()
            (root / "tt1" / "probe.json").write_text(json.dumps(
                {"streams": [{"codec_type": "subtitle", "disposition": {"forced": 1}}]}))
            self.assertEqual(headline.forced_subtitle_releases(["tt1"], root), 1)
            self.assertIsNone(headline.forced_subtitle_releases(["tt1", "tt2"], root))


if __name__ == "__main__":
    unittest.main()
