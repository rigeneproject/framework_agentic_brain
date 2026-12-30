import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import goef as g


class Lab(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)/"snapshot"

    def test_trial(self):
        result = g.run(self.out)
        self.assertEqual((result["n"], result["regressions"], result["api_calls"]), (18, 2, 0))
        self.assertFalse(result["passed"])
        self.assertEqual(len((self.out/"EVOLUTION_LEDGER.jsonl").read_bytes().splitlines()), 12)
        self.assertFalse(g.read(self.out, "SKILL_GRAPH")["nodes"][-1]["enabled"])
        self.assertEqual(len(g.recall(g.read(self.out, "MEMORY_GRAPH"), "label")), 6)
        g.verify(g.SEED)

    def test_no_overwrite(self):
        g.run(self.out)
        with self.assertRaises(FileExistsError):
            g.run(self.out)

    def test_stop(self):
        with patch.object(g, "ROOT", self.out.parent):
            (g.ROOT/"STOP").touch()
            with self.assertRaises(InterruptedError):
                g.run(self.out)
            self.assertFalse(self.out.exists())

    def test_integrity(self):
        g.run(self.out)
        (self.out/"EXPERIMENTS.jsonl").write_bytes(b"")
        with self.assertRaises(ValueError):
            g.verify(self.out)

    def test_chain(self):
        g.run(self.out)
        ledger = self.out/"EVOLUTION_LEDGER.jsonl"
        ledger.write_bytes(ledger.read_bytes().replace(b"observe", b"changed"))
        (self.out/"manifest.json").write_bytes(g.encode(g.manifest(self.out)).encode())
        with self.assertRaisesRegex(ValueError, "chain"):
            g.verify(self.out)

    def test_dependencies(self):
        for deps in (["x"], ["missing"]):
            with self.assertRaises(ValueError):
                g.order([dict(id="x", depends=deps)])

    def test_denial(self):
        with self.assertRaises(ValueError):
            g.propose({"nodes":[]}, "change_permissions", {})
        self.assertFalse(any(t["enabled"] for t in g.read(g.SEED,"TASK_GRAPH")["nodes"]))

    def test_transport(self):
        def fake(headers, body):
            self.assertEqual(headers["Authorization"], "Bearer synthetic")
            self.assertNotIn("synthetic", str(body))
            return {"choices":[{"message":{"content":"ok"}}]}
        with patch.dict(os.environ, {"GOEF_API_KEY":"synthetic"}):
            self.assertEqual(g.ChatAdapter("mock",fake).generate("test"), "ok")

    def test_no_key(self):
        with patch.dict(os.environ, {"GOEF_API_KEY":""}):
            with self.assertRaises(ValueError):
                g.ChatAdapter("mock", None).generate("test")
