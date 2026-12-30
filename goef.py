"""GOEF 0.1. Offline laboratory, Python 3.10+."""
import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEED = ROOT / "seed"



def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(folder, name):
    return json.loads((folder / (name + ".json")).read_text(encoding="utf8"))


def manifest(folder):
    return {f.name: digest(f.read_bytes()) for f in folder.iterdir()
            if f.name != "manifest.json" and f.is_file()}


def order(nodes):
    pending = {n["id"]: set(n["depends"]) for n in nodes}
    if len(pending) != len(nodes):
        raise ValueError("duplicate node")
    result = []
    while pending:
        ready = sorted(k for k, deps in pending.items() if deps.issubset(result))
        if not ready:
            raise ValueError("cycle or missing dependency")
        for key in ready:
            result.append(key)
            del pending[key]
    return result


def verify(folder):
    if manifest(folder) != read(folder, "manifest"):
        raise ValueError("integrity mismatch")
    for name in ("EVOLUTION_GOALS", "TASK_GRAPH"):
        order(read(folder, name)["nodes"])
    previous = None
    for line in (folder / "EVOLUTION_LEDGER.jsonl").read_text(encoding="utf8").splitlines():
        event = json.loads(line)
        if event["previous"] != previous:
            raise ValueError("broken chain")
        previous = digest(line.encode())
    if folder != SEED:
        verify(SEED)
        if read(folder, 'GOEF_STATE')['seed'] != digest((SEED/'manifest.json').read_bytes()):
            raise ValueError('seed mismatch')
        if set(manifest(folder)) != set(manifest(SEED)):
            raise ValueError('snapshot incomplete')
        if not previous or previous != read(folder, "GOEF_STATE")["head"]:
            raise ValueError("missing or truncated ledger")
        for name in ("GENOME", "EPIGENOME", "TASK_GRAPH", "PLUGIN_GRAPH", "IMMUNE_SYSTEM"):
            if read(folder, name) != read(SEED, name):
                raise ValueError("protected state changed")


class ChatAdapter:
    """Transport injected by the host. No HTTP client in this release."""
    def __init__(self, model, transport):
        self.model, self.transport = model, transport

    def generate(self, prompt):
        key = os.environ.get("GOEF_API_KEY", "").strip()
        if not key:
            raise ValueError("GOEF_API_KEY missing")
        reply = self.transport(headers={"Authorization": "Bearer " + key},
                               body={"model": self.model,
                                     "messages": [{"role": "user", "content": prompt}]})
        text = reply["choices"][0]["message"]["content"]
        if not isinstance(text, str):
            raise ValueError("invalid reply")
        return text


def recall(memory, tag):
    return [n["id"] for n in memory["nodes"] if tag in n["tags"]]


def cases():
    # An override in this toy grammar is indicated by FINAL.
    for a, b in (("A", "B"), ("B", "A")):
        yield [a], a
        yield [a, a], a
        yield ["?", a], a
        yield [a, b], None
        yield [a, b, a], None
        yield [a, "FINAL", b], b
        yield [a, "FINAL", a], a
        yield [a, b, "FINAL", a], a
    yield [], None
    yield ["?"], None


def predict(tokens, strict):
    labels = [x for x in tokens if x in ("A", "B")]
    if not labels or (strict and len(set(labels)) > 1):
        return None
    return labels[0]


def check_stop():
    if (ROOT / "STOP").exists():
        raise InterruptedError("STOP")


def assess(rows):
    if not rows:
        raise ValueError("empty trial")
    result = {"n": len(rows), "api_calls": 0,
              "tokens_scanned_per_arm": sum(len(r["input"]) for r in rows)}
    for arm in ("baseline", "candidate"):
        result[arm] = sum(r[arm] == r["expected"] for r in rows) / len(rows)
        result[arm + "_false_accepts"] = sum(
            r[arm] is not None and r[arm] != r["expected"] for r in rows)
    result["regressions"] = sum(r["baseline"] == r["expected"] != r["candidate"]
                                for r in rows)
    result["delta"] = result["candidate"] - result["baseline"]
    result["passed"] = result["delta"] >= .10 and result["regressions"] == 0
    return result


def propose(graph, skill, metrics):
    if skill != "unique_label" or any(n["id"] == skill for n in graph["nodes"]):
        raise ValueError("unsupported or duplicate proposal")
    graph["nodes"].append(dict(id=skill, version=1, enabled=False, status="PROPOSED",
                               quarantine=True, passed=metrics["passed"],
                               reason="reduce conflicting labels", evidence="E001"))
    graph["edges"].append(dict(source=skill, target="extract", type="depends"))


def run(out):
    check_stop()
    verify(SEED)
    memory = read(SEED, "MEMORY_GRAPH")
    graph = read(SEED, "SKILL_GRAPH")
    state = read(SEED, "GOEF_STATE")
    timestamp = datetime.now(timezone.utc).isoformat()
    events = []

    def record(stage, data):
        check_stop()
        previous = digest(events[-1].encode()) if events else None
        events.append(encode(dict(stage=stage, data=data, date=timestamp, previous=previous)))

    dataset = list(cases())
    record("observe", {"cases": len(dataset), "task": "label"})
    hits = recall(memory, "label")
    record("recall", hits)
    record("gap", {"missing": ["unique_label"] if hits else []})
    record("perspectives", ["logic: consistency", "cybernetics: abstention"])
    record("alternatives", ["majority", "unique_label", "parse FINAL"])
    record("hypothesis", "unique_label gains >=10 percentage points without regression")
    record("design", {"paired": True, "oracle": "E001", "max_cases": 20})
    rows = []
    for tokens, expected in dataset:
        check_stop()
        if len(rows) >= 20:
            raise ValueError("budget")
        rows.append(dict(input=tokens, expected=expected, baseline=predict(tokens, False),
                         candidate=predict(tokens, True)))
    metrics = assess(rows)
    record("validate", metrics)
    record("critique", [r for r in rows if r["candidate"] != r["expected"]])
    propose(graph, "unique_label", metrics)
    record("proposal", graph["nodes"][-1])
    record("approval", "quarantined, human review required")
    for key, kind, value in [("E001", "experiment", metrics)] + [
            (f"case{i}", "counterexample", r) for i, r in enumerate(rows)
            if r["candidate"] != r["expected"]]:
        memory["nodes"].append(dict(id=key, type=kind, text=encode(value), tags=["label"],
                                    date=timestamp, reliability=1, version=1, source="E001 fixture"))
        memory["edges"].append(dict(source=key, target="ambiguity" if key == "E001" else "E001",
                                    type="semantic" if key == "E001" else "contradicts"))
    record("consolidate", recall(memory, "label"))
    state.update(head=digest(events[-1].encode()), seed=digest((SEED/"manifest.json").read_bytes()))
    changes = dict(MEMORY_GRAPH=memory, SKILL_GRAPH=graph, GOEF_STATE=state,
                   EVOLUTION_METRICS=dict(version=1, **metrics))
    out.mkdir(exist_ok=False)
    for f in SEED.glob("*.json"):
        check_stop()
        if f.stem != "manifest":
            (out/f.name).write_bytes((encode(changes.get(f.stem, read(SEED, f.stem)))+"\n").encode())
    (out/"EXPERIMENTS.jsonl").write_bytes((encode(dict(id="E001", rows=rows, metrics=metrics,
                                                       date=timestamp))+"\n").encode())
    (out/"EVOLUTION_LEDGER.jsonl").write_bytes(("\n".join(events)+"\n").encode())
    check_stop()
    (out/"manifest.json").write_bytes(encode(manifest(out)).encode())
    verify(out)
    return metrics


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("command", choices=["run", "verify"])
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    if args.command == "run":
        print(encode(run(args.folder)))
    else:
        verify(args.folder.resolve())
        print("OK")
