# ruff: noqa
"""Synthetic board data for lab 30, in the lab data format (see extract.py). Deterministic: `python3 generate_synthetic.py [seed] [out]`
(defaults: seed 30, synthetic.json beside this file). Pure standard library; no KB is read.

What it makes (stress shapes the real KB lacks): 5 product areas x 8 workflows = 40 workflows with ONE-WORD keys; a software area
`platform` whose interfaces serve steps of all five product areas; 6 "hot" steps each served by 10-14 interfaces; every workflow has
a step of 4-6 rows and 10 workflows have a 12-row step; 30-letter single words in some keys and sentences; a third layer
`constitution` with principles; decisions with options, answers, proposals; work, gaps and status extras. About 300 cards (top-level
entries) and about 1500 nodes."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 30
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).with_name("synthetic.json")
R = random.Random(SEED)
SYL = "ba be bi bo bu da de di do du ka ke ki ko ku la le li lo lu ma me mi mo mu na ne ni no nu ra re ri ro ru sa se si so su ta te ti to tu va ve vi vo".split()
USED = set()


def word(n=None):
    while True:
        w = "".join(R.choice(SYL) for _ in range(n or R.choice((2, 3, 3, 4))))
        if w not in USED:
            USED.add(w)
            return w


def long_word():  # exactly 30 letters, one word
    w = "".join(R.choice(SYL) for _ in range(15))
    USED.add(w)
    return w


def sentence(long=False):
    ws = [word() for _ in range(R.randint(4, 12))]
    if long:
        ws.insert(R.randrange(len(ws)), long_word())
    return ws[0].capitalize() + " " + " ".join(ws[1:]) + "."


NODES, EDGES, XE, X, SEEN = [], [], [], {}, set()
AREAS = ["product/lending", "product/billing", "product/catalog", "product/support", "product/reports"]
SW = "software/platform"


def node(addr, kind, area, parent=None, says=None, **kw):
    layer = "constitution" if area == "constitution" else area.split("/")[0]
    key = addr.rsplit("/", 1)[-1]
    n = {
        "id": addr,
        "kind": kind,
        "key": key,
        "says": says if says is not None else sentence(),
        "area": area,
        "layer": layer,
        "parent": parent,
        "top": parent is None,
        "result": None,
        "label": None,
        "when": None,
        "order": None,
        "reads": [],
        "nature": None,
        "fx": [],
        "form": None,
        "invoked": None,
        "atype": None,
        "of": None,
        "optional": None,
        "members": None,
    }
    n.update(kw)
    NODES.append(n)
    X[addr] = {"src": [], "proof": [], "agreed": R.random() < 0.7}
    return n


def edge(s, t, f, to=None):
    if (s, t, f) not in SEEN and s != t:
        SEEN.add((s, t, f))
        (to if to is not None else EDGES).append({"s": s, "t": t, "f": f})


def key(long_p=0.05):
    return long_word() if R.random() < long_p else word()


def top(area, kind, k=None, long_p=0.05, **kw):
    k = k or key(long_p)
    return node(f"{area}/{kind}/{k}", kind, area, says=sentence(len(k) == 30), **kw)


# ---------- constitution ----------
PRIN = [top("constitution", "principle", long_p=0.2)["id"] for _ in range(12)]
node("constitution/area/constitution", "area", "constitution", says="The principles.")

# ---------- product areas ----------
W = {}  # area -> dict of lists
STEPS_ALL, ROWS_ALL, HOT = [], [], []
for ai, area in enumerate(AREAS):
    A = W[area] = {k: [] for k in "goal cap actor entity enum rule quantity setting decision wf".split()}
    node(f"{area}/area/{area.split('/')[1]}", "area", area, says=f"The {area.split('/')[1]} area.")
    for _ in range(2):
        A["goal"].append(top(area, "goal")["id"])
    for _ in range(3):
        A["cap"].append(top(area, "capability")["id"])
    for nat in ("human", "human", "ai"):
        A["actor"].append(top(area, "actor", nature=nat)["id"])
    for _ in range(2):
        A["enum"].append(top(area, "enum", members=[word(4) for _ in range(R.randint(2, 5))])["id"])
    for _ in range(4):
        e = top(area, "entity")
        A["entity"].append(e["id"])
        for _ in range(R.randint(3, 8)):
            a = node(f"{e['id']}/attribute/{key(0.08)}", "attribute", area, e["id"])
            if R.random() < 0.25:
                a["of"] = R.choice(A["enum"])
            else:
                a["atype"] = R.choice(("text", "number", "flag", "date"))
            a["optional"] = R.random() < 0.3 or None
        sts = [node(f"{e['id']}/state/{word()}", "state", area, e["id"])["id"] for _ in range(3)]
        for i in range(2):
            t = node(f"{e['id']}/transition/{word()}", "transition", area, e["id"], says="")
            edge(t["id"], sts[i + 1], "to")
            edge(t["id"], sts[i], "from")
        e["_t"] = [x for x in sts]
    for _ in range(3):
        A["quantity"].append(top(area, "quantity")["id"])
    for q in A["quantity"][:2]:
        edge(top(area, "setting")["id"], q, "default")
    for _ in range(4):
        A["rule"].append(top(area, "rule", long_p=0.1)["id"])
    for r in A["rule"]:
        edge(r, R.choice(A["entity"] + A["quantity"]), "constrains")
        edge(r, R.choice(PRIN), "because", XE) if R.random() < 0.6 else None
    for _ in range(3):
        A["decision"].append(top(area, "decision")["id"])
    for g in A["goal"]:
        edge(g, R.choice(A["actor"]), "for")
    for c in A["cap"]:
        edge(c, R.choice(A["goal"]), "realizes")
        edge(c, R.choice(PRIN), "because", XE)
    ENT_ATTR = {e: [n["id"] for n in NODES if n["parent"] == e and n["kind"] == "attribute"] for e in A["entity"]}
    for wi in range(8):
        wf = top(area, "workflow", k=(long_word() if wi == 7 and ai % 2 == 0 else word(R.choice((2, 3)))))
        A["wf"].append(wf["id"])
        edge(wf["id"], A["cap"][wi % 3], "realizes")
        if wi == 0:
            edge(wf["id"], R.choice(A["quantity"]), "schedule")
        n_steps = R.randint(4, 6)
        steps = [node(f"{wf['id']}/step/{word()}", "step", area, wf["id"]) for _ in range(n_steps)]
        ends = [
            node(f"{wf['id']}/end/{word()}", "end", area, wf["id"], result=res)
            for res in ("success", "failure", "failure")[: R.randint(2, 3)]
        ]
        edge(wf["id"], steps[0]["id"], "start")
        wide = steps[1]["id"] if (ai * 8 + wi) % 4 == 0 else None  # 10 of 40 workflows get a 12-row step
        for si, st in enumerate(steps):
            STEPS_ALL.append(st["id"])
            edge(st["id"], R.choice(A["actor"]), "actor")
            nrows = 12 if st["id"] == wide else R.randint(2, 4)
            later = [s["id"] for s in steps[si + 1 :]] + [e["id"] for e in ends]
            for ri in range(nrows):
                kind = "timeout" if ri == nrows - 1 and nrows < 12 and R.random() < 0.3 else R.choice(("case", "choice"))
                rk = "timeout" if kind == "timeout" else word()
                row = node(
                    f"{st['id']}/{kind}/{rk}",
                    kind,
                    area,
                    st["id"],
                    says=rk,
                    order=ri,
                    label=sentence() if kind == "choice" else None,
                    when=sentence() if kind == "case" and R.random() < 0.6 else None,
                )
                ROWS_ALL.append(row["id"])
                edge(row["id"], R.choice(later), "then")
                if R.random() < 0.5:
                    e = R.choice(A["entity"])
                    do = R.choice(("create", "write", "delete", "tell", "transition"))
                    on = (
                        R.choice(A["actor"])
                        if do == "tell"
                        else (
                            R.choice([n["id"] for n in NODES if n["parent"] == e and n["kind"] == "transition"])
                            if do == "transition"
                            else (R.choice(ENT_ATTR[e]) if do == "write" and ENT_ATTR[e] else e)
                        )
                    )
                    row["fx"].append({"do": do, "on": on.rsplit("/", 1)[-1], "onid": on})
                    edge(row["id"], on, "on")
                if row["when"] and R.random() < 0.6:
                    row["reads"] = [R.choice(A["quantity"])]
                    edge(row["id"], row["reads"][0], "when")
            if R.random() < 0.15 and wi > 0 and A["wf"][:-1]:
                edge(st["id"], R.choice(A["wf"][:-1]), "calls")
        if wi < 6 and not wide:
            HOT.append(steps[R.randrange(n_steps)]["id"])
    for d in A["decision"]:
        opts = []
        for ok in ("yes", "no", "later")[: R.randint(2, 3)]:
            o = node(f"{d}/option/{ok}", "option", area, d, says=sentence(), label=sentence())
            opts.append(o["id"])
        X[d]["options"] = [
            {"key": o.rsplit("/", 1)[-1], "label": next(n["label"] for n in NODES if n["id"] == o), "sets": {}} for o in opts
        ]
        if R.random() < 0.75:
            edge(d, opts[0], "chose")
        else:
            X[d]["status"] = "open"
        if R.random() < 0.3:
            edge(d, R.choice(A["rule"]), "sets", XE)
        node(f"{d}/proposal", "proposal", area, d, says="proposal", key="proposal") if R.random() < 0.4 else None

# ---------- software: one area serving five product areas ----------
node(f"{SW}/area/platform", "area", SW, says="One platform that serves five product areas.")
deps = [top(SW, "dependency")["id"] for _ in range(8)]
decs = [top(SW, "decision")["id"] for _ in range(5)]
for d in decs:
    o = node(f"{d}/option/yes", "option", SW, d, says="Yes", label="Yes")
    edge(d, o["id"], "chose")
    X[d]["options"] = [{"key": "yes", "label": "Yes", "sets": {}}]
    edge(d, R.choice(deps), "sets", XE)
for dep in deps:
    edge(dep, R.choice(W[R.choice(AREAS)]["actor"]), "realizes")
steps_by_area = {a: [s for s in STEPS_ALL if s.startswith(a)] for a in AREAS}
ifaces = []
for i in range(80):
    a = AREAS[i % 5]
    it = top(
        SW,
        "interface",
        form=R.choice(("web", "cli", "api", "file")),
        long_p=0.06,
        invoked=(f"platform {word()} <{word()}>" if R.random() < 0.5 else None),
    )
    ifaces.append(it["id"])
    for s in R.sample(steps_by_area[a], R.randint(1, 3)):
        edge(it["id"], s, "serves")
    if R.random() < 0.4:
        edge(it["id"], R.choice(W[a]["entity"]), "shows")
    if R.random() < 0.3:
        edge(it["id"], R.choice(W[a]["actor"]), "allows")
HOT = R.sample(HOT, 6)
for hot in HOT:  # exactly 6 steps served by many cards
    for it in R.sample(ifaces, R.randint(10, 14)):
        edge(it, hot, "serves")
for it in R.sample(ifaces, 12):
    edge(it, R.choice([x for x in ifaces if x != it]), "includes")
for i in range(25):
    h = top(SW, "handler")
    for r in R.sample(ROWS_ALL, R.randint(1, 4)):
        edge(h["id"], r, "performs")
    edge(h["id"], R.choice(deps), "uses")
    if R.random() < 0.5:
        edge(h["id"], R.choice([r for a in AREAS for r in W[a]["rule"]]), "satisfies")

# ---------- extras ----------
for i, p in enumerate(PRIN):
    for n in NODES:
        if n["id"] == p:
            X[p]["agreed"] = True
for n in NODES:
    x = X[n["id"]]
    if n["kind"] in ("workflow", "rule", "interface", "handler", "capability") and R.random() < 0.3:
        x["work"] = ["unbuilt"]
    if n["kind"] in ("rule", "capability") and R.random() < 0.2:
        x.setdefault("gaps", []).append({"status": "unused", "text": "nothing satisfies it"})
    if n["kind"] not in ("decision",) and not x.get("status"):
        r = R.random()
        if r < 0.07:
            x["status"] = "changed"
        elif r < 0.2 and not x["agreed"]:
            x["status"] = "awaiting"
    if x.get("status") is None:
        x.pop("status", None)
    if n["kind"] == "decision" and "options" not in x:
        x["options"] = []

for n in NODES:  # `_t` helper never ships
    n.pop("_t", None)
xn = [n for n in NODES if n["kind"] == "principle"]
nodes = [n for n in NODES if n["kind"] != "principle"]
ids = {n["id"] for n in NODES}
edges = [e for e in EDGES if e["s"] in ids and e["t"] in ids]
areas = sorted({n["area"] for n in NODES if n["layer"] != "constitution"})
tops = [n for n in NODES if n["top"] and n["kind"] != "area"]
meta = {
    "seed": SEED,
    "cards": len(tops),
    "nodes": len(NODES),
    "edges": len(edges) + len(XE),
    "workflows": sum(n["kind"] == "workflow" for n in NODES),
    "steps": sum(n["kind"] == "step" for n in NODES),
    "rows_12": sum(1 for n in NODES if n["kind"] == "step" and sum(m["parent"] == n["id"] for m in NODES) == 12),
}
OUT.write_text(
    json.dumps({"D": {"nodes": nodes, "edges": edges, "areas": areas}, "XN": xn, "XE": XE, "X": X, "meta": meta}, separators=(",", ":"))
)
print(OUT, OUT.stat().st_size, "bytes", meta)
