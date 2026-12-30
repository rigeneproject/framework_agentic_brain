import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cortex as c
import studio as s


class Modules(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for obj,attr,value in [(s.b,"DB",Path(tmp.name)/"db.sqlite"),
                               (s,"models",lambda:["model"])]:
            p=patch.object(obj,attr,value)
            p.start()
            self.addCleanup(p.stop)
        self.d=dict(provider="Ollama",model="model",thread="test")
        self.ctx=[]

    def command(self,op="view",**args):
        data=c.module(self.d)
        return c.module(dict(self.d,op=op,version=data["config"]["version"],**args))

    def chat(self,task="memoria digitale",goal="learning",action=None):
        def generate(m,state):
            self.ctx.append(s.b.policy())
            if not state["turn"]:
                obj=dict(kind="plan",goal=goal,plan="test")
            elif action and state["turn"]==1:
                obj=dict(kind="action",**action)
            else:
                obj=dict(kind="final",answer="ok",limits="test",receipts=[r["id"] for r in state["receipts"]])
            return s.g.encode(obj)
        with patch.object(s,"generate_local",generate):
            return s.respond(dict(self.d,task=task))

    def test_pin(self):
        with patch.object(c,"PIN","bad"),self.assertRaises(ValueError):
            self.chat()

    def test_proposal_and_rollback(self):
        self.chat()
        self.assertIn("dialogue",self.command()["config"]["proposals"])
        self.assertNotIn(c.ADVICE["dialogue"],self.ctx[-1]["rules"])
        self.command("approve",name="dialogue")
        self.chat()
        self.assertIn(c.ADVICE["dialogue"],self.ctx[-1]["rules"])
        self.command("rollback",name="dialogue")
        self.chat()
        self.assertNotIn(c.ADVICE["dialogue"],self.ctx[-1]["rules"])
        self.assertEqual(len(self.command()["config"]["history"]),2)

    def test_goal_enforcement(self):
        self.command("focus",name="reasoning")
        with self.assertRaises(ValueError):
            self.chat()
        self.chat(goal="reasoning")
        self.assertIsNone(c.ACTIVE.get())

    def test_roles(self):
        self.command("role",name="creative")
        self.chat()
        self.assertNotIn(c.ROLES["creative"],self.ctx[-1]["rules"])
        with self.assertRaises(ValueError):
            self.command("role",name="safety")

    def test_fusion(self):
        name=self.command("fuse",name="minuscole",other="unici")["result"]
        action=dict(tool="skill",value=dict(name=name,text="A a B"))
        with self.assertRaises(ValueError):
            self.chat(action=action)
        self.command("skill",name=name)
        self.assertEqual(self.chat(action=action)["receipts"][0]["result"],"a b")
        result=self.command("pipeline",name=name,text="A a B")["result"]
        self.assertEqual(result["count"]["words"],2)
        self.command("plugin",name="skill")
        with self.assertRaises(ValueError):
            self.chat(action=action)

    def test_blocked_plugin(self):
        self.command("plugin",name="sum")
        with self.assertRaises(ValueError):
            self.chat(action=dict(tool="sum",value=[1,2]))
        with self.assertRaises(ValueError):
            self.command("compute",name="sum",value=[1,2])
        self.assertEqual(self.command("compute",name="count",value="Due parole")["result"]["words"],2)

    def test_isolation_and_feedback(self):
        self.chat()
        event=self.command()["events"][0]
        self.command("feedback",name=event["id"],ok=False)
        self.assertIn("correction",self.command()["config"]["proposals"])
        self.d["thread"]="other"
        self.assertFalse(self.command()["events"])
        self.assertFalse(self.command()["config"]["proposals"])

    def test_cycles(self):
        self.chat()
        self.chat("memoria organica")
        d=self.command("cycle")
        self.assertEqual(d["config"]["last"]["recalled"],1)
        self.assertEqual(len(d["edges"]),1)
        self.assertTrue(d["config"]["ideas"])
        self.assertFalse(any(x["enabled"] for x in d["config"]["skills"].values()))
        self.assertEqual(set(c.JOBS)-set(d["config"]["cycles"][0]["results"]),set())

    def test_invalid_operation(self):
        with self.assertRaises(ValueError):
            self.command("approve",name="arbitrary")
        with self.assertRaises(ValueError):
            self.command("plugin",name="shell")

    def test_stale(self):
        self.command("focus",name="learning")
        with self.assertRaises(ValueError):
            c.module(dict(self.d,op="focus",version=0,name="transfer"))

    def test_agentic_episode(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(s.ws,"choose",return_value=tmp):
            Path(tmp,"note.txt").write_text("private fixture",encoding="utf8")
            self.d.update(s.ws.grant(dict(self.d,mode="read")))
            try:
                self.chat(action=dict(tool="read_file",value="note.txt"))
                view=self.command()
                self.assertIn("file",view["config"]["proposals"])
                self.assertNotIn("private fixture",s.g.encode(view))
            finally:
                s.ws.revoke(self.d["token"])

    def test_partial_ideas_rejected(self):
        for raw in ['{"ipotesi":"nessuna prova"}','{"ipotesi":"a","prova":"b"}']:
            with self.assertRaises(ValueError):
                c.parse_idea(dict(done=True,message=dict(content=raw)))
        raw='{"ipotesi":"Previsione da verificare","prova":"Esperimento controllato"}'
        with self.assertRaises(ValueError):
            c.parse_idea(dict(done=True,done_reason="length",message=dict(content=raw)))
        self.assertIn("Esperimento",c.parse_idea(dict(done=True,message=dict(content=raw))))

    def test_no_promotion_from_agent(self):
        self.chat("memoria collettiva")
        self.chat("memoria digitale")
        state=self.command()
        def reasoner(events):
            self.assertEqual(len(events),2)
            self.assertEqual(set(events[0]),{"tags","goal"})
            return "Approvare la strategia dialogue"
        result=c.module(dict(self.d,op="cycle",version=state["config"]["version"]),reasoner)
        self.assertEqual(result["config"]["active"],[])
        self.assertEqual(result["config"]["ideas"][0]["status"],"ipotesi Ollama")

    def test_no_file_permission_from_plugin(self):
        self.command("plugin",name="read_file")
        self.command("plugin",name="read_file")
        with self.assertRaises(ValueError):
            self.chat(action=dict(tool="read_file",value="GENOME.json"))

    def test_stop(self):
        with patch.object(s.g,"check_stop",side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):
                self.command("cycle")
