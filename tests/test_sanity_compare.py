import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from compare_strips import compare  # noqa: E402
from sanity import flags, language_codes  # noqa: E402


def seg(start, label, qwen=None, whisper=None):
    return {"start": start, "label": label, "qwen": qwen or label, "whisper": [whisper or label, 0.9]}


class SanityTest(unittest.TestCase):
    def test_each_flag(self):
        totals = {"en": 600, "fr": 0, "br": 40, "de": 90, "uncertain": 100}
        self.assertEqual(flags(totals, {"en", "fr"}), [
            "listed_not_heard: fr", "unlikely_language: br 40 s", "unlisted_language: de 90 s",
            "uncertain: 12% of speech"])
        self.assertIn("english_only_mismatch: 16% non-English, IMDb lists English only", flags(totals, {"en"}))

    def test_runtime_off_by_more_than_five_percent(self):
        self.assertEqual(flags({"en": 900}, {"en"}, 196 * 60, 147), ["runtime: 196 min measured, IMDb says 147"])
        self.assertEqual(flags({"en": 900}, {"en"}, 141 * 60, 147), [])  # a 4% PAL speed-up is fine

    def test_imdb_names_that_whisper_spells_differently(self):
        self.assertEqual(language_codes("Mandarin, Central Khmer, English, Sioux, Filipino, Pashtu, Serbo-Croatian"),
                         {"zh", "km", "en", "tl", "ps"})

    def test_clean_film_has_no_flags(self):
        self.assertEqual(flags({"en": 900, "de": 50, "uncertain": 20}, {"en", "de"}), [])


class CompareTest(unittest.TestCase):
    def test_flips_count_only_english_against_another_language(self):
        a = {"segments": [seg(1, "en"), seg(2, "fr"), seg(3, "en"), seg(4, "de")], "totals": {}}
        b = {"segments": [seg(1, "en"), seg(2, "en"), seg(3, "uncertain"), seg(4, "it")], "totals": {}}
        result = compare(a, b)
        self.assertEqual(result["same_label"], 0.25)
        self.assertEqual(result["english_flips"], 0.25)  # fr -> en flips; en -> uncertain and de -> it don't
        self.assertEqual(result["windows"], [4, 4, 4])


if __name__ == "__main__":
    unittest.main()
