"""Bounded extractive memory for GOEF Studio. Original sessions stay untouched."""
import json
import re
from contextlib import closing

import conversations as chats
import goef as g

LOCAL = (4096, 8192, 16384, 32768)
CLOUD = LOCAL + (65536, 131072)
IMPORTANT = re.compile(r"\b(decis\w*|vincol\w*|obiettiv\w*|prefer\w*|ricorda|mai|sempre|"
                       r"evita|correzion\w*|invece|prossim\w*|todo|must|remember|avoid|goal|decision)\b", re.I)
WORDS = re.compile(r"[\w-]{4,}")
STOP = set("della delle questo questa sono come nella cosa quale dove anche della degli dopo tutti voglio vorrei".split())


class ContextFull(ValueError):
    pass


def length(value):
    return len(g.encode(value).encode("utf-8"))


def terms(text):
    return set(WORDS.findall(text.casefold()))-STOP


def excerpt(text, limit):
    clean = " ".join(text.split())
    if len(clean)<=limit:
        return clean
    sentences = re.split(r"(?<=[.!?;])\s+|\n+", text)
    selected = next((s for s in reversed(sentences) if IMPORTANT.search(s)), clean)
    selected = " ".join(selected.split())
    if len(selected)<=limit:
        return selected
    hit = IMPORTANT.search(selected)
    start = max(0,hit.start()-40) if hit else 0
    return ("…" if start else "") + selected[start:start+limit-2] + "…"


def settings(db, data, requested=None):
    key = g.encode(chats.identity(data))
    local = data["provider"] == "Ollama"
    choices = LOCAL if local else CLOUD
    db.execute("CREATE TABLE IF NOT EXISTS context_settings(scope TEXT PRIMARY KEY, tokens INTEGER)")
    if requested is not None:
        if type(requested) is not int or requested not in choices:
            raise ValueError("Invalid window")
        db.execute("INSERT OR REPLACE INTO context_settings VALUES (?,?)",(key,requested))
    row = db.execute("SELECT tokens FROM context_settings WHERE scope=?", (key,)).fetchone()
    return row[0] if row else (8192 if local else 32768)


def index(db,data):
    db.execute("""CREATE TABLE IF NOT EXISTS context_notes(
        session TEXT PRIMARY KEY, cost INTEGER, note TEXT)""")
    missing = db.execute("""SELECT session,state FROM chats JOIN sessions ON session=id
        LEFT JOIN context_notes USING(session)
        WHERE provider=? AND model=? AND thread=? AND note IS NULL""",chats.identity(data))
    for sid,raw in missing:
        s=json.loads(raw)
        pair=dict(user=s["task"],answer=s["answer"])
        note=dict(user=excerpt(pair["user"],260),answer=excerpt(pair["answer"],170))
        db.execute("INSERT OR IGNORE INTO context_notes VALUES(?,?,?)",
                   (sid,length(pair)+2,g.encode(note)))


class Window:
    def __init__(self,data,requested=None):
        self.data=data
        with closing(chats.connect()) as db,db:
            self.tokens=settings(db,data,requested)
            index(db,data)
            self.rows=db.execute("""SELECT seq,session,cost,note FROM chats JOIN context_notes USING(session)
                WHERE provider=? AND model=? AND thread=? ORDER BY seq DESC""",chats.identity(data)).fetchall()
        self.cache={}

    def pack(self,task="",fixed=0):
        # Estimate 2.5 UTF-8 bytes per token. Keep headroom for templates and output.
        budget=int((self.tokens-1900)*2.5)-fixed
        if budget<0:
            raise ContextFull("Il messaggio e le azioni superano il budget stimato. Aumenta il contesto o riduci la richiesta.")
        budget=min(budget, (self.tokens*2))
        cache_key=(task,budget)
        if cache_key in self.cache:
            return self.cache[cache_key]
        total=sum(r[2] for r in self.rows)
        compact=total>budget*0.85
        recent_budget=int(budget*0.64) if compact else budget
        recent=[]
        cost=0
        with closing(chats.connect()) as db:
            for seq,sid,size,note in self.rows:
                if cost+size>recent_budget:
                    break
                state=json.loads(db.execute("SELECT state FROM sessions WHERE id=?",(sid,)).fetchone()[0])
                recent.append(dict(user=state["task"],answer=state["answer"]))
                cost+=size
        older=self.rows[len(recent):]
        selected=[]
        if older:
            query=terms(task)
            def rank(r):
                note=json.loads(r[3])
                text=note["user"]+" "+note["answer"]
                return (4*len(query & terms(text)) + 2*bool(IMPORTANT.search(note["user"]))
                        + 3*(r==older[0]) + (r==older[-1]),r[0])
            for seq,_,_,note in sorted(older,key=rank,reverse=True):
                item=dict(seq=seq,**json.loads(note))
                size=length(item)+2
                if size+cost<=budget:
                    selected.append(item)
                    cost+=size
                if budget-cost<70:
                    break
            selected.sort(key=lambda i:i["seq"])
        status=dict(tokens=self.tokens,total=len(self.rows),recent=len(recent),older=len(older),
                    extracts=len(selected),budget=budget,used=cost,preview=selected)
        result=recent[::-1],selected,status
        self.cache[cache_key]=result
        return result


def preview(data):
    window=Window(data,data.get("tokens"))
    return window.pack(fixed=2900)[2]
