#!/usr/bin/env python3
"""Validate lens outputs, merge them by inventory id, apply the grilling round.

merge_panel.py validate ROUTING_JSON LENS_FILE [--ids ID,...]
    Parse the panel block in LENS_FILE; check ids against the routing, one row
    per id, moves from the role's closed set (roles.json). Exit 1 with the
    errors, which the runner hands back to the lens for its one rerun.
merge_panel.py merge ROUTING_JSON LENS_FILE... > merged.json
    Join every lens's rows on the item id. Each row gets the move's direction
    (stay, change, open) from roles.json; each item gets its agreement:
    agree-stay, agree-change, split, open, or single.
merge_panel.py grill MERGED_JSON GRILL_FILE... > grilled.json
    Fold in the grilling round: GRILL_FILE is JSON {"ID": {"LENS": {"verdict":
    "holds|weakened|falls", "why": "...", "evidence": "...",
    "confidence": "high|medium|low"}}}. A fallen row leaves the agreement and
    is kept under `fallen` with the reason.
merge_panel.py render MERGED_JSON > merged.md
merge_panel.py check-report GRILLED_JSON PANEL_REPORT_MD
    The synthesis check as code, a parse-and-compare: the report is parsed into rows, cells and (lens, move) positions, the expected
    structure is derived from grilled.json, and every difference is an error (a split not in Decisions, a lens with another move than
    its own, a new row without its own verdict, a count not stated or not equal, a row or cell that does not parse). Free prose is
    not parsed and not judged. Exit 1 with the errors.
"""

import importlib.util
import json
import os
import pathlib
import re
import sys
from typing import Any

HERE = pathlib.Path(os.path.normpath(pathlib.Path(__file__).absolute())).parent
COLS = ["rank", "item", "finding", "move", "evidence", "risk", "impact", "confidence"]
PLACEHOLDERS = ("", "-", "—", "...", "…", "tbd", "todo", "none", "n/a", "placeholder")
NOT_INVENTORY = (
    "item `{item}` is not an inventory id; a finding about something the inventory lacks goes in a row "
    "`| new | new: <short name> | ...`, after the ranked rows"
)
LEVELS = ("high", "medium", "low")
Json = dict[str, Any]  # pyrefly: ignore[explicit-any]  (open JSON: roles.json and the lens rows say the fields)
Row = Json


def _out(text: str = "") -> None:
    sys.stdout.write(text + "\n")


def _load(path: str) -> Json:
    with pathlib.Path(path).open(encoding="utf-8") as f:
        data: Json = json.load(f)
    return data


def _abs(path: str) -> str:
    return os.path.normpath(pathlib.Path(path).absolute())


def roles(routing: Json | None = None) -> Json:
    registry = (routing or {}).get("registry") or str(HERE / "roles.json")
    return {r["name"]: r for r in _load(registry)["roles"]}


def _parse_rows(block: str, errs: list[str]) -> tuple[list[Row], list[str] | None]:
    rows: list[Row] = []
    header: list[str] | None = None
    for line in block.splitlines():
        if not line.startswith("|"):
            if header and line.strip() and not line.startswith(("Lens:", "Inventory:", "Coverage:")) and rows:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            if [c.lower() for c in cells] == COLS:
                header = cells
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c):
            continue
        if len(cells) != len(COLS):
            # a cell with an unescaped pipe: keep the outer columns, join the middle into finding
            if len(cells) > len(COLS):
                cells = [*cells[:2], " | ".join(cells[2 : len(cells) - 5]), *cells[-5:]]
            else:
                errs.append(f"row with {len(cells)} cells, need 8 (a `|` inside a cell splits it: rephrase it): {line[:80]}")
                continue
        rows.append(dict(zip(COLS, cells, strict=False)))
    return rows, header


def parse_block(path: str) -> tuple[str | None, list[Row], list[str], tuple[int, int] | None]:
    text = pathlib.Path(path).read_text(encoding="utf-8")
    m = list(re.finditer(r"^Lens:\s*(.+)$", text, re.MULTILINE))
    if not m:
        return None, [], ["no `Lens:` line: the panel block is missing"], None
    block = text[m[-1].start() :]
    lens = m[-1].group(1).strip().strip("`")
    errs: list[str] = []
    cov = re.search(r"^Coverage:\s*examined\s+(\d+)\s+of\s+(\d+)", block, re.MULTILINE)
    if not cov:
        errs.append("no `Coverage: examined N of M` line")
    rows, header = _parse_rows(block, errs)
    if header is None:
        errs.append("no table header `| rank | item | finding | move | evidence | risk | impact | confidence |`")
    return lens, rows, errs, (int(cov.group(1)), int(cov.group(2))) if cov else None


def _check_cells(r: Row, lens: str, moves: dict[str, str], errs: list[str]) -> None:
    for cell in ("finding", "evidence"):
        value = r[cell].strip().strip("`").strip()
        if value.lower() in PLACEHOLDERS or re.fullmatch(r"<[^>]*>", value):
            errs.append(f"{r['item']}: {cell} is empty or a placeholder")
    mv = r["move"].strip("`")
    base = re.sub(r"\(\s*[A-Z]+#?\d*\s*\)", "(X#)", mv)
    if mv not in moves and not any(re.sub(r"\([^)]*\)", "(X#)", k) == base for k in moves):
        errs.append(f"{r['item']}: move `{mv}` is not in {lens}'s closed set {sorted(moves)}")
    if r["impact"] not in LEVELS:
        errs.append(f"{r['item']}: impact `{r['impact']}`")
    if r["confidence"] not in LEVELS:
        errs.append(f"{r['item']}: confidence `{r['confidence']}`")


def _check_ids(rows: list[Row], lens: str, moves: dict[str, str], errs: list[str], *, allowed: set[str], want: set[str]) -> dict[str, int]:
    seen: dict[str, int] = {}
    new_seen: set[str] = set()
    for r in rows:
        r["item"] = r["item"].strip("`")
        _check_cells(r, lens, moves, errs)
        if r["item"].startswith("new:"):
            if r["item"] in new_seen:
                errs.append(f"more than one row for {r['item']}: one row per id")
            new_seen.add(r["item"])
            if r["rank"] != "new":
                errs.append(f"{r['item']}: rank must be `new`")
            continue
        if new_seen:
            errs.append(f"{r['item']}: ranked rows must precede new rows")
        if r["item"] not in allowed:
            errs.append(NOT_INVENTORY.format(item=r["item"]))
        elif r["item"] not in want:
            errs.append(f"item `{r['item']}` is outside {lens}'s routed scope for this batch")
        seen[r["item"]] = seen.get(r["item"], 0) + 1
    return seen


def _check_totals(
    seen: dict[str, int], want: set[str], cov: tuple[int, int] | None, errs: list[str], *, check_missing: bool, has_ids: bool
) -> None:
    dup = [k for k, v in seen.items() if v > 1]
    if dup:
        errs.append(f"more than one row for {dup}: one row per id")
    missing = sorted(want - set(seen))
    if missing and check_missing:
        errs.append(f"no row for {missing[:20]}{' ...' if len(missing) > 20 else ''} ({len(missing)} ids)")
    counted = sum(seen.values())
    if cov and cov[0] != counted:
        errs.append(f"Coverage says {cov[0]} examined but {counted} ranked rows were counted")
    # Merge has no explicit batch ids: a complete batch's ranked rows define
    # its scope; the full routed union is checked separately before admission.
    total = len(want) if check_missing or has_ids else len(seen)
    if cov and cov[1] != total:
        errs.append(f"Coverage says of {cov[1]} but {total} ids are in batch scope")


def validate(
    routing: Json, path: str, ids: list[str] | None = None, *, check_missing: bool = True
) -> tuple[str | None, list[Row], list[str]]:
    reg = roles(routing)
    lens, rows, errs, cov = parse_block(path)
    if lens is None:
        return None, [], errs
    if lens not in reg:
        by_skill = [
            n
            for n, r in reg.items()
            if isinstance(r.get("skill"), str)
            and (r["skill"] == lens or (r.get("external") is True and r["skill"].rpartition(":")[2] == lens))
        ]
        if len(by_skill) == 1:
            lens = by_skill[0]
    if lens not in reg:
        errs.append(f"Lens `{lens}` is not a role in roles.json")
        return lens, rows, errs
    scope = {it["id"] for it in routing["items"] if any(x["role"] == lens for x in it["roles"])}
    want = set(ids) if ids is not None else scope
    allowed = {it["id"] for it in routing["items"]}
    seen = _check_ids(rows, lens, reg[lens]["moves"], errs, allowed=allowed, want=want)
    _check_totals(seen, want, cov, errs, check_missing=check_missing, has_ids=ids is not None)
    return lens, rows, errs


def direction(reg: Json, lens: str, move: str) -> str:
    moves = reg[lens]["moves"]
    if move in moves:
        return str(moves[move])
    for k, d in moves.items():
        if re.sub(r"\([^)]*\)", "", k).strip() == re.sub(r"\([^)]*\)", "", move).strip():
            return str(d)
    return "open"


def agreement(rows: list[Row]) -> str:
    """split: one live lens says stay and another says change. `open` rows (cannot judge
    yet) never make a split; they are named after the agreement."""
    live = [r for r in rows if not r.get("fallen")]
    if not live:
        return "none"
    n_open = len({r["lens"] for r in live if r["direction"] == "open"})
    judged = [r for r in live if r["direction"] != "open"]
    tail = f", {n_open} open" if n_open and judged else ""
    if not judged:
        return "open"
    if len({r["lens"] for r in judged}) == 1:
        return "single" + tail
    ds = {r["direction"] for r in judged}
    if ds == {"stay", "change"}:
        return "split" + tail
    if ds == {"stay"}:
        return "agree-stay" + tail
    moves = {r["move"] for r in judged}
    return ("agree-change" if len(moves) == 1 else "agree-change, moves differ") + tail


def _lens_problems(lens: str, rows: list[Row], routing: Json) -> list[str]:
    ids = [r["item"] for r in rows]
    want = {it["id"] for it in routing["items"] if any(x["role"] == lens for x in it["roles"])}
    dup = sorted({i for i in ids if ids.count(i) > 1})
    missing = sorted(want - set(ids))
    return ([f"more than one row across its files for {dup}"] if dup else []) + (
        [f"no row in any of its files for {missing[:20]} ({len(missing)} ids)"] if missing else []
    )


def cmd_merge(routing_path: str, files: list[str]) -> None:
    routing = _load(routing_path)
    reg = roles(routing)
    items: Json = {
        it["id"]: {"id": it["id"], "type": it["type"], "routed": [x["role"] for x in it["roles"]], "rows": [], "new": []}
        for it in routing["items"]
    }
    problems: list[Json] = []
    per_lens: dict[str, list[Row]] = {x["role"]: [] for it in routing["items"] for x in it["roles"]}
    for f in files:
        # batches: each file is checked alone; missing and repeated ids are checked on the lens's union below
        lens, rows, errs = validate(routing, f, check_missing=False)
        if errs:
            problems.append({"file": f, "lens": lens, "errors": errs})
            continue
        per_lens.setdefault(str(lens), []).extend(rows)
    for lens, rows in per_lens.items():
        errs = _lens_problems(lens, rows, routing)
        if errs:
            problems.append({"file": "(all files of this lens)", "lens": lens, "errors": errs})
            continue
        for r in rows:
            r["lens"] = lens
            r["move"] = r["move"].strip("`")
            r["direction"] = direction(reg, lens, r["move"])
            if r["item"].startswith("new:"):
                items.setdefault("_new", {"id": "_new", "rows": [], "new": []})["new"].append(r)
            else:
                items[r["item"]]["rows"].append(r)
    for it in items.values():
        if it["id"] == "_new":
            continue
        got = {r["lens"] for r in it["rows"]}
        it["missing_lenses"] = [x for x in it["routed"] if x not in got]
        it["agreement"] = agreement(it["rows"])
    merged = {"routing": _abs(routing_path), "lens_files": files, "problems": problems, "items": list(items.values())}
    _out(json.dumps(merged, indent=1))


def cmd_grill(merged_path: str, files: list[str]) -> None:
    m = _load(merged_path)
    g: Json = {}
    for f in files:
        for k, v in _load(f).items():
            g.setdefault(k, {}).update(v)
    ungrilled: list[str] = []
    for it in m["items"]:
        for r in it["rows"] + it.get("new", []):
            key = r["item"] if it["id"] == "_new" else it["id"]
            v = g.get(key, {}).get(r["lens"])
            if not v:
                ungrilled.append(f"{key}/{r['lens']}")
                continue
            r["grill"] = v
            if v["verdict"] == "falls":
                r["fallen"] = True
            elif v["verdict"] == "weakened" and v.get("confidence"):
                r["confidence"] = v["confidence"]
        if it["id"] != "_new":
            it["agreement"] = agreement(it["rows"])
            judged = [r for r in it["rows"] if not r.get("fallen") and r["direction"] != "open"]
            it["strong"] = (
                it["agreement"].startswith("agree")
                and len({r["lens"] for r in judged}) >= 2
                and not it.get("missing_lenses")
                and all(r.get("grill", {}).get("verdict") == "holds" for r in judged)
            )
    m["ungrilled"] = ungrilled
    _out(json.dumps(m, indent=1))


ORDER = {"split": 0, "agree-change": 1, "single": 2, "open": 3, "agree-stay": 4, "none": 5}


def _render_row(it: Json, r: Row) -> str:
    gr = r.get("grill", {})
    gtxt = (gr.get("verdict", "") + (": " + gr.get("why", "") if gr.get("why") else "")).replace("|", "/")
    cells = [
        it["id"],
        it["agreement"] + (" (strong)" if it.get("strong") else ""),
        r["lens"],
        r["move"] + (" (fallen)" if r.get("fallen") else ""),
        r["finding"],
        r["evidence"],
        r["impact"],
        r["confidence"],
        gtxt,
    ]
    return "| " + " | ".join(str(c).replace("\n", " ") for c in cells) + " |"


def cmd_render(merged_path: str) -> None:
    m = _load(merged_path)
    _out(f"# Merged panel\n\nRouting: {m['routing']}\n")
    if m.get("problems"):
        _out("## Lens outputs with format errors\n")
        for p in m["problems"]:
            _out(f"- {p['file']} ({p['lens']}): " + "; ".join(p["errors"][:5]))
        _out()
    counts: dict[str, int] = {}
    for it in m["items"]:
        if it["id"] != "_new":
            counts[it["agreement"]] = counts.get(it["agreement"], 0) + 1
    ranked = sorted(counts.items(), key=lambda x: ORDER.get(x[0].split(",")[0], 9))
    _out("Agreement: " + ", ".join(f"{k} {v}" for k, v in ranked) + "\n")
    _out("| item | agreement | lens | move | finding | evidence | impact | confidence | grill |")
    _out("|---|---|---|---|---|---|---|---|---|")
    for it in sorted((i for i in m["items"] if i["id"] != "_new"), key=lambda i: (ORDER.get(i["agreement"].split(",")[0], 9), i["id"])):
        for r in it["rows"]:
            _out(_render_row(it, r))
        for x in it.get("missing_lenses", []):
            _out(f"| {it['id']} | {it['agreement']} | {x} | (no row) |  |  |  |  |  |")
    new = next((i for i in m["items"] if i["id"] == "_new"), None)
    if new and new["new"]:
        _out("\n## New items raised by lenses\n")
        for r in new["new"]:
            verdict = r.get("grill", {}).get("verdict", "ungrilled")
            _out(f"- {r['item']} ({r['lens']}, {r['move']}; {verdict}): {r['finding']}")
    if m.get("ungrilled"):
        _out(f"\nNot grilled: {len(m['ungrilled'])} rows: " + ", ".join(m["ungrilled"][:30]))


def _check_report(grilled_path: str, report_path: str) -> None:
    """The synthesis check as code (check_report.py, beside this file): exits 1 when the report skipped or failed a check."""
    spec = importlib.util.spec_from_file_location("check_report", pathlib.Path(__file__).with_name("check_report.py"))
    if spec is None or spec.loader is None:
        sys.exit("check_report.py is missing beside merge_panel.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.run(grilled_path, report_path)


def main() -> None:
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "validate":
        ids = None
        if "--ids" in a:
            i = a.index("--ids")
            ids = a[i + 1].split(",")
            a = a[:i] + a[i + 2 :]
        lens, rows, errs = validate(_load(a[1]), a[2], ids)
        _out(json.dumps({"lens": lens, "rows": len(rows), "errors": errs}, indent=1))
        sys.exit(1 if errs else 0)
    if a[0] == "merge":
        return cmd_merge(a[1], a[2:])
    if a[0] == "grill":
        return cmd_grill(a[1], a[2:])
    if a[0] == "render":
        return cmd_render(a[1])
    if a[0] == "check-report":
        return _check_report(a[1], a[2])
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
