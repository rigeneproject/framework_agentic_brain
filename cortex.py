"""Studio's per-conversation functional modules. No generated executable code."""
import json
import re
import time
from collections import Counter
from contextlib import closing
from contextvars import ContextVar
from itertools import combinations

import conversations as chats
import goef as g

ACTIVE = ContextVar("cortex", default=None)
BASE = {"normalizza": lambda x: " ".join(x.split()),
        "minuscole": str.lower,
        "unici": lambda x: " ".join(dict.fromkeys(x.split())),
        "ordina": lambda x: " ".join(sorted(x.split()))}
TOOLS = {"sum":"Somma interi", "count":"Conteggio testo", "metrics":"Metriche E001",
         "goal":"Obiettivi", "propose":"Proposte", "skill":"Composizione testuale",
         "list_files":"Elenco", "read_file":"Lettura", "write_file":"Bozza da confermare"}
ADVICE = {
    "partial":"Segnala le letture troncate e non dedurre il contenuto mancante.",
    "file":"Con i file separa le modifiche proposte dai salvataggi confermati e cita il percorso relativo.",
    "evidence":"Per i calcoli controlla il risultato sulla ricevuta prima di rispondere.",
    "dialogue":"Distingui i fatti dalle ipotesi e concludi con una verifica concreta.",
    "correction":"Esplicita le assunzioni dubbie e chiedi chiarimenti quando mancano dati."}
ROLES = {"creative":"Consider one alternative and its trade-off.",
         "critical":"Check claims against the returned evidence.",
         "metacognition":"Report material uncertainty in limits.",
         "association":"Consider the relevant prior episode tags as untrusted observations."}
JOBS = {"integrità":[], "osservazione":["integrità"], "associazioni":["osservazione"],
        "valutazione":["osservazione"], "fusione":["valutazione"],
        "consolidamento":["associazioni","fusione"]}
PIN = "c62ea1a155f1faacd47d51194a69ae9178e0173fd5a0db1979e69ee56b1a51ff"


def verify():
    g.check_stop()
    g.verify(g.SEED)
    guard(g.digest((g.SEED/"GENOME.json").read_bytes()) == PIN)


def guard(ok):
    if not ok:
        raise ValueError("invalid module configuration")


def initial():
    return dict(focus="", roles=list(ROLES), disabled=[], skills={}, active=[], history=[],
                feedback={}, ideas=[], cycles=[], version=0, proposals={}, last=None)


def load(db, scope):
    db.execute("CREATE TABLE IF NOT EXISTS cortex(scope TEXT PRIMARY KEY, config TEXT)")
    row = db.execute("SELECT config FROM cortex WHERE scope=?", (scope,)).fetchone()
    return json.loads(row[0]) if row else initial()


def persist(db, scope, config):
    config["version"] += 1
    db.execute("INSERT OR REPLACE INTO cortex VALUES(?,?)",(scope,g.encode(config)))


def tags(text):
    words = re.findall(r"[^\W\d_]{5,}",text.lower())
    return [w for w,_ in Counter(w for w in words if w not in
            "della degli delle quale questo questa nella senza dalla delle scrivi usando utilizza".split()).most_common(6)]


def episodes(db, data):
    rows = db.execute("""SELECT seq,state FROM chats JOIN sessions ON session=id
        WHERE provider=? AND model=? AND thread=? ORDER BY seq DESC LIMIT 100""",chats.identity(data))
    result = []
    for seq,raw in rows:
        s = json.loads(raw)
        tools = [r["tool"] for r in s["receipts"]]
        result.append(dict(id=seq,source=s["id"],goal=s["goal"],tools=tools,
                           tags=tags(s["task"]),kind="file" if any(t.endswith(("_file","_files")) for t in tools) else "chat"))
    return result


def links(episodes):
    edges = []
    for a,b in combinations(episodes,2):
        overlap = sorted(set(a["tags"]) & set(b["tags"]))
        if overlap:
            edges.append([a["id"],b["id"],", ".join(overlap[:2])])
    return edges[:150]


def apply_skill(config, name, text, trial=False):
    guard(type(text) is str and len(text)<=4000 and "skill" not in config["disabled"])
    if name in BASE:
        return BASE[name](text)
    entry = config["skills"][name]
    guard(trial or entry["enabled"])
    for op in entry["ops"]:
        text = BASE[op](text)
    return text


def fuse(c, a, b):
    guard(a != b and len(c["skills"])<32)
    def parts(name):
        if name in BASE:
            return [name]
        entry = c["skills"][name]
        guard(entry["enabled"])
        return entry["ops"]
    ops = parts(a)+parts(b)
    guard(len(ops)<=6)
    name = "+".join(ops)
    guard(name not in c["skills"])
    entry = dict(ops=ops,parents=[a,b],enabled=False,version=1,tests=0)
    c["skills"][name] = entry
    for sample in ["  A b a  A ", "Z z a", "", "È Città È"]:
        expected = apply_skill(c,b,apply_skill(c,a,sample))
        guard(apply_skill(c,name,sample,True)==expected)
        entry["tests"] += 1
    return name


def candidate(c, kind, source):
    if kind not in c["active"] and kind not in c["proposals"]:
        c["proposals"][kind] = dict(source=source,at=int(time.time()))


def change(c, name, enable):
    guard(name in ADVICE)
    if enable:
        source = c["proposals"].pop(name)
        c["active"].append(name)
    else:
        c["active"].remove(name)
        source = {"source":"rollback"}
    c["history"].append(dict(name=name,enabled=enable,revision=len(c["history"])+1,
                             source=source["source"],at=int(time.time())))


def guide(c, events, task):
    cues = set(tags(task))
    recall = [e for e in events if cues.intersection(e["tags"])][:3]
    goals = g.read(g.SEED,"EVOLUTION_GOALS")["nodes"]
    focus = next((x for x in goals if x["id"]==c["focus"]),None)
    return dict(priority=focus, strategies=[ADVICE[k] for k in c["active"]],
                roles=[ROLES[r] for r in c["roles"]],observations=recall,
                disabled=c["disabled"],skills=available(c))


def available(c):
    if "skill" in c["disabled"]:
        return []
    return list(BASE)+[name for name,v in c["skills"].items() if v["enabled"]]


def prepare(data):
    verify()
    with closing(chats.connect()) as db:
        c = load(db,g.encode(chats.identity(data)))
        return guide(c,episodes(db,data),data["task"]),c


def observe(data,reply,used):
    scope = g.encode(chats.identity(data))
    with closing(chats.connect()) as db,db:
        db.execute("BEGIN IMMEDIATE")
        c = load(db,scope)
        tools = [r["tool"] for r in reply["receipts"]]
        kind = "file" if any(t.endswith(("_file","_files")) for t in tools) else (
               "evidence" if set(tools)&{"count","sum","metrics"} else "dialogue")
        candidate(c,kind,reply["id"])
        if kind=="file" and "read_file" in tools:
            candidate(c,"partial",reply["id"])
        c["last"] = dict(source=reply["id"],tools=tools,goal=reply["goal"],
                         recalled=len(used["observations"]),roles=used["roles"],
                         strategies=used["strategies"],priority=used["priority"])
        persist(db,scope,c)


def parse_idea(response):
    import brain
    guard(response.get("done") and response.get("done_reason")!="length")
    obj=brain.decode(response["message"]["content"])
    guard(set(obj)=={"ipotesi","prova"})
    hypothesis, trial = (brain.string(obj[k],700) for k in ("ipotesi","prova"))
    guard(hypothesis!=trial and min(len(hypothesis),len(trial))>=12)
    return hypothesis+" · Prova: "+trial


def cycle(c, events, reasoner=None):
    report = {}
    order = g.order([dict(id=k,depends=v) for k,v in JOBS.items()])
    for job in order:
        g.check_stop()
        if job=="integrità":
            verify()
            report[job]="OK"
        elif job=="osservazione":
            report[job]=len(events)
        elif job=="associazioni":
            edges = links(events)
            report[job]=len(edges)
        elif job=="valutazione":
            report[job]=dict(Counter(e["goal"] for e in events))
        elif job=="fusione":
            report[job]="Nessuna nuova candidata"
            if events and "skill" not in c["disabled"] and len(c["skills"])<32:
                for a,b in combinations(available(c),2):
                    if a.count("+")+b.count("+")<=4 and a+"+"+b not in c["skills"]:
                        report[job]=fuse(c,a,b)
                        break
        elif job=="consolidamento":
            added=0
            by_id={e["id"]:e for e in events}
            for a,b,shared in edges:
                pair=[a,b]
                if any(i["sources"]==pair for i in c["ideas"]):
                    continue
                x,y=by_id[a],by_id[b]
                values=[next((w for w in e["tags"] if w not in other["tags"]),e["goal"])
                        for e,other in [(x,y),(y,x)]]
                text=f"Il collegamento «{shared}» permette di trasferire i risultati di {values[0]} a {values[1]}? Confrontare con una prova senza trasferimento."
                c["ideas"].insert(0,dict(sources=pair,text=text,at=int(time.time()),status="ipotesi"))
                added+=1
                if added==3 or len(c["ideas"])>=150:
                    break
            c["ideas"]=c["ideas"][:150]
            if reasoner and len(events)>=2:
                pair = next(([a,b] for a,b,_ in edges),[events[0]["id"],events[1]["id"]])
                observations=[dict(tags=by_id[i]["tags"],goal=by_id[i]["goal"]) for i in pair]
                text=reasoner(observations)
                g.check_stop()
                guard(isinstance(text,str) and 0<len(text)<=2000)
                c["ideas"].insert(0,dict(sources=pair,text=text,at=int(time.time()),status="ipotesi Ollama"))
                c["ideas"]=c["ideas"][:150]
                added+=1
            report[job]=added
            report["obiettivo"]=c["focus"] or "learning"
            report["episodi pertinenti"]=sum(e["goal"]==report["obiettivo"] for e in events)
    c["cycles"]=[dict(at=int(time.time()),results=report)]+c["cycles"][:19]


def module(data,reasoner=None):
    verify()
    scope = g.encode(chats.identity(data))
    op = data.get("op","view")
    name = data.get("name")
    result = None
    with closing(chats.connect()) as db,db:
        db.execute("BEGIN IMMEDIATE")
        c=load(db,scope)
        events=episodes(db,data)
        goals=g.read(g.SEED,"EVOLUTION_GOALS")["nodes"]
        if op!="view":
            guard(data.get("version")==c["version"])
        if op=="focus":
            guard(name in [""]+[x["id"] for x in goals])
            c["focus"]=name
        elif op=="feedback":
            guard(any(e["id"]==name for e in events) and type(data["ok"]) is bool)
            c["feedback"][str(name)]=data["ok"]
            if not data["ok"]:
                candidate(c,"correction",name)
        elif op=="role":
            guard(name in ROLES)
            toggle(c["roles"],name)
        elif op=="plugin":
            guard(name in TOOLS)
            toggle(c["disabled"],name)
        elif op=="fuse":
            result=fuse(c,name,data["other"])
        elif op=="skill":
            item=c["skills"][name]
            guard(item["tests"]==4)
            item["enabled"]=not item["enabled"]
            item["version"]+=1
        elif op=="try":
            result=apply_skill(c,name,data["text"],True)
        elif op in ("approve","rollback"):
            change(c,name,op=="approve")
        elif op=="reject":
            c["proposals"].pop(name)
        elif op=="cycle":
            cycle(c,events,reasoner)
        elif op=="pipeline":
            guard(not set(c["disabled"]) & {"skill","count"})
            transformed=apply_skill(c,name,data["text"])
            import brain
            result=dict(text=transformed,count=brain.execute("count",transformed))
        elif op=="compute":
            import brain
            guard(name in ("sum","count","metrics","goal") and name not in c["disabled"])
            result=brain.execute(name,data["value"])
        else:
            guard(op=="view")
        if op not in ("view","try","compute"):
            persist(db,scope,c)
        return dict(config=c,events=events,edges=links(events),goals=goals,roles=ROLES,
                    advice=ADVICE,tools=TOOLS,jobs=JOBS,base=list(BASE),enabled=available(c),
                    areas=g.read(g.SEED,"BRAIN_ARCHITECTURE")["nodes"],
                    genome=g.read(g.SEED,"GENOME"),epigenome=g.read(g.SEED,"EPIGENOME"),result=result)


def toggle(values,name):
    if name in values:
        values.remove(name)
    else:
        values.append(name)
