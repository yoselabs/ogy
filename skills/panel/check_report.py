#!/usr/bin/env python3
"""Check a panel report against grilled.json: `merge_panel.py check-report grilled.json panel-report.md`.

A parse-and-compare. The report is parsed into a structure (the Synthesis counts as integers; each table as rows of cells; each
position cell as (lens, move) pairs; each new row as (label, lens, move, verdict)), the expected structure is derived from grilled.json,
and the two are compared in `check`. A row or cell that does not parse is an error, never skipped. Free prose (evidence, reasons,
recommendations, the question) and the Roles, Routing and Validation lines are not parsed and not judged: that is the reader's to check.

Prints JSON `{"checked": {...}, "errors": [...]}` and exits 1 on any error. `merge_panel.py` loads this file by path.
"""

import json
import pathlib
import re
import sys
from collections import Counter
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

Json = dict[str, Any]  # pyrefly: ignore[explicit-any]
Pair = tuple[str, str]  # (lens, move)
Rows = list[tuple[str, list[str]]]  # (item id, cells)

HEADS = {
    "Strong": "strong",
    "Agreements, moves differ": "differ",
    "Decisions (splits)": "decisions",
    "Single and open": "single",
    "New items": "new",
}
WIDTH = {"strong": 4, "differ": 3, "decisions": 5, "single": 4}
HEADER = {  # the first word of each header cell
    "strong": ("item", "move", "lenses", "strongest"),
    "differ": ("item", "moves", "the"),
    "decisions": ("item", "the", "position", "position", "recommendation"),
    "single": ("item", "lens", "move", "what"),
}
LABELS = ("splits", "strong", "new rows")
CLAIM = re.compile(r"(splits|strong|new rows) (\d+) of (\d+)(?: [A-Za-z].*)?")
MOVED = re.compile(r"moves changed (\d+)(?: [A-Za-z].*)?")
QUOTE = re.compile(r'(?: "[^"]*")?')  # what may stand between a new row's item and its tuple
NEW_TUPLE = re.compile(r"\(([^(),;]+),\s*([^(),;]+);\s*([a-z]+)\s*\)")


def parse(text: str, errors: list[str]) -> tuple[list[str], dict[str, list[str]]]:
    """The Synthesis lines, and the lines under each named section (a header's own remainder first)."""
    synthesis: list[str] = []
    found: dict[str, list[str]] = {}
    current = ""
    for raw in text.splitlines():
        line = " ".join(raw.split())
        head = next((h for h in HEADS if line.lstrip("# ").startswith(h + ":")), "")
        if line.startswith("Synthesis:"):
            synthesis.append(line)
            current = ""
        elif head:
            current = HEADS[head]
            if current in found:
                errors.append(f"report names the section `{head}` twice")
            found.setdefault(current, []).append(line.lstrip("# ")[len(head) + 1 :].strip())
        elif re.match(r"[A-Z][A-Za-z ]*:", line):
            current = ""
        elif current:
            found[current].append(line)
        elif line.startswith("|") or re.match(r"\W*new:", line):
            errors.append(f"a table row or new row stands outside its section: `{line[:50]}`")
    return synthesis, found


def table(name: str, lines: list[str], errors: list[str]) -> Rows:
    """The rows of a section's table: a header row, a divider, then data rows of the right width, every cell filled. Else an error."""
    rows: Rows = []
    framed = [ln for ln in lines if ln]
    if len(framed) == 1 and not framed[0].startswith("|"):
        if framed[0].strip(". ").lower() != "none":
            errors.append(f"{name}: the line `{framed[0][:50]}` is not a table")
        return rows
    for n, line in enumerate(framed):
        cells = [c.strip() for c in line[1:-1].split("|")] if line.startswith("|") and line.endswith("|") else []
        if n == 0:
            if [c.split(" ")[0].lower() for c in cells] != list(HEADER[name]):
                errors.append(f"{name}: the table needs the header row `| {' | '.join(HEADER[name])} ... |` first")
        elif n == 1:
            if len(cells) != WIDTH[name] or not all(re.fullmatch(r":?-+:?", c) for c in cells):
                errors.append(f"{name}: the header row needs a divider row under it")
        elif len(cells) != WIDTH[name] or not all(cells):
            errors.append(f"{name}: row `{line[:50]}` needs {WIDTH[name]} filled cells")
        elif "(strong)" in cells[0] and name != "differ":
            errors.append(f"{name}: row `{line[:50]}` carries a (strong) marker, which belongs only in Agreements, moves differ")
        else:
            rows.append((cells[0].split()[0], cells))
    return rows


def claims(synthesis: list[str], errors: list[str]) -> dict[str, tuple[int, int]]:
    """The counts the Synthesis line states, once each; a clause that opens with a count word but does not parse is an error."""
    if len(synthesis) != 1:
        errors.append(f"report needs one Synthesis line, has {len(synthesis)}")
    clauses = [c.strip() for line in synthesis for c in re.split(r";|:|, ", line)]
    out: dict[str, tuple[int, int]] = {}
    for label in (*LABELS, "moves changed"):
        words = sum(len(re.findall(rf"(?<![\w-]){label}\s+\d", line)) for line in synthesis)
        mine = [c for c in clauses if c.startswith(label + " ")] + [""] * (words - sum(c.startswith(label + " ") for c in clauses))
        pattern = MOVED if label == "moves changed" else CLAIM
        parsed = [pattern.fullmatch(c) for c in mine]
        if not mine:
            errors.append(f"Synthesis line does not state `{label} N`: that check was skipped")
        elif len(mine) > 1 or not parsed[0]:
            errors.append(f"Synthesis line states `{label}` {len(mine)} times or in a form that does not parse")
        elif label == "moves changed":
            if parsed[0].group(1) != "0":
                errors.append(f"Synthesis line says moves changed {parsed[0].group(1)}: a synthesiser may not change a move")
        else:
            out[label] = (int(parsed[0].group(2)), int(parsed[0].group(3)))
    return out


class Vocab:
    """The lens names and moves grilled.json uses; a position cell is read for these and nothing else."""

    def __init__(self, items: list[Json], new: list[Json]) -> None:
        rows = [r for it in items for r in it["rows"]] + new
        self.lenses: list[str] = sorted({r["lens"] for r in rows}, key=len, reverse=True)
        self.moves: list[str] = sorted({r["move"] for r in rows}, key=len, reverse=True)
        lens_alt = "|".join(re.escape(x) for x in self.lenses)
        move_alt = "|".join(re.escape(x) for x in self.moves)
        edge = r"(?<![\w-])(?:{})(?![\w-])"
        self.pair = re.compile(rf"({edge.format(lens_alt)})\s*,?\s*({edge.format(move_alt)})")
        self.move = re.compile(move_alt)

    def reads(self, rows: list[Json], *cells: str) -> bool:
        """True when the cells hold exactly the rows' (lens, move) positions. Each cell starts with a position; each position ends at
        a colon or the cell's end, after an optional `(direction)` that must be the row's own. Then comes prose."""
        got: list[tuple[str, str, str | None]] = []
        for cell in cells:
            found = list(self.pair.finditer(cell))
            if not found or cell[: found[0].start()].strip(" -*"):
                return False
            for m in found:
                tail = re.match(r"(?: \(([\w-]+)\))?(?::|$)", cell[m.end() :])
                if tail is None:
                    return False
                got.append((m.group(1), m.group(2), tail.group(1)))
        left = list(rows)
        for lens, move, direction in got:
            row = next((r for r in left if (r["lens"], r["move"]) == (lens, move) and direction in (None, r.get("direction"))), None)
            if row is None:
                return False
            left.remove(row)
        return not left


def open_row(row: Json) -> bool:
    return row["move"] == "blocked" or row.get("direction") == "open"


def judged(item: Json) -> list[Json]:
    return [r for r in item["rows"] if not r.get("fallen") and not open_row(r)]


def open_rows(item: Json) -> list[Json]:
    return [r for r in item["rows"] if not r.get("fallen") and open_row(r)]


def _unique(name: str, rows: Rows, errors: list[str]) -> Rows:
    seen = Counter(i for i, _ in rows)
    errors += [f"{name} table lists {i} more than once" for i in sorted(i for i, n in seen.items() if n > 1)]
    return [(i, c) for i, c in rows if seen[i] == 1]


def _strong(rows: Rows, items: dict[str, Json], _voc: Vocab, errors: list[str]) -> set[str]:
    ok: set[str] = set()
    for item, cells in _unique("strong", rows, errors):
        it = items.get(item)
        if it is None or not it.get("strong") or "moves differ" in it["agreement"]:
            errors.append(f"Strong table lists {item}, which grilled.json does not flag strong with one shared move")
            continue
        rows_ = judged(it)
        common = {v for key in ("move", "direction") if len(vals := {r.get(key) for r in rows_}) == 1 for v in vals} - {None}
        lenses = sorted(c.strip() for c in cells[2].split(","))
        if lenses != sorted(r["lens"] for r in rows_):
            errors.append(f"Strong table row {item} names lenses {lenses}, which are not grilled.json's standing lenses for it")
        elif cells[1] not in common:
            errors.append(f"Strong table gives {item} the move `{cells[1]}`, which no standing lens row has: a move was changed")
        else:
            ok.add(item)
    return ok


def _differ(rows: Rows, items: dict[str, Json], voc: Vocab, errors: list[str]) -> set[str]:
    ok: set[str] = set()
    for item, cells in _unique("differ", rows, errors):
        it = items.get(item)
        if it is None or "moves differ" not in it["agreement"]:
            errors.append(f"moves-differ table lists {item}, which grilled.json does not give as agreeing with different moves")
        elif ("(strong)" in cells[0]) != bool(it.get("strong")):
            errors.append(f"moves-differ row {item}: the (strong) marker and grilled.json's strong flag disagree")
        elif not voc.reads(judged(it), cells[1]):
            errors.append(f"moves-differ row {item} does not give each lens its own move: a position was changed")
        else:
            ok.add(item)
    return ok


def _decisions(rows: Rows, items: dict[str, Json], voc: Vocab, errors: list[str]) -> set[str]:
    ok: set[str] = set()
    for item, cells in _unique("decisions", rows, errors):
        it = items.get(item)
        if it is None or not it["agreement"].startswith("split"):
            errors.append(f"Decisions lists {item}, which grilled.json does not give as a split")
        elif not voc.reads(judged(it), *cells[2:-1]):
            errors.append(f"Decisions row {item} does not give each lens's own move: a position was changed")
        else:
            ok.add(item)
    return ok


def _expected_single(items: dict[str, Json]) -> Counter[tuple[str, str, str]]:
    out: Counter[tuple[str, str, str]] = Counter()
    for i, it in items.items():
        rows = open_rows(it) + (judged(it) if it["agreement"].startswith("single") else [])
        out.update((i, r["lens"], r["move"]) for r in rows)
    return out


def _single(rows: Rows, items: dict[str, Json], voc: Vocab, errors: list[str]) -> None:
    """One row per lens: the item, one lens name, and `move` or `move (direction)`; compared with grilled.json's single and open rows."""
    got: Counter[tuple[str, str, str]] = Counter()
    move = re.compile(rf"({voc.move.pattern})(?: \(([\w-]+)\))?")
    for item, cells in rows:
        m = move.fullmatch(cells[2])
        row = next((r for r in items.get(item, {"rows": []})["rows"] if r["lens"] == cells[1] and m and r["move"] == m.group(1)), None)
        if cells[1] not in voc.lenses or m is None:
            errors.append(f"Single and open row {item} needs one lens name and a move (`move` or `move (direction)`)")
        elif row is not None and m.group(2) and row.get("direction") not in (None, m.group(2)):
            errors.append(f"Single and open row {item} gives {cells[1]} the direction `{m.group(2)}`, grilled.json has another")
        else:
            got[(item, cells[1], m.group(1))] += 1
    want = _expected_single(items)
    errors += [f"Single and open lacks {k[0]}: {k[1]} {k[2]}" for k in sorted((want - got).elements())]
    errors += [f"Single and open lists {k[0]}: {k[1]} {k[2]}, which grilled.json does not have" for k in sorted((got - want).elements())]


def _new(lines: list[str], new: list[Json], errors: list[str]) -> int:
    """Each new row has one line: `new: <item> (lens, move; verdict)`; returns how many carry their own lens, move and verdict."""
    said_none = any(ln.strip(". ").lower() == "none" for ln in lines)
    pool = [re.sub(r"^[-*] *", "", ln) for ln in lines if ln and ln.strip(". ").lower() != "none"]
    if said_none and pool:
        errors.append("New items says none and lists new rows too")
    left, graded = list(new), 0
    for line in pool:
        tuples = list(NEW_TUPLE.finditer(line))
        label = line[: tuples[0].start()].strip() if len(tuples) == 1 and line.count("new:") == 1 else ""
        named = [r for r in left if label.startswith(r["item"]) and QUOTE.fullmatch(label[len(r["item"]) :])]
        row = next((r for r in named if tuples[0].groups()[:2] == (r["lens"], r["move"])), named[0] if named else None)
        if row is None:
            errors.append(f"New items has a line no grilled.json new row accounts for, or with not exactly one tuple: {line[:60]}")
            continue
        left.remove(row)
        verdict = str(row.get("grill", {}).get("verdict", "")) or "ungrilled"
        if tuples[0].groups() == (row["lens"], row["move"], verdict):
            graded += 1
        else:
            errors.append(f"new row {row['item']} lacks its lens, move or grilling verdict `{verdict}`")
    errors += [f"new row {r['item']} is not under New items" for r in left]
    return graded


def _malformed(grilled: Json) -> list[str]:
    items = grilled.get("items")
    if not isinstance(items, list):
        return ["grilled.json has no `items` list"]
    if sum(1 for it in items if isinstance(it, dict) and it.get("id") == "_new") > 1:
        return ["grilled.json has more than one `_new` item"]
    rows = [r for it in items if isinstance(it, dict) and it.get("id") == "_new" for r in it["new"] if isinstance(it.get("new"), list)]
    keys = Counter((r.get("item"), r.get("lens"), r.get("move")) for r in rows if isinstance(r, dict))
    if dup := sorted(str(k[0]) for k, n in keys.items() if n > 1):
        return [f"grilled.json has more than one new row with the same item, lens and move: {', '.join(dup)}"]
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


def _stated(line: str, labels: tuple[str, ...], *, after: bool) -> dict[str, int | None]:
    """Each label's count on a summary line: `label N` (Plain) or `N label` (Grilling); None when it is missing, repeated or malformed."""
    end = r"(?!\w|[\s.,]\d)"
    out: dict[str, int | None] = {}
    for label in labels:
        pattern = rf"(?<![\w.,-]){label}\s+(\d+){end}" if after else rf"(?<![\w.,-])(?<!\d[\s.,])(\d+)\s+{label}(?![\w-])"
        found = re.findall(pattern, line)
        loose = re.findall(rf"{label}\s*\d|\d\s*{label}", line)
        out[label] = int(found[0]) if len(found) == 1 and len(loose) == 1 else None
    return out


def summaries(grilled: Json, text: str, errors: list[str]) -> None:
    """The Plain and Grilling lines state counts; each must equal what grilled.json gives (the prose around them is not read)."""
    items = [it for it in grilled["items"] if it["id"] != "_new"]
    new = next((it["new"] for it in grilled["items"] if it["id"] == "_new"), [])
    rows = [r for it in items for r in it["rows"]] + new
    verdicts = Counter(str(r["grill"]["verdict"]) if r.get("grill") else "ungrilled" for r in rows)
    agreement = Counter("single" if it["agreement"].startswith("single") else it["agreement"].split(",")[0] for it in items)
    plain = {
        "strong": sum(1 for it in items if it.get("strong")),
        "splits": agreement["split"],
        "single": agreement["single"],
        "open": agreement["open"],
        "fallen": sum(1 for r in rows if r.get("fallen")),
    }
    grilling = {"held": verdicts["holds"], "weakened": verdicts["weakened"], "fell": verdicts["falls"], "ungrilled": verdicts["ungrilled"]}
    for head, want, after in (("Plain:", plain, True), ("Grilling:", grilling, False)):
        lines = [" ".join(ln.split()) for ln in text.splitlines() if ln.strip().startswith(head)]
        if len(lines) != 1:
            errors.append(f"report needs one {head} line, has {len(lines)}")
            continue
        for label, got in _stated(lines[0], tuple(want), after=after).items():
            if got != want[label]:
                errors.append(f"{head} line says {label} {got}; grilled.json gives {want[label]}")
    lines = [" ".join(ln.split()) for ln in text.splitlines() if ln.strip().startswith("Grilling:")]
    if len(lines) == 1 and re.findall(r"including (\d+) new rows?", lines[0]) != [str(len(new))]:
        errors.append(f"Grilling line must say `including {len(new)} new rows`")


def _agreed_lines(text: str) -> list[str]:
    """The Agreed without strong label's own line and the item lines after it, up to the next `Label:` line."""
    out: list[str] = []
    for ln in text.splitlines():
        if out and re.match(r"(Fallen|New items|Pressure|Not checked|Open|Hand-off):", ln):
            break
        if out or ln.strip().startswith("Agreed without strong:"):
            out.append(ln.strip().removeprefix("Agreed without strong:").strip(" -*"))
    return list(filter(None, out))


def _stay_moves(items: dict[str, Json], text: str, errors: list[str]) -> None:
    """A non-strong stay with different moves has one place: an Agreed without strong line naming each lens's move."""
    lines = _agreed_lines(text)
    for i, it in sorted(items.items()):
        rows = judged(it)
        if not (it["agreement"].startswith("agree-stay") and not it.get("strong") and len({r["move"] for r in rows}) > 1):
            continue
        mine = [ln for ln in lines if re.match(rf"{re.escape(i)}(?![\w-])", ln)]
        pairs = [rf"(?<![\w-]){re.escape(r['lens'])}[ ,:]+{re.escape(r['move'])}(?![\w-])" for r in rows]
        if len(mine) != 1 or not all(re.search(p, mine[0]) for p in pairs):
            errors.append(f"agreement {i} stays with different moves: one Agreed without strong line must start with it, each `lens move`")


def check(grilled: Json, text: str) -> Json:
    errors = _malformed(grilled)
    if errors:
        return {"checked": {}, "errors": errors}
    synthesis, found = parse(text, errors)
    summaries(grilled, text, errors)
    claimed = claims(synthesis, errors)
    items = {it["id"]: it for it in grilled["items"] if it["id"] != "_new"}
    new = next((it["new"] for it in grilled["items"] if it["id"] == "_new"), [])
    voc = Vocab(list(items.values()), new)
    rows = {name: table(name, found.get(name, []), errors) for name in WIDTH}
    kinds: dict[str, Callable[[Rows, dict[str, Json], Vocab, list[str]], set[str]]] = {
        "strong": _strong,
        "differ": _differ,
        "decisions": _decisions,
    }
    ok = {name: fn(rows[name], items, voc, errors) for name, fn in kinds.items()}
    _single(rows["single"], items, voc, errors)
    _stay_moves(items, text, errors)
    splits = {i for i, it in items.items() if it["agreement"].startswith("split")}
    strong = {i for i, it in items.items() if it.get("strong")}
    errors += [f"split {i} is not in Decisions" for i in sorted(splits - {i for i, _ in rows["decisions"]})]
    errors += [
        f"agreement {i} with moves that differ is not in Agreements, moves differ"
        for i, it in sorted(items.items())
        if "moves differ" in it["agreement"] and i not in {j for j, _ in rows["differ"]}
    ]
    listed = {i for name in ("strong", "differ") for i, _ in rows[name]}
    errors += [f"strong agreement {i} is not in Strong or Agreements, moves differ" for i in sorted(strong - listed)]
    actual = {
        "splits": (len(splits & ok["decisions"]), len(splits)),
        "strong": (len(strong & (ok["strong"] | ok["differ"])), len(strong)),
        "new rows": (_new(found.get("new", []), new, errors), len(new)),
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
