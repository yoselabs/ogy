# ruff: noqa
"""Lab 30 data: a knowledge base in the lab data format that labs 29C/29D embed (`const D`, `XN`, `XE`, `X`).

Run (from the repo root; reads a KB folder, never writes to it):
    uv run python -I docs/design/board/labs/lab30/data/extract.py docs/kb ogy.json
    uv run python -I docs/design/board/labs/lab30/data/extract.py tests/fixtures/tool-library/docs/kb tool.json
    ... add `--js DIR` to also write DIR/data.js (`const D=...`) and DIR/extras.js (`const XN=..,XE=..,X=..;`) for a lab build.

Source of every fact: `ogy.inspect.inspect` (entries, parts, relations: docs/board-data.md) and `ogy.web.standing.standing`
(the computed work rows and decision states behind /api/standing). Nothing is read from YAML by hand.
Output JSON: {"D": {nodes, edges, areas}, "XN": [principle nodes], "XE": [because/sets edges], "X": {address: extras}, "meta": {...}}.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from ogy.inspect import inspect
from ogy.ontology import packaged
from ogy.snapshot import build
from ogy.target import Target
from ogy.web.standing import standing

ABSENT = "\x00ogy"
EDGE_SKIP = {"of", "because"}  # `of` is a node field; `because` goes to XE (like lab 29C)
NODE_KEYS = ("result", "label", "when", "order", "nature", "form", "invoked", "atype", "of", "optional", "members")
X_FIELDS = ("is", "unit", "name", "pin", "why", "context", "invoked_as", "question")


def absent(v):
    return isinstance(v, dict) and ABSENT in v


def val(v, default=None):
    return default if absent(v) or v is None else v


def node_of(rec):
    f = rec["fields"]
    layer = val(rec.get("layer"))
    area = val(rec.get("area"))
    where = f"{layer}/{area}" if layer in ("product", "software") and area else "constitution"
    key = val(rec.get("key"), "") or rec["kind"]  # a keyless part (proposal, timeout) is named by its kind
    says = val(rec.get("sentence"))
    if not isinstance(says, str):
        says = f.get("label") if isinstance(f.get("label"), str) else key
    parent = val(rec.get("parent"))
    when = f.get("when")
    fx = []
    for e in f.get("effects") or []:
        on = e.get("on", "")
        item = {"do": e.get("do"), "on": on.rsplit("/", 1)[-1], "onid": on}
        if isinstance(e.get("set"), dict):
            item["set"] = e["set"]
        fx.append(item)
    n = {
        "id": rec["address"],
        "kind": rec["kind"],
        "key": key,
        "says": says,
        "area": where,
        "layer": layer if layer in ("product", "software") else "constitution",
        "parent": parent,
        "top": parent is None,
        "result": f.get("result"),
        "label": f.get("label"),
        "when": when.get("text") if isinstance(when, dict) else when,
        "order": f.get("order"),
        "reads": list(when.get("reads", [])) if isinstance(when, dict) else [],
        "nature": f.get("nature"),
        "fx": fx,
        "form": f.get("form"),
        "invoked": f.get("invoked_as"),
        "atype": f.get("type"),
        "of": f.get("of"),
        "optional": f.get("optional"),
        "members": f.get("members"),
    }
    return n


def extras_of(rec, opts, proposals):
    f = rec["fields"]
    x = {k: f[k] for k in X_FIELDS if k in f}
    x["src"] = f.get("src", [])
    x["proof"] = f.get("proof", [])
    x["agreed"] = "agreed" in f
    if isinstance(f.get("agreed"), dict):
        x["agreed_at"] = str(f["agreed"].get("at", ""))[:10]
    if "because" in f:
        x["because"] = f["because"]
    if rec["kind"] == "decision":
        x["options"] = opts.get(rec["address"], [])
        if rec["address"] in proposals:
            x["proposal"] = proposals[rec["address"]]
        x["answers"] = f.get("answers", [])
    return x


def lab_data(doc, st=None):
    recs = [r for r in doc["entries"] if isinstance(r["address"], str)]
    opts, proposals = {}, {}
    for r in recs:
        if r["kind"] == "option" and isinstance(val(r.get("parent")), str):
            f = r["fields"]
            opts.setdefault(r["parent"], []).append(
                {
                    "key": r["key"],
                    "label": f.get("label", r["key"]),
                    "sets": {
                        t: (v if isinstance(v, dict) else {} if v is None else {"value": v}) for t, v in (f.get("sets") or {}).items()
                    },
                }
            )
        if r["kind"] == "proposal" and isinstance(val(r.get("parent")), str):
            proposals[r["parent"]] = r["fields"]
    nodes, xn, X = [], [], {}
    for r in recs:
        n = node_of(r)
        (xn if r["kind"] == "principle" else nodes).append(n)
        X[r["address"]] = extras_of(r, opts, proposals)
    ids = {r["address"] for r in recs}
    edges, xe, seen = [], [], set()
    for rel in doc["relations"]:
        t = rel["target"]
        if not isinstance(t, str) or t not in ids or rel["field"] in ("of",):
            continue
        s = rel["owner"]
        e = {"s": s, "t": t, "f": rel["field"]}
        k = (s, t, rel["field"])
        if k in seen:
            continue
        seen.add(k)
        (xe if rel["field"] == "because" else edges).append(e)
    for r in recs:  # option.sets: the decision sets these entries
        if r["kind"] in ("option", "proposal"):
            for t in r["fields"].get("sets") or {}:
                k = (r["parent"], t, "sets")
                if t in ids and k not in seen:
                    seen.add(k)
                    xe.append({"s": r["parent"], "t": t, "f": "sets"})
    if st:
        for w in st["work"]:
            if w["address"] not in X:
                continue
            if w["cause"] in ("unbuilt", "changed", "unused"):  # lab 29C's reading: these three are "work"
                X[w["address"]].setdefault("work", []).append(w["cause"])
            if w["text"] and w["cause"] != "unbuilt":  # a cause with its own sentence (unused, no-workflow, unrealized) is a gap
                X[w["address"]].setdefault("gaps", []).append({"status": w["cause"], "text": w["text"]})
        for a, e in st["entries"].items():
            if a in X:
                if e["changed"]:
                    X[a]["status"] = "changed"
                elif e["source"] == "ai":
                    X[a]["status"] = "awaiting"
        for a, d in st["decisions"].items():
            if a in X and d["status"] == "waiting":
                X[a]["status"] = "open"
            elif a in X and d["delegated"]:
                X[a]["status"] = "delegated"
    areas = sorted({n["area"] for n in nodes if n["kind"] == "area"} | {n["area"] for n in nodes if n["layer"] != "constitution"})
    meta = {"entries": len(recs), "nodes": len(nodes) + len(xn), "edges": len(edges) + len(xe), "areas": len(areas)}
    return {"D": {"nodes": nodes, "edges": edges, "areas": areas}, "XN": xn, "XE": xe, "X": X, "meta": meta}


def from_snapshot(folder):
    """The same shape as `standing`, read from `ogy work` and `ogy review --all` text (what lab 29C did for the fixture)."""
    work, entries, decisions = [], {}, {}
    for m in re.finditer(r"^([a-z-]+): (\S+)(?: \(now[^)]*\))?(?: (.+))?$", (folder / "work.txt").read_text(), re.M):
        if m[1] != "by":
            work.append({"address": m[2], "cause": m[1], "text": m[3] or ""})
    for m in re.finditer(r"^\d+\. (changed|yes)\s+(\S+)", (folder / "review.txt").read_text(), re.M):
        entries[m[2]] = {"source": "ai" if m[1] == "yes" else "owner", "changed": m[1] == "changed"}
    for m in re.finditer(r"^Q\d+\. (question|delegated)\s+(\S+)", (folder / "review.txt").read_text(), re.M):
        decisions[m[2]] = {"status": "waiting" if m[1] == "question" else "answered", "delegated": m[1] == "delegated"}
    return {"work": work, "entries": entries, "decisions": decisions}


def write_js(data, folder):
    folder = Path(folder)
    (folder / "data.js").write_text("const D=" + json.dumps(data["D"]) + ";\n")
    (folder / "extras.js").write_text(
        "const XN=" + json.dumps(data["XN"]) + ",XE=" + json.dumps(data["XE"]) + ",X=" + json.dumps(data["X"]) + ";\n"
    )


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    kb, out = Path(args[0]), Path(args[1])
    files = {p.relative_to(kb).as_posix(): p.read_text() for p in sorted(kb.rglob("*.yml"))}
    doc = inspect(build(packaged(), files))
    try:
        st = standing(Target(kb.parents[1]), {})
    except Exception as err:  # noqa: BLE001  the tool library fixture has no land branch: use 29D's saved ogy outputs
        print("standing unavailable (", err, ") ; using lab29d/src/snapshot work.txt and review.txt")
        st = from_snapshot(Path(__file__).parents[2] / "lab29d/src/snapshot")
    data = lab_data(json.loads(json.dumps(doc, default=str)), st)
    out.write_text(json.dumps(data, separators=(",", ":")))
    print(out, out.stat().st_size, "bytes", data["meta"])
    if "--js" in argv:
        write_js(data, argv[argv.index("--js") + 1])


if __name__ == "__main__":
    main(sys.argv[1:])
