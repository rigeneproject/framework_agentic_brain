import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError

import studio as s


class Studio(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db = patch.object(s.b, "DB", Path(tmp.name)/"test.db")
        db.start()
        self.addCleanup(db.stop)

    def test_discovery(self):
        data = {"models": [{"name": n} for n in ["qwen3:4b","model:cloud","embed-text"]]
                + [{"name":"remote","remote_host":"ollama.com"}]}
        with patch.object(s, "local", return_value=data):
            self.assertEqual(s.models(), ["qwen3:4b"])

    def test_provider_boundaries(self):
        for provider in ("Ollama", "http://example.invalid"):
            with self.assertRaises(ValueError):
                s.respond(dict(provider=provider, model="test", key="secret", task="x"))

    def test_ollama_protocol(self):
        calls = [{"models":[{"name":"test"}]}]
        for obj in [dict(kind="plan",plan="somma",goal="reasoning"),
                    dict(kind="action",tool="sum",value=[17,25]),
                    dict(kind="final",answer="42",limits="interi",receipts=[1])]:
            calls.append(dict(done=True, message=dict(content=s.g.encode(obj))))
        with patch.object(s, "local", side_effect=calls) as transport:
            result = s.respond(dict(provider="Ollama",model="test",task="17+25"))
            self.assertEqual(result["receipts"][0]["result"],42)
            self.assertEqual(transport.call_args.args[1]["format"]["properties"]["kind"]["enum"],["final"])

    def test_cloud_history(self):
        with patch.object(s.b, "chat", side_effect=[
                '{"kind":"plan","goal":"learning","plan":"test"}',
                '{"kind":"final","answer":"ok","limits":"test","receipts":[]}']) as chat:
            s.respond(dict(provider="OpenAI",model="test",key="synthetic-key",task="continue",
                           history=[dict(user="first",answer="ok")]))
            state, endpoint, model, key = chat.call_args.args
            self.assertEqual(state["previous_turns"][0]["user"],"first")
            self.assertEqual(endpoint,s.CLOUD["OpenAI"])
            self.assertNotIn(key.encode(),s.b.DB.read_bytes())

    def test_http_boundaries(self):
        with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as http:
            thread = threading.Thread(target=http.serve_forever,daemon=True)
            thread.start()
            base = "http://127.0.0.1:" + str(http.server_port)
            try:
                with urlopen(base) as page:
                    self.assertIn(b"GOEF",page.read())
                for req in [Request(base+"/runs/brain.sqlite3"),
                            Request(base+"/chat",data=b"{}",headers={"Origin":"https://example.org"})]:
                    with self.assertRaises(HTTPError) as err:
                        urlopen(req)
                    self.assertIn(err.exception.code,(403,404))
            finally:
                http.shutdown()
