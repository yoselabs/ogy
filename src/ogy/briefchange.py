"""The start of a brief for a changed item (decision software/cli/decision/work-brief, answered brief-leads-with-the-change; design 3.6):
what moved, by field, input or proof, from the entry's built line and what it is now (`built.moved`); old and new where the line
keeps them (a hash for a field or an input, the item itself for a proof); the code a `src` link names, as it is now; what a change
marks (`ogy.marks.reach`, the one reach); and what clears the item. Each line is a row of the brief: part, field, address, what it says.
Everything is computed from the line, the knowledge base and the repository; nothing is stored."""

from typing import TYPE_CHECKING

from ogy import built, evidence
from ogy.marks import origins, waits_for
from ogy.receipts import Status

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from ogy.model import Address
    from ogy.receipts import Work
    from ogy.snapshot import Snapshot

type Row = tuple[str, str, str, str]

__all__ = ["LEADS", "lead", "removed_rows"]

LEADS = frozenset({Status.CHANGED, Status.RECHECK, Status.CODE_CHANGED, Status.DOC_CHANGED, Status.REMOVED})
CLEARS_REMOVED = "nothing clears it yet: the command that deletes a removed entry's line (design 3.4, `ogy built --removed`) is not built"
SHOWN = 160  # characters of a value or a symbol's first line shown


def _short(value: object) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= SHOWN else text[: SHOWN - 1] + "…"


def _field(snapshot: Snapshot, line: built.Line, address: Address, name: str) -> Row:
    field = name.removeprefix("own.")
    old, new = line.own.get(field), snapshot.parts(address).own.get(field)
    value = snapshot.entries[address].fields.get(field)
    now = f"; now: {_short(value)}" if value not in (None, "", [], {}) else ""
    change = "added" if old is None else "gone" if new is None else "changed"
    was = f"{change}: was {old or '-'}, now {new or '-'}"
    return ("change", f"field {field}", str(address), f"{was} (hashes; the old text: `ogy history`){now}")


def _input(snapshot: Snapshot, record: Mapping[str, built.Line], address: Address, name: str) -> Row:
    key, line = name.removeprefix("input."), record[str(address)]
    old, new = line.inputs.get(key), snapshot.parts(address).inputs.get(key)
    found = origins(snapshot, address, key)
    shown = ", ".join(str(at) for at in found[:3]) or "an entry now gone"
    waits = waits_for(snapshot, record, address, [name])
    clear = f"waits for {waits}, whose own change is not cleared" if waits else "its origin is in order"
    return ("change", f"input {key}", shown, f"what it reads moved: was {old or '-'}, now {new or '-'}; {clear}")


def _some(items: Sequence[str], limit: int = 3) -> str:
    return ", ".join([*items[:limit], *([f"and {len(items) - limit} more"] if len(items) > limit else [])]) or "-"


def _proofs(snapshot: Snapshot, line: built.Line, address: Address) -> Row:
    now = set(snapshot.parts(address).proofs)
    dropped, added = sorted(set(line.proofs) - now), sorted(now - set(line.proofs))
    return ("change", "proofs", str(address), f"dropped: {_some(dropped)}; added: {_some(added)}")


def _clears(snapshot: Snapshot, address: Address, status: Status | str, names: Sequence[str]) -> Row:
    if status == Status.CHANGED:
        what = (
            "a green run in which its own test or place moved with it (`just stamp`), or a statement: "
            f'`ogy stamp {address} --seen {snapshot.build_hash(address)} --did|--nothing "<why>" --where <who>`'
        )
    elif status == Status.RECHECK:
        waits = next((name for name in names if name.startswith("input.")), "")
        what = "a green run (`just stamp`)" + (", once the entry it reads has cleared its own change" if waits else "")
    elif status == Status.CODE_CHANGED:
        what = "change the entry to match the code, then a green run: a run never writes a moved `src` receipt alone"
    elif status == Status.DOC_CHANGED:
        what = "read the section as it is now, change the entry to match it, then a green run"
    else:
        what = CLEARS_REMOVED
    return ("clears", str(status), str(address), what)


def _sourced(snapshot: Snapshot, read: evidence.Read | None, item: Work) -> list[Row]:
    """The `src` link that moved, and the code as it is now (a document: that the section moved)."""
    link = item.note
    parsed = evidence.parse_link(link, snapshot.ontology.declared.evidence)
    if not isinstance(parsed, evidence.Link):
        return [("change", "src", link, "it moved since the entry was captured")]
    text = read(parsed.path, parsed.rev) if read is not None else None  # no reader: the knowledge-base part only (a tracker task)
    now = evidence.symbol_text(text, parsed.fragment) if text is not None and item.status == Status.CODE_CHANGED else None
    first = f"; now: {_short(now)}" if now else ""
    return [("change", "src", link, f"the {'code' if item.status == Status.CODE_CHANGED else 'section'} it was captured from moved{first}")]


def lead(
    snapshot: Snapshot, record: Mapping[str, built.Line], read: evidence.Read | None, address: Address, work: Sequence[Work]
) -> list[Row]:
    """The rows that open the brief of an entry with a change on it (a status in `LEADS`): what moved, and what clears it. Empty for
    an entry with none. `read` None: no code text, so the rows are the knowledge base's part (a tracker task)."""
    items = [item for item in work if item.address == str(address) and item.status in LEADS]
    line, rows, clears = record.get(str(address)), list[Row](), list[Row]()
    for item in items:
        status = Status(item.status)
        names: list[str] = built.moved(line, snapshot.parts(address)) if line is not None else []
        if status in (Status.CODE_CHANGED, Status.DOC_CHANGED):
            rows += _sourced(snapshot, read, item)
        elif line is None or not names:
            rows.append(("change", "moved", str(address), item.note))  # a test whose receipt moved: the note says which
        else:
            rows += [
                _field(snapshot, line, address, name)
                if name.startswith("own.")
                else _input(snapshot, record, address, name)
                if name.startswith("input.")
                else _proofs(snapshot, line, address)
                if name == "proofs"
                else ("change", "everything", str(address), "a line of the old format holds one hash: run `ogy migrate`")
                for name in names
            ]
        clears.append(_clears(snapshot, address, status, names))
    return [*rows, *clears]


def removed_rows(record: Mapping[str, built.Line], work: Sequence[Work], text: str) -> list[Row]:
    """The brief of an entry that is gone and whose line is not: why it went (the removal ledger's words), what the line still names."""
    line = record[text]
    held = ", ".join([*line.proofs, *line.sourced]) or "nothing"
    why = next((item.note for item in work if item.address == text and item.status == Status.REMOVED), "")
    return [
        ("entry", "removed", text, "the entry is gone; its built line is not"),
        ("change", "removed", text, why or "no ledger item"),
        ("change", "line", text, f"it still names: {held}"),
        ("clears", "removed", text, CLEARS_REMOVED),
    ]
