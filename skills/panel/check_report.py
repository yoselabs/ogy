#!/usr/bin/env python3
"""Check a panel report against grilled.json: `merge_panel.py check-report grilled.json panel-report.md`.

Prints JSON `{"checked": {...}, "errors": [...]}` and exits 1 on any error. A check the report did not state fails: the Synthesis line
must carry all four counts (`splits N of N`, `strong N of N`, `moves changed 0`, `new rows N of N`), and each count must equal what
grilled.json gives. Pure functions plus `run`; `merge_panel.py` loads this file by path.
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
    "splits": re.compile(r"splits (\d+) of (\d+)"),
    "strong": re.compile(r"strong (\d+) of (\d+)"),
    "new rows": re.compile(r"new rows (\d+) of (\d+)"),
}
MOVES_CHANGED = re.compile(r"moves changed (\d+)")


def sections(text: str) -> tuple[str, dict[str, list[str]]]:
    """The Synthesis line, and the lines under each named section (up to the next one)."""
    synthesis, current = "", ""
    found: dict[str, list[str]] = {name: [] for name in SECTIONS.values()}
    for line in text.splitlines():
        plain = line.lstrip("# ").rstrip(":")
        head = next((k for k in SECTIONS if line.startswith(k) or plain.startswith(k.rstrip(":"))), "")
        if line.startswith("Synthesis:"):
            synthesis, current = line, ""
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


def _counts(synthesis: str, errors: list[str]) -> dict[str, tuple[int, int]]:
    out: dict[str, tuple[int, int]] = {}
    for name, pattern in COUNTS.items():
        m = pattern.search(synthesis)
        if m:
            out[name] = (int(m.group(1)), int(m.group(2)))
        else:
            errors.append(f"Synthesis line does not state `{name} N of N`: that check was skipped")
    m = MOVES_CHANGED.search(synthesis)
    if not m:
        errors.append("Synthesis line does not state `moves changed 0`: that check was skipped")
    elif m.group(1) != "0":
        errors.append(f"Synthesis line says moves changed {m.group(1)}: a synthesiser may not change a move")
    return out


def _strong_rows(grilled: Json, strong: list[tuple[str, list[str]]], errors: list[str]) -> None:
    by_id = {it["id"]: it for it in grilled["items"] if it["id"] != "_new"}
    for item, cells in strong:
        it = by_id.get(item)
        if it is None or not it.get("strong"):
            errors.append(f"Strong table lists {item}, which grilled.json does not flag strong")
        elif len(cells) > 1 and cells[1] not in {x for r in it["rows"] if not r.get("fallen") for x in (r["move"], r.get("direction"))}:
            errors.append(f"Strong table gives {item} the move `{cells[1]}`, which no standing lens row has: a move was changed")


def _verdict(row: Json) -> str:
    return str(row.get("grill", {}).get("verdict", ""))


def check(grilled: Json, text: str) -> Json:
    errors: list[str] = []
    synthesis, found = sections(text)
    if not synthesis:
        errors.append("report has no Synthesis line")
    claimed = _counts(synthesis, errors)
    items = [it for it in grilled["items"] if it["id"] != "_new"]
    splits = [it["id"] for it in items if it["agreement"].startswith("split")]
    strong = [it["id"] for it in items if it.get("strong")]
    decided = {i for i, _ in table_ids(found["decisions"])}
    # a strong agreement whose lenses chose different fixes sits in the "moves differ" table, marked (strong)
    listed = {i for i, _ in table_ids(found["strong"])} | {i for i, _ in table_ids(found["differ"])}
    missing_splits = [i for i in splits if i not in decided]
    missing_strong = [i for i in strong if i not in listed]
    errors += [f"split {i} is not in Decisions" for i in missing_splits]
    errors += [f"strong agreement {i} is not in Strong or Agreements, moves differ" for i in missing_strong]
    _strong_rows(grilled, table_ids(found["strong"]), errors)
    new_rows: list[Json] = next((it["new"] for it in grilled["items"] if it["id"] == "_new"), [])
    new_text = "\n".join(found["new"])
    new_listed = sum(1 for r in new_rows if r["item"] in new_text)
    new_graded = sum(1 for r in new_rows if r["item"] in new_text and _verdict(r) and _verdict(r) in new_text)
    actual = {
        "splits": (len(splits) - len(missing_splits), len(splits)),
        "strong": (len(strong) - len(missing_strong), len(strong)),
        "new rows": (new_graded, len(new_rows)),
    }
    for name, got in actual.items():
        if name in claimed and claimed[name] != got:
            errors.append(f"Synthesis says {name} {claimed[name][0]} of {claimed[name][1]}; grilled.json gives {got[0]} of {got[1]}")
    if new_listed < len(new_rows):
        errors.append(f"{len(new_rows) - new_listed} new rows of grilled.json are not under New items")
    return {"checked": {k: list(v) for k, v in actual.items()}, "errors": errors}


def run(grilled_path: str, report_path: str) -> None:
    result = check(
        json.loads(pathlib.Path(grilled_path).read_text(encoding="utf-8")), pathlib.Path(report_path).read_text(encoding="utf-8")
    )
    sys.stdout.write(json.dumps(result, indent=1) + "\n")
    sys.exit(1 if result["errors"] else 0)
