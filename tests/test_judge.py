import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import judge  # noqa: E402


def payment_required(*_args, **_kwargs):
    raise urllib.error.HTTPError("url", 402, "Payment Required", {}, io.BytesIO(b"{}"))


class JudgeOutOfCreditTest(unittest.TestCase):
    def setUp(self):
        judge.out_of_credit.clear()

    def test_out_of_credit_writes_nothing_and_exits_with_its_own_code(self):
        # 2026-11-23: the judges' key hit its monthly cap and 12 films were saved with every window "error:402"
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp, "tt0000001")
            film.mkdir()
            (film / "strip.json").write_text(json.dumps({"segments": [
                {"start": 1.0, "end": 2.0, "label": "uncertain"}, {"start": 5.0, "end": 6.0, "label": "en"}]}))
            with mock.patch.object(sys, "argv", ["judge.py", str(film)]), \
                    mock.patch.dict(os.environ, {"LLM_URL": "http://gateway/v1/chat/completions", "LLM_API_KEY": "k"}), \
                    mock.patch.object(judge, "clip_wav", return_value=b"wav"), \
                    mock.patch.object(judge.urllib.request, "urlopen", side_effect=payment_required), \
                    mock.patch("sys.stderr", io.StringIO()):
                with self.assertRaises(SystemExit) as stop:
                    judge.main()
            self.assertEqual(stop.exception.code, judge.OUT_OF_CREDIT_EXIT)
            self.assertFalse((film / "judged.json").exists())


class Reply(io.BytesIO):
    headers = {}

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def reply(content):
    return Reply(json.dumps({"choices": [{"message": {"content": content}}]}).encode())


class JudgeRetryTest(unittest.TestCase):
    def setUp(self):
        judge.out_of_credit.clear()
        env = mock.patch.dict(os.environ, {"LLM_URL": "http://gateway/v1/chat/completions", "LLM_API_KEY": "k"})
        env.start()
        self.addCleanup(env.stop)
        sleep = mock.patch.object(judge.time, "sleep")
        self.sleep = sleep.start()
        self.addCleanup(sleep.stop)

    def test_timeout_and_broken_json_are_retried(self):
        # 2026-11-24: timeouts and unreadable replies were returned as errors on the first try
        replies = [TimeoutError(), reply("not json"), reply('{"language": "FR"}')]
        with mock.patch.object(judge.urllib.request, "urlopen", side_effect=replies):
            self.assertEqual(judge.ask("m", b"wav"), ("fr", 0))
        self.assertEqual(self.sleep.call_count, 2)

    def test_gives_up_after_three_tries(self):
        with mock.patch.object(judge.urllib.request, "urlopen", side_effect=TimeoutError()) as call:
            self.assertEqual(judge.ask("m", b"wav"), ("error:TimeoutError", 0))
        self.assertEqual(call.call_count, 3)

    def test_a_key_at_its_limit_counts_as_out_of_credit(self):
        # 2026-11-29: OpenRouter answered a full key with 403, not 402, and Sinners was saved with every window lost
        body = b'{"error":{"message":"... Key limit exceeded (monthly limit). $176.02 of $175.00 used","code":403}}'
        at_limit = urllib.error.HTTPError("url", 403, "Forbidden", {}, io.BytesIO(body))
        with mock.patch.object(judge.urllib.request, "urlopen", mock.Mock(side_effect=at_limit)):
            self.assertEqual(judge.ask("m", b"wav"), ("error:403", 0))
        self.assertTrue(judge.out_of_credit.is_set())

    def test_out_of_credit_is_not_retried(self):
        with mock.patch.object(judge.urllib.request, "urlopen", side_effect=payment_required) as call:
            self.assertEqual(judge.ask("m", b"wav"), ("error:402", 0))
        self.assertEqual(call.call_count, 1)


class JudgeTieBreakerTest(unittest.TestCase):
    def test_tie_breaker_is_asked_only_where_the_first_two_disagree(self):
        # 2026-11-24: muse-spark-open was ~70% of the judging bill but only decides windows the others split on
        answers = {("~google/gemini-pro-latest", b"a"): "fr", ("thinkingmachines/inkling", b"a"): "fr",
                   ("~google/gemini-pro-latest", b"b"): "fr", ("thinkingmachines/inkling", b"b"): "en",
                   ("meta/muse-spark-open", b"b"): "en"}
        asked = []
        def fake_ask(model, wav):
            asked.append((model, wav))
            return answers[(model, wav)], 0
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp, "tt0000001")
            film.mkdir()
            (film / "strip.json").write_text(json.dumps({"segments": [
                {"start": 1.0, "end": 2.0, "label": "uncertain"}, {"start": 3.0, "end": 4.0, "label": "uncertain"}]}))
            with mock.patch.object(sys, "argv", ["judge.py", str(film)]), \
                    mock.patch.object(judge, "clip_wav", side_effect=[b"a", b"b"]), \
                    mock.patch.object(judge, "ask", side_effect=fake_ask), mock.patch("sys.stdout", io.StringIO()):
                judge.main()
            windows = json.loads((film / "judged.json").read_text())["windows"]
        self.assertNotIn(("meta/muse-spark-open", b"a"), asked)
        self.assertEqual([w["judged"] for w in windows], ["fr", "en"])
        self.assertIsNone(windows[0]["judges"]["meta/muse-spark-open"])


class JudgeRetryErrorsTest(unittest.TestCase):
    def setUp(self):
        judge.out_of_credit.clear()

    def test_only_failed_calls_in_unresolved_windows_are_asked_again(self):
        # 2026-11-29: 8 windows across 7 films were left unresolved only because calls failed
        windows = [
            {"start": 1.0, "end": 2.0, "label": "uncertain", "judged": None, "judges": {
                "~google/gemini-pro-latest": "de", "thinkingmachines/inkling": "error:429", "meta/muse-spark-open": "error:TimeoutError"}},
            {"start": 3.0, "end": 4.0, "label": "uncertain", "judged": "fr", "judges": {
                "~google/gemini-pro-latest": "fr", "thinkingmachines/inkling": "fr", "meta/muse-spark-open": "error:429"}},
            {"start": 5.0, "end": 6.0, "label": "uncertain", "judged": None, "judges": {
                "~google/gemini-pro-latest": "fr", "thinkingmachines/inkling": "en", "meta/muse-spark-open": "it"}}]
        asked = []
        def fake_ask(model, wav):
            asked.append((model, wav))
            return "de", 0
        with tempfile.TemporaryDirectory() as tmp:
            film = Path(tmp, "tt0000001")
            film.mkdir()
            (film / "judged.json").write_text(json.dumps({"judges": list(judge.JUDGES), "windows": windows}))
            with mock.patch.object(sys, "argv", ["judge.py", str(film), "--retry-errors"]), \
                    mock.patch.object(judge, "clip_wav", return_value=b"a"), \
                    mock.patch.object(judge, "ask", side_effect=fake_ask), mock.patch("sys.stdout", io.StringIO()):
                judge.main()
            result = json.loads((film / "judged.json").read_text())["windows"]
        self.assertEqual(sorted(asked), [("meta/muse-spark-open", b"a"), ("thinkingmachines/inkling", b"a")])
        self.assertEqual([w["judged"] for w in result], ["de", "fr", None])
        self.assertEqual(result[1]["judges"]["meta/muse-spark-open"], "error:429")


if __name__ == "__main__":
    unittest.main()
