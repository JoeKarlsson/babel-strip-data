import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis/rq6"))
from rq6 import action_marker, annotate, classify, plan_lines


class MarkerParserTest(unittest.TestCase):
    def test_parentheticals(self):
        cases = {"in German": "de", "IN FRENCH; SUBTITLED": "fr", "to Bridget, low in German": "de",
                 "somali, subtitled": "so", "subtitled German": "de", "Na'vi, subtitled": "other:navi",
                 "subtitled": "und", "in English": "en", "ASL - subtitled": "sign", "in a thick German accent": None,
                 "in British accent": None, "in disbelief": None, "fictitious character -\n no subtitle": None,
                 "Irish, 40's": None, "in German Nazi style uniforms": None, "GERMAN V.O.": "de",
                 "Elvish: with subtitles": "other:sindarin", "in Norwegian to her father:": "no",
                 "NOTE: All scenes in which Germans speak will be shot in German": None}
        for paren, code in cases.items():
            self.assertEqual(classify(paren), code, paren)

    def test_action_text(self):
        self.assertEqual(action_marker("She answers in German, still retreating."), ("de", "next"))
        self.assertEqual(action_marker("They talk in Farsi, subtitled."), ("fa", "scene"))
        self.assertIsNone(action_marker("upholstered in Italian silk"))

    def test_cue_marker_moves_to_the_dialogue_line(self):
        text, markers = annotate("          HANS (IN GERMAN)\n     Good evening.\n\n          ANNA\n     (in English)\n     Hi.\n")
        self.assertEqual(markers, [("de", "(IN GERMAN)"), ("en", "(in English)")])
        self.assertIn("HANS (IN GERMAN)\n     zzmk0zz Good evening.", text)
        self.assertIn("(in English)\n     zzmk1zz Hi.", text)

    def test_plan_lines(self):
        blocks = [{"kind": "action", "scene": 1, "text": "He answers in Italian."},
                  {"kind": "dialogue", "scene": 1, "speaker": "A", "dialogue": 0, "text": "Yes."},
                  {"kind": "dialogue", "scene": 1, "speaker": "B", "dialogue": 1, "text": "zzmk0zz No."},
                  {"kind": "dialogue", "scene": 1, "speaker": "B", "dialogue": 2, "text": "Why?"},
                  {"kind": "dialogue", "scene": 2, "speaker": "B", "dialogue": 3, "text": "Hello."}]
        marked, prose, generous = plan_lines(blocks, [("de", "(in German)")])
        self.assertEqual(marked, {1: "de"})
        self.assertEqual(prose, {0: "it", 1: "de"})
        self.assertEqual(generous, {0: "it", 1: "de", 2: "de"})


if __name__ == "__main__":
    unittest.main()
