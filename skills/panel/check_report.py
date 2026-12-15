#!/usr/bin/env python3
"""Check a panel report against grilled.json: `merge_panel.py check-report grilled.json panel-report.md`.

Prints JSON `{"checked": {...}, "errors": [...]}` and exits 1 on any error. A check the report did not state fails: the Synthesis line
must carry all four counts (`splits N of N`, `strong N of N`, `moves changed 0`, `new rows N of N`), and each count must equal what
grilled.json gives. It checks structure, counts and that each lens keeps its own move: every strong item, split, single reading and
new row sits in its table with a filled row, each move after its own lens, each new row with its own verdict. It does not judge prose: a
filled cell that is wrong in words, a recommendation, a reason or an evidence quote is the reader's to check. Pure functions plus `run`;
`merge_panel.py` loads this file by path.
"""

import json
import pathlib
import re
import sys
from typing import Any

Json = dict[str, Any]  # pyrefly: ignore[explicit-any]

SECTIONS = {
    "Strong:": "strong",
    "Agreements, moves differ:": "differ",
    "Decisions (splits):": "decisions",
    "Single and open:": "single",
    "Fallen:": "fallen",
    "New items:": "new",
}
COUNTS = {
    "splits": re.compile(r"(?<![\w-])splits (\d+) of (\d+)(?!\w|[.,\u00a0\u2009\u202f]\d)"),
    "strong": re.compile(r"(?<![\w-])strong (\d+) of (\d+)(?!\w|[.,\u00a0\u2009\u202f]\d)"),
    "new rows": re.compile(r"(?<![\w-])new rows (\d+) of (\d+)(?!\w|[.,\u00a0\u2009\u202f]\d)"),
}
MOVES_CHANGED = re.compile(r"(?<![\w-])moves changed (\d+)(?!\w|[.,\u00a0\u2009\u202f]\d)")


def sections(text: str) -> tuple[str, dict[str, list[str]]]:
    """The Synthesis line, and the lines under each named section (up to the next one)."""
    synthesis, current = "", ""
    found: dict[str, list[str]] = {name: [] for name in SECTIONS.values()}
    for line in text.splitlines():
        plain = line.lstrip("# ").rstrip(":")
        head = next((k for k in SECTIONS if line.startswith(k) or plain.startswith(k.rstrip(":"))), "")
        if line.lstrip().startswith("Synthesis:"):
            synthesis, current = (f"{synthesis} {line} [a second Synthesis line follows]" if synthesis else line), ""
        elif head:
            current = SECTIONS[head]
            found[current].append(line[len(head) :] if line.startswith(head) else "")
        elif re.match(r"[A-Z][A-Za-z -]*:", line):
            current = ""
        elif current:
            found[current].append(line)
    return synthesis, found


def table_ids(lines: list[str]) -> list[tuple[str, list[str]]]:
    """(first cell, all cells) of every table row that is not a header or a divider."""
    rows = [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines if ln.strip().startswith("|")]
    return [(r[0].split(" ")[0], r) for r in rows if r and r[0] and r[0] != "item" and not set(r[0]) <= set("-: ")]


def _once(pattern: re.Pattern[str], synthesis: str, label: str, errors: list[str]) -> re.Match[str] | None:
    found = list(pattern.finditer(synthesis))
    if not found:
        errors.append(f"Synthesis line does not state `{label}`: that check was skipped")
    elif len(found) > 1:
        errors.append(f"Synthesis line states `{label}` {len(found)} times: state each count once")
        return None
    return found[0] if len(found) == 1 else None


def _counts(synthesis: str, errors: list[str]) -> dict[str, tuple[int, int]]:
    out: dict[str, tuple[int, int]] = {}
    for name, pattern in COUNTS.items():
        m = _once(pattern, synthesis, f"{name} N of N", errors)
        if m:
            out[name] = (int(m.group(1)), int(m.group(2)))
    m = _once(MOVES_CHANGED, synthesis, "moves changed 0", errors)
    if m and m.group(1) != "0":
        errors.append(f"Synthesis line says moves changed {m.group(1)}: a synthesiser may not change a move")
    return out


def _standing(item: Json) -> list[Json]:
    return [r for r in item["rows"] if not r.get("fallen")]


def _move(move: str) -> str:
    """A move as a whole word: `stops` is not `partly stops`, and `stay` is not `stays`."""
    return rf"(?<![\w-])(?<!partly ){re.escape(move)}(?![\w-])"


def _paired(rows: list[Json], text: str) -> bool:
    """Every row's move stands after its own lens and before any other lens named in the text."""
    lenses = {r["lens"] for r in rows}
    for r in rows:
        guard = "|".join(re.escape(x) for x in lenses if x != r["lens"])
        gap = rf"(?:(?!{guard}).)*?" if guard else r".*?"
        if not re.search(rf"(?<![\w-]){re.escape(r['lens'])}(?![\w-]){gap}{_move(r['move'])}", text, flags=re.DOTALL):
            return False
    return True


def _filled(cells: list[str], width: int) -> bool:
    return len(cells) >= width and all(cells[:width])


def _strong_rows(grilled: Json, strong: list[tuple[str, list[str]]], errors: list[str]) -> None:
    by_id = {it["id"]: it for it in grilled["items"] if it["id"] != "_new"}
    for item, cells in strong:
        it = by_id.get(item)
        if it is None or not it.get("strong"):
            errors.append(f"Strong table lists {item}, which grilled.json does not flag strong")
        elif not _filled(cells, 4):
            errors.append(f"Strong table row {item} is not filled: it needs the move, the lenses and the strongest evidence")
        elif cells[1] not in {x for r in _standing(it) for x in (r["move"], r.get("direction"))}:
            errors.append(f"Strong table gives {item} the move `{cells[1]}`, which no standing lens row has: a move was changed")


def _differ_rows(grilled: Json, differ: list[tuple[str, list[str]]], errors: list[str]) -> None:
    by_id = {it["id"]: it for it in grilled["items"] if it["id"] != "_new"}
    for item, cells in differ:
        it = by_id.get(item)
        text = " ".join(cells)
        if it is None:
            errors.append(f"moves-differ table lists {item}, which grilled.json does not have")
        elif not _filled(cells, 3) or not _paired([r for r in _standing(it) if r["move"] != "blocked"], text):
            errors.append(f"moves-differ row {item} must be filled and name every lens that took a position")
        elif ("(strong)" in cells[0]) != bool(it.get("strong")):
            errors.append(f"moves-differ row {item}: the (strong) marker and grilled.json's strong flag disagree")
        elif it.get("strong") and len({r["move"] for r in _standing(it)}) < 2:
            errors.append(f"moves-differ table lists {item}, whose lenses chose one move: it belongs in Strong")


def _decision_rows(grilled: Json, decisions: list[tuple[str, list[str]]], errors: list[str]) -> list[str]:
    splits = {it["id"]: it for it in grilled["items"] if it["id"] != "_new" and it["agreement"].startswith("split")}
    rows = dict(decisions)
    errors += [f"Decisions lists {item}, which grilled.json does not give as a split" for item in rows if item not in splits]
    missing = [i for i in splits if i not in rows]
    errors += [f"split {i} is not in Decisions" for i in missing]
    for item, cells in rows.items():
        it = splits.get(item)
        if it is not None and not _filled(cells, 5):
            errors.append(f"Decisions row {item} is not filled: question, both positions and the recommendation are needed")
        elif it is not None and not _paired(_standing(it), " ".join(cells[2:-1])):
            errors.append(f"Decisions row {item} does not give each lens's own move: a position was changed")
    return missing


def _single_rows(grilled: Json, single: list[tuple[str, list[str]]], errors: list[str]) -> None:
    """Every single or open reading is listed, and each listed row gives a lens that stands on the item with its own move."""
    by_id = {it["id"]: it for it in grilled["items"] if it["id"] != "_new"}
    alone = {i for i, it in by_id.items() if it["agreement"].startswith(("single", "open"))}
    listed = {i for i, _ in single}
    errors += [f"single or open reading {i} is not under Single and open" for i in sorted(alone - listed)]
    covered: dict[str, set[str]] = {}
    for item, cells in single:
        it = by_id.get(item)
        if it is None:
            errors.append(f"Single and open lists {item}, which grilled.json does not have")
            continue
        hit = [r["lens"] for r in _standing(it) if _filled(cells, 4) and _paired([r], " ".join(cells[1:3]))]
        covered.setdefault(item, set()).update(hit)
        if not hit:
            errors.append(f"Single and open row {item} must be filled and give a lens that took a position with its own move")
    for item in sorted(alone & listed):
        gone = [r["lens"] for r in _standing(by_id[item]) if r["move"] != "blocked" and r["lens"] not in covered.get(item, set())]
        errors += [
            f"Single and open lists {item} but not {lens}'s position on it"
            for lens in gone
            if by_id[item]["agreement"].startswith("single")
        ]


def _verdict(row: Json) -> str:
    """The grilling verdict; a row with no grill block is `ungrilled` (an owner's P4 override), which a report must say."""
    return str(row.get("grill", {}).get("verdict", "")) or "ungrilled"


def _new_rows(grilled: Json, lines: list[str], errors: list[str]) -> tuple[int, int]:
    """New rows with their own line carrying item, lens, move and verdict; each line serves one row."""
    rows: list[Json] = next((it["new"] for it in grilled["items"] if it["id"] == "_new"), [])
    pool = [ln for ln in lines if ln.strip()]
    graded = 0
    for row in rows:
        hit = next((ln for ln in pool if re.search(rf"(?<![\w-]){re.escape(row['item'])}(?![\w-])", ln)), "")
        if not hit:
            errors.append(f"new row {row['item']} is not under New items")
            continue
        pool.remove(hit)
        tail = rf"(?<![\w-]){re.escape(row['lens'])}\s*,\s*{re.escape(row['move'])}\s*;\s*{re.escape(_verdict(row))}\s*\)"
        if not re.search(tail, hit) or hit.count("new:") != 1 or len(re.findall(r";\s*(?:holds|weakened|falls|ungrilled)\s*\)", hit)) != 1:
            errors.append(f"new row {row['item']} lacks its lens, move or grilling verdict `{_verdict(row)}`")
        else:
            graded += 1
    errors += [f"New items has a line no grilled.json new row accounts for: {ln.strip()[:60]}" for ln in pool if "new:" in ln]
    return graded, len(rows)


def _malformed(grilled: Json) -> list[str]:
    items = grilled.get("items")
    if not isinstance(items, list):
        return ["grilled.json has no `items` list"]
    if sum(1 for it in items if isinstance(it, dict) and it.get("id") == "_new") > 1:
        return ["grilled.json has more than one `_new` item"]
    bad = [str(it.get("id", i)) if isinstance(it, dict) else str(i) for i, it in enumerate(items)]
    return [
        f"grilled.json item {name} lacks `id`, `agreement` or a list of `rows` (or `new`)"
        for name, it in zip(bad, items, strict=True)
        if not isinstance(it, dict)
        or "id" not in it
        or not (
            isinstance(it.get("new"), list)
            if it.get("id") == "_new"
            else "agreement" in it and isinstance(it.get("rows"), list) and (bool(it["rows"]) or it["agreement"] == "none")
        )
    ]


def _duplicates(found: dict[str, list[str]], errors: list[str]) -> None:
    for name in ("strong", "differ", "decisions"):
        ids = [i for i, _ in table_ids(found[name])]
        errors += [f"{name} table lists {i} more than once" for i in sorted({i for i in ids if ids.count(i) > 1})]


def check(grilled: Json, text: str) -> Json:
    errors = _malformed(grilled)
    if errors:
        return {"checked": {}, "errors": errors}
    synthesis, found = sections(text)
    if not synthesis:
        errors.append("report has no Synthesis line")
    if "[a second Synthesis line follows]" in synthesis:
        errors.append("report has more than one Synthesis line")
    _duplicates(found, errors)
    claimed = _counts(synthesis, errors)
    items = [it for it in grilled["items"] if it["id"] != "_new"]
    splits = [it["id"] for it in items if it["agreement"].startswith("split")]
    strong = [it["id"] for it in items if it.get("strong")]
    missing_splits = _decision_rows(grilled, table_ids(found["decisions"]), errors)
    # a strong agreement whose lenses chose different fixes sits in the "moves differ" table, marked (strong)
    listed = {i for i, _ in table_ids(found["strong"])} | {i for i, _ in table_ids(found["differ"])}
    missing_strong = [i for i in strong if i not in listed]
    errors += [f"strong agreement {i} is not in Strong or Agreements, moves differ" for i in missing_strong]
    _strong_rows(grilled, table_ids(found["strong"]), errors)
    differing = {i for i, _ in table_ids(found["differ"])}
    by_id = {it["id"]: it for it in items}
    errors += [
        f"{i} is strong but its lenses chose different moves: it must also be in moves differ"
        for i, _ in table_ids(found["strong"])
        if i in by_id and i not in differing and "moves differ" in by_id[i]["agreement"]
    ]
    _differ_rows(grilled, table_ids(found["differ"]), errors)
    _single_rows(grilled, table_ids(found["single"]), errors)
    actual = {
        "splits": (len(splits) - len(missing_splits), len(splits)),
        "strong": (len(strong) - len(missing_strong), len(strong)),
        "new rows": _new_rows(grilled, found["new"], errors),
    }
    for name, got in actual.items():
        if name in claimed and (claimed[name] != got or got[0] != got[1]):
            errors.append(f"Synthesis says {name} {claimed[name][0]} of {claimed[name][1]}; grilled.json gives {got[0]} of {got[1]}")
    return {"checked": {k: list(v) for k, v in actual.items()}, "errors": errors}


def run(grilled_path: str, report_path: str) -> None:
    result = check(
        json.loads(pathlib.Path(grilled_path).read_text(encoding="utf-8")), pathlib.Path(report_path).read_text(encoding="utf-8")
    )
    sys.stdout.write(json.dumps(result, indent=1) + "\n")
    sys.exit(1 if result["errors"] else 0)
