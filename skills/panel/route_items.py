#!/usr/bin/env python3
"""Deterministic router for the panel: which roles judge which inventory items.

Rules come only from roles.json (types, aliases, match_text, always_on_at); this
script has no role names in it. Items no rule matches are listed as `unmatched`
for the cheap classifier; its choices come back through `log`, which appends
them to the routing log so the rules can grow.

  route_items.py route INVENTORY [--risk low|medium|high] [--roles roles.json] [--only ROLE,...]
  route_items.py log ROUTING_JSON CLASSIFIER_JSON      # merge classifier picks, append to the log
  route_items.py check [--roles roles.json]            # validate the registry
  route_items.py batches ROUTING_JSON ROLE             # the ids one role gets, in batches
  route_items.py grill-input MERGED_JSON OUTDIR        # the grilling round's input: OUTDIR/input-grill-N.json, keyed as the grill answer is

INVENTORY is a .jsonl file (one object per item, with `id` and one of `type`,
`cls`, `class`, `kind`) or a Markdown file whose table has an `id` column and a
type column (`type`, `kind of part`, `class` or `cls`). An optional `risk`
column or key gives an item its own risk level. Output is JSON on stdout.
"""

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import sys
from typing import Any

HERE = pathlib.Path(os.path.normpath(pathlib.Path(__file__).absolute())).parent
DEFAULT_ROLES = str(HERE / "roles.json")
TYPE_KEYS = ("type", "kind of part", "class", "cls")
JSONL_TYPE_KEYS = ("cls", "class", "kind of part", "kind", "type")  # in jsonl, `type` is often a field's data type
Json = dict[str, Any]  # pyrefly: ignore[explicit-any]  (open JSON: roles.json and the routing say the fields)
GRILL_FIELDS = ("lens", "move", "finding", "evidence", "risk", "impact", "confidence")


EXTERNAL_SKILL = re.compile(r"[a-z0-9][a-z0-9-]*:[a-z0-9][a-z0-9-]*")


def _out(text: str = "") -> None:
    sys.stdout.write(text + "\n")


def _abs(path: str) -> str:
    return os.path.normpath(pathlib.Path(path).absolute())


def _load(path: str) -> Json:
    with pathlib.Path(path).open(encoding="utf-8") as f:
        data: Json = json.load(f)
    return data


def load_roles(path: str) -> Json:
    return _load(path)


def norm(s: object) -> str:
    return re.sub(r"\s+", " ", str(s or "").strip().lower())


def _read_jsonl(path: str) -> list[Json]:
    items: list[Json] = []
    with pathlib.Path(path).open(encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            o = json.loads(line)
            t = next((o[k] for k in JSONL_TYPE_KEYS if isinstance(o.get(k), str) and o.get(k)), "")
            text = " ".join(str(o.get(k, "")) for k in ("name", "job", "part", "note"))
            items.append({"id": o.get("id"), "type": t, "text": text, "risk": o.get("risk")})
    return items


def _read_table(path: str) -> list[Json]:
    items: list[Json] = []
    header: list[str] | None = None
    with pathlib.Path(path).open(encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip("\n")
            if not line.startswith("|"):
                header = None if not line.strip() else header
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if header is None:
                low = [norm(c) for c in cells]
                if "id" in low and any(k in low for k in TYPE_KEYS):
                    header = low
                continue
            if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
                continue
            row = dict(zip(header, cells, strict=False))
            if not row.get("id"):
                continue
            t = next((row[k] for k in TYPE_KEYS if row.get(k)), "")
            text = " ".join(v for k, v in row.items() if k not in ("id", *TYPE_KEYS))
            items.append({"id": row["id"].strip("`"), "type": t, "text": text, "risk": row.get("risk") or None})
    return items


def read_inventory(path: str) -> list[Json]:
    folder = pathlib.Path(path)
    if folder.is_dir():
        candidates = sorted(p.name for p in folder.iterdir() if p.name.endswith((".md", ".jsonl")) and p.is_file())
        sys.exit(f"inventory path is a directory: {path}; inventory files inside: {', '.join(candidates) or '(none)'}; choose a file")
    items = _read_jsonl(path) if path.endswith(".jsonl") else _read_table(path)
    return checked_items(items, path)


def checked_items(items: list[Json], path: str) -> list[Json]:
    if not items:
        sys.exit(f"no items found in {path}: need a table with an id column and a type column")
    seen: set[str] = set()
    for it in items:
        if not isinstance(it["id"], str) or not it["id"].strip():
            sys.exit(f"invalid item id in {path}: {it['id']!r}")
        if it["id"] in seen:
            sys.exit(f"duplicate item id in {path}: {it['id']}")
        seen.add(it["id"])
        if not norm(it["type"]):
            sys.exit(f"{it['id']}: missing type in {path}")
    return items


def _picks(it: Json, t: str, item_risk: str, reg: Json, only: set[str] | None) -> tuple[list[Json], bool]:
    levels = reg["settings"]["risk_levels"]
    picks: list[Json] = []
    for r in reg["roles"]:
        why: list[str] = []
        if t in [norm(x) for x in r.get("types", [])]:
            why.append(f"type {t}")
        if r.get("match_text") and re.search(r["match_text"], it["text"], re.IGNORECASE):
            why.append("text matches " + r["name"] + " pattern")
        if r.get("always_on_at") and levels.index(item_risk) >= levels.index(r["always_on_at"]):
            why.append(f"always on at risk {r['always_on_at']}")
        if why:
            picks.append({"role": r["name"], "why": "; ".join(why)})
    typed = [p for p in picks if not p["why"].startswith("always on")]
    if only:
        picks = [p for p in picks if p["role"] in only]
    return picks, bool(typed)


def route(items: list[Json], reg: Json, risk: str, only: set[str] | None = None) -> Json:
    levels = reg["settings"]["risk_levels"]
    aliases = {norm(k): norm(v) for k, v in reg.get("aliases", {}).items()}
    roles = reg["roles"]  # rules run on the full registry; --only filters afterwards
    out: list[Json] = []
    unmatched: list[Json] = []
    for it in items:
        t = aliases.get(norm(it["type"]), norm(it["type"]))
        own_risk = norm(it.get("risk"))
        item_risk = max((risk, own_risk), key=levels.index) if own_risk in levels else risk
        picks, typed = _picks(it, t, item_risk, reg, only)
        rec = {"id": it["id"], "type": it["type"], "type_norm": t, "risk": item_risk, "roles": picks, "by": "rules"}
        if not typed:
            rec["by"] = "unmatched"
            unmatched.append({"id": it["id"], "type": it["type"], "text": it["text"][:300]})
        out.append(rec)
    per_role: dict[str, list[str]] = {}
    for rec in out:
        for p in rec["roles"]:
            per_role.setdefault(p["role"], []).append(rec["id"])
    return {
        "risk": risk,
        "items": out,
        "unmatched": unmatched,
        "per_role": {k: len(v) for k, v in per_role.items()},
        "role_names": [r["name"] for r in roles if not only or r["name"] in only],
        "only": sorted(only) if only else None,
    }


def cmd_route(a: argparse.Namespace) -> None:
    reg = load_roles(a.roles)
    levels = reg["settings"]["risk_levels"]
    risk = a.risk or reg["settings"]["default_risk"]
    if risk not in levels:
        sys.exit(f"risk must be one of {levels}")
    only = set(a.only.split(",")) if a.only else None
    res = route(read_inventory(a.inventory), reg, risk, only)
    res["inventory"] = _abs(a.inventory)
    res["registry"] = _abs(a.roles)
    _out(json.dumps(res, indent=1))


def _classify(res: Json, picks: Json, names: set[str], now: str) -> tuple[list[str], list[str], list[str]]:
    """Fold the classifier picks into the unmatched records; return (log lines, problems, picks `--only` dropped)."""
    only = set(res.get("only") or [])
    bad: list[str] = []
    lines: list[str] = []
    dropped: list[str] = []
    for rec in res["items"]:
        if rec["by"] != "unmatched":
            continue
        p = picks.get(rec["id"])
        if not p:
            bad.append(f"{rec['id']}: no classifier pick")
            continue
        if not isinstance(p.get("roles"), list) or not p["roles"]:
            bad.append(f"{rec['id']}: classifier roles must be a nonempty list")
            continue
        unknown = [r for r in p["roles"] if r not in names]
        if unknown:
            bad.append(f"{rec['id']}: unknown roles {unknown}")
            continue
        entry = {
            "at": now,
            "inventory": res.get("inventory"),
            "id": rec["id"],
            "type": rec["type"],
            "roles": p["roles"],
            "why": p.get("why", ""),
        }
        lines.append(json.dumps(entry))
        have = {x["role"] for x in rec["roles"]}
        dropped += [f"{rec['id']}/{r}" for r in p["roles"] if only and r not in only]
        rec["roles"] += [
            {"role": r, "why": "classifier: " + p.get("why", "")} for r in p["roles"] if r not in have and (not only or r in only)
        ]
        rec["by"] = "classifier"
    return lines, bad, dropped


def cmd_log(a: argparse.Namespace) -> None:
    """CLASSIFIER_JSON: {"ID": {"roles": [...], "why": "..."}, ...} from the cheap classifier."""
    res = _load(a.routing)
    reg = load_roles(res.get("registry") or a.roles)
    names = {r["name"] for r in reg["roles"]}
    picks = _load(a.classifier)
    shown = os.path.expanduser(os.environ.get("PANEL_ROUTING_LOG") or reg["settings"]["routing_log"])  # noqa: PTH111  the reported path keeps the caller's spelling ("./log"), which Path drops
    path = pathlib.Path(shown)
    now = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
    lines, bad, dropped = _classify(res, picks, names, now)
    if bad:
        sys.exit("refused, nothing written: " + "; ".join(bad))
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("a", encoding="utf-8") as log:
        log.writelines(line + "\n" for line in lines)
    unmatched: list[Json] = []
    res["unmatched"] = unmatched
    per_role: dict[str, int] = {}
    for rec in res["items"]:
        for x in rec["roles"]:
            per_role[x["role"]] = per_role.get(x["role"], 0) + 1
    res["per_role"] = per_role
    with pathlib.Path(a.routing).open("w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    note = f"; dropped by --only: {', '.join(dropped)} (list them under Not checked)" if dropped else ""
    _out(f"merged {len(lines)} classifier routings into {a.routing}; logged to {shown}{note}")


def _check_external(r: Json, errs: list[str], externals: list[str]) -> None:
    """An external role names a skill another plugin ships (`plugin:skill`); it is reported, not looked for on disk."""
    n, skill = r.get("name"), str(r.get("skill") or "")
    if EXTERNAL_SKILL.fullmatch(skill):
        externals.append(f"{n}: {skill}")
    else:
        errs.append(f"{n}: external skill {skill!r} is not a plugin-qualified name (plugin:skill)")


def _check_role(r: Json, levels: list[str], seen: set[object], errs: list[str], externals: list[str]) -> None:
    n = r.get("name")
    if not n or n in seen:
        errs.append(f"role name missing or repeated: {n}")
    seen.add(n)
    errs.extend(f"{n}: missing {k}" for k in ("judges", "types", "model", "effort", "moves") if not r.get(k))
    if r.get("external") is True:
        _check_external(r, errs, externals)
    elif r.get("skill"):
        p = HERE / ".." / r["skill"] / "SKILL.md"
        if not p.exists():
            errs.append(f"{n}: skill {r['skill']} has no SKILL.md at {os.path.normpath(p)}")
    elif not r.get("prompt"):
        errs.append(f"{n}: neither skill nor prompt")
    if r.get("always_on_at") and r["always_on_at"] not in levels:
        errs.append(f"{n}: always_on_at {r['always_on_at']} not in {levels}")
    for m, d in (r.get("moves") or {}).items():
        if d not in ("stay", "change", "open"):
            errs.append(f"{n}: move {m} has direction {d}")
    if r.get("match_text"):
        try:
            re.compile(r["match_text"])
        except re.error as e:
            errs.append(f"{n}: match_text does not compile: {e}")


def cmd_check(a: argparse.Namespace) -> None:
    reg = load_roles(a.roles)
    errs: list[str] = []
    levels = reg.get("settings", {}).get("risk_levels", [])
    seen: set[object] = set()
    externals: list[str] = []
    for r in reg.get("roles", []):
        _check_role(r, levels, seen, errs, externals)
    _out(json.dumps({"roles": len(seen), "external": externals, "errors": errs}, indent=1))
    sys.exit(1 if errs else 0)


def cmd_batches(a: argparse.Namespace) -> None:
    res = _load(a.routing)
    reg = load_roles(res.get("registry") or a.roles)
    ids = [rec["id"] for rec in res["items"] if any(x["role"] == a.role for x in rec["roles"])]
    size = reg["settings"]["batch_size"]
    _out(json.dumps([ids[i : i + size] for i in range(0, len(ids), size)]))


def _recorded_batch_size(merged: Json, fallback: str) -> int:
    """Batch size of the registry the routing recorded, else of `fallback`; an unreadable recorded path refuses, writing nothing."""
    path = merged.get("routing")
    try:
        recorded = _load(path).get("registry") if path else None
        path = recorded or fallback
        size: int = load_roles(path)["settings"]["batch_size"]
    except (OSError, ValueError, KeyError, TypeError) as err:
        sys.exit(
            f"refused, nothing written: cannot use {path} ({err.__class__.__name__}: {err}); rerun the merge, or restore the recorded file"
        )
    return size


def cmd_grill_input(a: argparse.Namespace) -> None:
    """Write MERGED's rows, keyed by inventory id or a new row's full `new: ...` id, as OUTDIR/input-grill-N.json (batch_size ids each)."""
    merged = _load(a.merged)
    size = _recorded_batch_size(merged, a.roles)
    held = sorted(pathlib.Path(a.outdir).glob("input-grill-*.json"))
    if held:
        sys.exit(f"refused, nothing written: {held[0]} already holds a grilling input; a run uses a folder of its own")
    keyed: Json = {}
    for it in merged["items"]:
        for r in it["rows"] + it.get("new", []):
            key = r["item"] if it["id"] == "_new" else it["id"]
            keyed.setdefault(key, []).append({k: v for k, v in r.items() if k in GRILL_FIELDS})
    keys = list(keyed)
    paths = []
    for n, i in enumerate(range(0, len(keys), size), 1):
        path = pathlib.Path(a.outdir) / f"input-grill-{n}.json"
        try:
            with path.open("x", encoding="utf-8") as f:  # exclusive: a file another run created is never overwritten
                json.dump({k: keyed[k] for k in keys[i : i + size]}, f, indent=1)
        except FileExistsError:
            sys.exit(f"refused: {path} already exists; a run uses a folder of its own (earlier files of this call stay: remove them)")
        paths.append(str(path))
    _out(json.dumps(paths))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--roles", default=DEFAULT_ROLES)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("route")
    r.add_argument("inventory")
    r.add_argument("--risk")
    r.add_argument("--only")
    r.add_argument("--roles", default=DEFAULT_ROLES)
    lg = sub.add_parser("log")
    lg.add_argument("routing")
    lg.add_argument("classifier")
    lg.add_argument("--roles", default=DEFAULT_ROLES)
    c = sub.add_parser("check")
    c.add_argument("--roles", default=DEFAULT_ROLES)
    gi = sub.add_parser("grill-input")
    gi.add_argument("merged")
    gi.add_argument("outdir")
    gi.add_argument("--roles", default=DEFAULT_ROLES)
    b = sub.add_parser("batches")
    b.add_argument("routing")
    b.add_argument("role")
    b.add_argument("--roles", default=DEFAULT_ROLES)
    a = ap.parse_args()
    {"route": cmd_route, "log": cmd_log, "check": cmd_check, "batches": cmd_batches, "grill-input": cmd_grill_input}[a.cmd](a)


if __name__ == "__main__":
    main()
