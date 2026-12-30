import json
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import studio as s
import context_window as cw


class ContextWindow(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        db=patch.object(s.b,"DB",Path(tmp.name)/"test.db")
        db.start()
        self.addCleanup(db.stop)
        self.data=dict(provider="Ollama", model="test", thread="thread1")

    def populate(self, count):
        with closing(s.chats.connect()) as db,db:
            for i in range(count):
                task="Ricorda: Ametista usa VIOLETTA." if i==0 else f"Turno {i} " + "testo " * 120
                state=dict(id=str(i),task=task,answer="confermato",goal="learning",receipts=[])
                db.execute("INSERT INTO sessions VALUES (?,?)",(str(i),json.dumps(state)))
                db.execute("INSERT INTO chats(provider,model,thread,session,title,actions) VALUES(?,?,?,?,?,?)",
                           (*s.chats.identity(self.data),str(i),"test",0))

    def test_selective_recall(self):
        self.populate(100)
        recent,notes,report=cw.Window(self.data).pack("Parlami di Ametista",2900)
        self.assertIn("VIOLETTA",str(notes))
        self.assertTrue(recent[-1]["user"].startswith("Turno 99 "))
        self.assertGreater(report["older"],len(notes))
        self.assertLessEqual(report["used"],report["budget"])
        with closing(s.chats.connect()) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM sessions").fetchone()[0],100)
        self.assertEqual(cw.preview(self.data)["total"],100)

    def test_small(self):
        self.populate(5)
        recent,notes,report=cw.Window(self.data).pack()
        self.assertEqual(len(recent),5)
        self.assertEqual(notes,[])

    def test_profile(self):
        self.populate(10)
        self.assertEqual(cw.preview(dict(self.data,tokens=16384))["tokens"],16384)
        self.assertEqual(cw.preview(self.data)["tokens"],16384)
        for alt in (dict(thread="other"),dict(model="other"),dict(provider="OpenAI")):
            r=cw.preview(dict(self.data,**alt))
            self.assertEqual(r["total"],0)
            self.assertEqual(r["tokens"],32768 if "provider" in alt else 8192)

    def test_limits(self):
        for bad in (True,0,999,65536):
            with self.assertRaises(ValueError):
                cw.preview(dict(self.data,tokens=bad))
        with self.assertRaises(cw.ContextFull):
            cw.Window(self.data).pack(fixed=50000)

    def test_local_transport(self):
        self.populate(90)
        cw.preview(dict(self.data,tokens=16384))
        replies=iter([dict(kind="plan",goal="learning",plan="test"),
                      dict(kind="final",answer="ok",limits="test",receipts=[])])
        def fake(route,body):
            self.assertEqual(body["options"]["num_ctx"],16384)
            self.assertIn("VIOLETTA",body["messages"][1]["content"])
            return dict(done=True,message=dict(content=json.dumps(next(replies))))
        with patch.object(s,"models",return_value=["test"]),patch.object(s,"local",side_effect=fake):
            r=s.respond(dict(self.data,task="Ametista"))
        self.assertGreater(r["context_usage"]["extracts"],0)

    def test_cloud_transport(self):
        self.data["provider"]="OpenAI"
        self.populate(140)
        replies=iter([dict(kind="plan",goal="learning",plan="test"),
                      dict(kind="final",answer="ok",limits="test",receipts=[])])
        def fake(state,*args):
            self.assertNotIn("window_tokens",state)
            self.assertIn("VIOLETTA",str(state["older_excerpts"]))
            return json.dumps(next(replies))
        with patch.object(s.b,"chat",side_effect=fake):
            s.respond(dict(self.data,task="Ametista",key="dummy-key"))

    def test_long_turn(self):
        text="contenuto. "*200+"Decisione: mantenere GOEF."
        self.assertIn("mantenere GOEF",cw.excerpt(text,120))
        self.assertEqual(s.b.start("x"*12000)["task"],"x"*12000)
        with self.assertRaises(ValueError):
            s.b.start("x"*12001)
