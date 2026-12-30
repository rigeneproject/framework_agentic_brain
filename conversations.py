"""Persist the association between validated GOEF sessions and Studio chats."""
import json
from contextlib import closing
import brain as b
import goef as g


def connect():
    db = b.connect()
    db.execute("""CREATE TABLE IF NOT EXISTS chats(
        seq INTEGER PRIMARY KEY, provider TEXT, model TEXT, thread TEXT,
        session TEXT UNIQUE, title TEXT, actions INTEGER)""")
    db.execute("CREATE INDEX IF NOT EXISTS chats_profile ON chats(provider,model,thread,seq)")
    db.execute("CREATE TABLE IF NOT EXISTS saved(ticket TEXT PRIMARY KEY, digest TEXT)")
    return db


def commit(data):
    import workspace
    with closing(connect()) as db, db:
        result = workspace.get(data).commit(data["ticket"])
        db.execute("INSERT INTO saved VALUES (?,?)",(data["ticket"],result["digest"]))
        return result


def profile(data):
    return b.string(data["provider"], 60), b.string(data["model"], 150)


def identity(data):
    return *profile(data), b.string(data["thread"], 80)


def threads(data):
    with closing(connect()) as db:
        rows = db.execute("""SELECT thread,min(seq),count(*),sum(actions),max(seq)
             FROM chats WHERE provider=? AND model=? GROUP BY thread ORDER BY max(seq) DESC""", profile(data))
        return [dict(id=t,title=db.execute("SELECT title FROM chats WHERE seq=?",(first,)).fetchone()[0],
                     turns=n,actions=a) for t,first,n,a,_ in rows]


def record(data, reply):
    with closing(connect()) as db, db:
        db.execute("INSERT INTO chats(provider,model,thread,session,title,actions) VALUES(?,?,?,?,?,?)",
                   (*identity(data),reply["id"],data["task"][:60],len(reply["receipts"])))


def recent(data, page=False):
    items = []
    with closing(connect()) as db:
        rows = db.execute("""SELECT seq,state FROM chats JOIN sessions ON session=id
             WHERE provider=? AND model=? AND thread=? AND seq<? ORDER BY seq DESC""",
             (*identity(data),int(data["before"]) if page and data.get("before") else 2**63-1))
        budget = 4800 if data["provider"] == "Ollama" else 24000
        for seq, raw in rows:
            state = json.loads(raw)
            if page:
                for r in state["receipts"]:
                    if r["tool"] == "write_file":
                        found = db.execute("SELECT digest FROM saved WHERE ticket=?",
                                           (r["result"]["ticket"],)).fetchone()
                        if found:
                            r["result"].update(status="SAVED",digest=found[0])
                items.append(dict(seq=seq,user=state["task"],reply=b.view(state)))
                if len(items) == 30:
                    break
            else:
                turn = dict(user=state["task"],answer=state["answer"])
                cost = len(g.encode(turn))
                if cost > budget:
                    if not items:
                        items.append(dict(user=turn["user"][:budget//3],answer=turn["answer"][:budget//2]))
                    break
                items.append(turn)
                budget -= cost
    return items[::-1]
