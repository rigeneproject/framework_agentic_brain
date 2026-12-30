import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import studio as s
import workspace as ws


class Permissions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/"files"
        self.root.mkdir()
        self.file = self.root/"a.txt"
        self.file.write_bytes(b"one")
        self.profile = dict(model="m", provider="Ollama", thread="a")
        for p in (patch.object(ws, "choose", return_value=str(self.root)),
                  patch.object(s.b, "DB", Path(tmp.name)/"chat.db")):
            p.start()
            self.addCleanup(p.stop)

    def access(self, mode="read"):
        data = dict(**self.profile, **ws.grant(dict(**self.profile,mode=mode)))
        self.addCleanup(ws.revoke,data["token"])
        return ws.get(data)

    def test_read_only(self):
        folder = self.access()
        self.assertEqual(folder.action("list_files","."),[dict(path="a.txt", directory=False)])
        self.assertEqual(folder.action("read_file","a.txt")["text"], "one")
        with self.assertRaises(ws.Denied):
            folder.action("write_file",dict(path="a.txt",content="two"))

    def test_boundaries(self):
        folder = self.access("write")
        for name in ("../a.txt","C:/a.txt","/a.txt","a.txt:stream","./a.txt",
                     "a.exe","con.txt",".git/config.txt","secret\\a.txt","a.txt."):
            with self.subTest(name=name), self.assertRaises(ws.Denied):
                folder.action("write_file", dict(path=name,content="x"))

    def test_link(self):
        import os
        try:
            os.link(self.file,self.root/"hard.txt")
        except PermissionError:
            from types import SimpleNamespace
            info = SimpleNamespace(st_mode=self.file.stat().st_mode,st_nlink=2)
            with patch.object(Path,"lstat",return_value=info), self.assertRaises(ws.Denied):
                ws.regular(self.file,False)
            return
        with self.assertRaises(ws.Denied):
            self.access().action("read_file","hard.txt")

    def test_approval(self):
        folder = self.access("write")
        ticket = folder.action("write_file",dict(path="a.txt",content="two"))["ticket"]
        self.assertEqual(self.file.read_bytes(),b"one")
        folder.commit(ticket)
        self.assertEqual(self.file.read_bytes(),b"two")
        with self.assertRaises(ws.Denied):
            folder.commit(ticket)

    def test_changed(self):
        folder = self.access("write")
        ticket = folder.action("write_file",dict(path="a.txt",content="two"))["ticket"]
        self.file.write_bytes(b"new")
        with self.assertRaises(ws.Denied):
            folder.commit(ticket)
        self.assertEqual(self.file.read_bytes(),b"new")

    def test_revocation(self):
        folder = self.access()
        with self.assertRaises(ws.Denied):
            ws.get(dict(self.profile,thread="b",token=folder.token))
        ws.revoke(folder.token)
        with self.assertRaises(ws.Denied):
            folder.action("read_file","a.txt")

    def test_cloud(self):
        data = dict(self.profile,provider="OpenAI",mode="read")
        scope = ws.grant(data)
        self.addCleanup(ws.revoke,scope["token"])
        with self.assertRaises(ValueError):
            s.respond(dict(data,token=scope["token"],task="read",key="dummy-key"))

    def test_history(self):
        for i in range(35):
            task = "Turn " + str(i)
            reply = s.b.run(task,lambda st: s.g.encode(
                dict(kind="plan",goal="learning",plan="test") if not st["turn"] else
                dict(kind="final",answer="yes",limits="test",receipts=[])))
            s.chats.record(dict(self.profile,task=task),reply)
        page = s.chats.recent(self.profile,True)
        self.assertEqual(len(page),30)
        self.assertEqual(len(s.chats.recent(dict(self.profile,before=page[0]["seq"]),True)),5)
        self.assertEqual(len(s.chats.recent(self.profile)),35)
        self.assertEqual(s.chats.threads(dict(self.profile,model="other")),[])
        self.assertEqual(s.chats.threads(self.profile)[0]["turns"],35)
