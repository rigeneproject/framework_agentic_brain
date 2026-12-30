import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import brain as b

PLAN = '{"kind":"plan","goal":"reasoning","plan":"Check"}'
SUM = '{"kind":"action","tool":"sum","value":[17,25]}'
FINAL = '{"kind":"final","answer":"42","limits":"integers","receipts":[1]}'
URL = "https://example.invalid/v1/chat/completions"
KEY = "synthetic-credential-for-testing"


class Runtime(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for obj, attr, value in [(b, "DB", self.root/"test.db"), (b.g, "ROOT", self.root)]:
            p = patch.object(obj, attr, value)
            p.start()
            self.addCleanup(p.stop)

    def work(self):
        sid = b.start("calculate")["id"]
        b.step(sid, 0, PLAN)
        return sid

    def test_api_loop(self):
        replies = iter([PLAN, SUM, FINAL])

        def send(req, timeout):
            self.assertEqual(req.get_header("Authorization"), "Bearer " + KEY)
            self.assertNotIn(KEY.encode(), req.data)
            self.assertEqual(json.loads(req.data)["messages"][0]["role"], "system")
            choice = dict(finish_reason="stop", message=dict(content=next(replies)))
            return io.BytesIO(json.dumps(dict(choices=[choice])).encode())

        with patch.object(b, "build_opener") as opener:
            opener.return_value.open.side_effect = send
            result = b.run("compute", lambda s: b.chat(s, URL, "mock", KEY))
        self.assertEqual(result["receipts"][0]["result"], 42)
        self.assertNotIn(KEY.encode(), b.DB.read_bytes())

    def test_no_plan(self):
        with self.assertRaises(ValueError):
            b.step(b.start("x")["id"], 0, FINAL)

    def test_unknown_action_terminal(self):
        sid = self.work()
        with self.assertRaises(ValueError):
            b.step(sid, 1, SUM.replace("sum", "shell"))
        with self.assertRaises(ValueError):
            b.step(sid, 1, SUM)

    def test_replay_and_closed(self):
        sid = self.work()
        b.step(sid, 1, SUM)
        with self.assertRaises(ValueError):
            b.step(sid, 1, SUM)
        self.assertEqual(b.step(sid, 2, FINAL)["phase"], "done")
        with self.assertRaises(ValueError):
            b.step(sid, 3, FINAL)

    def test_receipt_mismatch(self):
        with self.assertRaises(ValueError):
            b.step(self.work(), 1, FINAL)

    def test_budget(self):
        sid = self.work()
        for i in range(1, 5):
            b.step(sid, i, SUM)
        with self.assertRaises(ValueError):
            b.step(sid, 5, SUM)

    def test_stop(self):
        sid = self.work()
        (self.root/"STOP").touch()
        with self.assertRaises(InterruptedError):
            b.step(sid, 1, SUM)

    def test_bad_arguments(self):
        for raw in [SUM.replace("17", "true"), SUM.replace("17", "1.5"),
                    SUM.replace('"sum"', '"sum","tool":"sum"'), SUM+"x"]:
            with self.assertRaises(ValueError):
                b.step(self.work(), 1, raw)

    def test_proposal(self):
        self.assertEqual(b.execute("propose", "change policy")["status"], "PENDING")
        self.assertEqual(b.execute("count", "a b")["words"], 2)
        self.assertEqual(b.execute("goal", "learning")["id"], "learning")

    def test_endpoint_and_redirect(self):
        with self.assertRaises(ValueError):
            b.chat({}, "http://example.invalid", "mock", KEY)
        with self.assertRaises(ValueError):
            b.NoRedirect().redirect_request()

    def test_secret_echo(self):
        response = dict(choices=[dict(finish_reason="stop", message=dict(content=KEY))])
        with patch.object(b, "build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps(response).encode())
            with self.assertRaises(ValueError):
                b.chat({}, URL, "mock", KEY)
