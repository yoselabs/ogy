"""The start of a brief for a changed item (decision software/cli/decision/work-brief, answered brief-leads-with-the-change; design 3.6):
what moved, by field, input or proof, from the entry's built line and what it is now (`built.moved`); old and new where the line
keeps them (a hash for a field or an input, the item itself for a proof); the code a `src` link names, as it is now; what a change
marks (`ogy.marks.reach`, the one reach); and what clears the item. Each line is a row of the brief: part, field, address, what it says.
Everything is computed from the line, the knowledge base and the repository; nothing is stored."""

from typing import TYPE_CHECKING

from ogy import built, confirmed, evidence
from ogy.kindinput import Track
from ogy.marks import origins, waits_for
from ogy.receipts import Status, link_of, what

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from ogy.model import Address
    from ogy.receipts import Work
    from ogy.snapshot import Snapshot

type Row = tuple[str, str, str, str]
type OldText = Callable[
    [Address, Mapping[str, str]], Mapping[str, str]
]  # entry, {field: hash the line holds}: {field: text that hashed so}

__all__ = ["CLEARS", "LEADS", "OldText", "clears", "lead", "removed_rows"]

CLEARS_REMOVED = "nothing clears it yet: the command that deletes a removed entry's line (design 3.4, `ogy built --removed`) is not built"
SHOWN = 160  # characters of a value or a symbol's first line shown


def _short(value: object) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= SHOWN else text[: SHOWN - 1] + "…"


def _field(snapshot: Snapshot, line: built.Line, address: Address, name: str, olds: Mapping[str, str] | None) -> Row:
    field = name.removeprefix("own.")
    old, new = line.own.get(field), snapshot.parts(address).own.get(field)
    value = snapshot.entries[address].fields.get(field)
    now = f"now: {_short(value)}" if value not in (None, "", [], {}) else "now: -"
    change = "added" if old is None else "gone" if new is None else "changed"
    if olds is None:  # the knowledge-base part only: hashes
        return ("change", f"field {field}", str(address), f"{change}: was {old or '-'}, now {new or '-'}; {now}")
    found = olds.get(field)
    was = f"was: {_short(found)}" if found else ("was: -" if old is None else "was: old text not found")
    return ("change", f"field {field}", str(address), f"{change}: {was}; {now}")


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


# what clears each status that opens a brief: one entry for each, so a new status in `LEADS` cannot print a wrong line
CLEARS: dict[Status, str] = {
    Status.CHANGED: "a green run in which its own test or place moved with it (`just stamp`), or a statement: {statement}",
    Status.RECHECK: "a green run (`just stamp`){once}",
    Status.CODE_CHANGED: "a run never writes a moved `src` receipt alone: read that the entry says what its code does, then {confirm}",
    Status.DOC_CHANGED: "read the section as it is now, change the entry to match it, then {finish}",
    Status.NOT_RECORDED: "read that the entry says what the place does, then {confirm} (it records the receipt)",
    Status.UNCITED_RECEIPT: "the entry no longer cites it: {confirm} (it drops the receipt); or `ogy put` the citation back",
    Status.CODE_GONE: "find where the code went and `ogy put` the entry's `src` with it (or restore it), then {confirm}",
    Status.CODE_MOVED: "an exact move: `ogy stamp` re-points it; a proposed place: check it is the same code, `ogy put` it, then {confirm}",
    Status.CODE_SEVERAL: "make the citation name one place (`ogy put` the `src`), or add lines that tell the places apart, then {confirm}",
    Status.REMOVED: CLEARS_REMOVED,
}
LEADS = frozenset(CLEARS)
STATEMENT_ONLY = "a statement only, the entry has no test or place of its own to move with it: {statement}"


def clears(snapshot: Snapshot, address: Address, status: Status, names: Sequence[str], seen: str = "<token>") -> str:
    """What clears an item of this status on this entry. A carried or reason entry has no test or place of its own: for it a change is
    cleared by a statement only (design 3.4)."""
    statement = f'`ogy stamp {address} --seen {snapshot.build_hash(address)} --did|--nothing "<why>" --where <who>`'
    confirm = f"`ogy stamp --confirm {address} --seen {seen} --where <who>` (the token names the code as it reads now)"
    once = ", once the entry it reads has cleared its own change" if any(name.startswith("input.") for name in names) else ""
    own = snapshot.kind_of(address).tracked not in (Track.CARRIED, Track.REASON)
    template = STATEMENT_ONLY if status == Status.CHANGED and not own else CLEARS[status]
    finish = "a green run" if own else f"clear its own change by a statement only: {statement}"
    return template.format(statement=statement, once=once, finish=finish, confirm=confirm)


def _built_at(snapshot: Snapshot, read: evidence.Read | None, address: Address) -> list[Row]:
    """Where it is built: each place the entry names as a proof item (`code:<path>#<symbol>`), with the code there now."""
    if read is None:
        return []
    schemes, found = snapshot.ontology.declared.evidence, list[Row]()
    for item in snapshot.parts(address).proofs:
        parsed = evidence.parse_link(item, schemes) if evidence.is_place(item, schemes) else None
        if not isinstance(parsed, evidence.Link):
            continue
        text = read(parsed.path, parsed.rev)
        found_at = evidence.lookup(text, parsed.path, parsed.fragment).place if text is not None else None
        now = found_at.text if found_at else None
        found.append(("built at", "place", item, _short(now) if now else "not found"))
    return found


def _sourced(snapshot: Snapshot, read: evidence.Read | None, item: Work) -> list[Row]:
    """The `src` link that moved, and the code as it is now (a document: that the section moved)."""
    link = link_of(item)  # a gone or moved citation's note: the citation, then what the search found
    if item.status == Status.NOT_RECORDED:
        return [("change", "src", link, "the entry cites it and its built line holds no receipt for it")]
    if item.status == Status.UNCITED_RECEIPT:
        return [("change", "src", link, "its built line holds a receipt for it and the entry no longer cites it")]
    parsed = evidence.parse_link(link, snapshot.ontology.declared.evidence)
    if not isinstance(parsed, evidence.Link):
        return [("change", "src", link, "it moved since the entry was captured")]
    text = read(parsed.path, parsed.rev) if read is not None else None  # no reader: the knowledge-base part only (a tracker task)
    found_at = (
        evidence.lookup(text, parsed.path, parsed.fragment).place if text is not None and item.status == Status.CODE_CHANGED else None
    )
    now = found_at.text if found_at else None
    first = f"; now: {_short(now)}" if now else ""
    if item.status in (Status.CODE_GONE, Status.CODE_MOVED, Status.CODE_SEVERAL):
        return [("change", "src", link, what(item) or "it is not there now")]
    return [("change", "src", link, f"the {'code' if item.status == Status.CODE_CHANGED else 'section'} it was captured from moved{first}")]


def _olds(snapshot: Snapshot, line: built.Line | None, address: Address, old_text: OldText | None) -> Mapping[str, str] | None:
    """The old text of every field of its own that moved, from one walk of the history; None when no reader of history is given."""
    if old_text is None:
        return None
    moved: list[str] = built.moved(line, snapshot.parts(address)) if line is not None else []
    fields = [name.removeprefix("own.") for name in moved if name.startswith("own.")]
    wanted = {field: line.own[field] for field in fields if line is not None and field in line.own}
    return old_text(address, wanted) if wanted else {}


def lead(
    snapshot: Snapshot,
    record: Mapping[str, built.Line],
    address: Address,
    work: Sequence[Work],
    *,
    read: evidence.Read | None,
    old_text: OldText | None,
) -> list[Row]:
    """The rows that open the brief of an entry with a change on it (a status in `LEADS`): what moved, and what clears it. Empty for
    an entry with none. `read` None: no code text, so the rows are the knowledge base's part (a tracker task)."""
    items = [item for item in work if item.address == str(address) and item.status in LEADS]
    line, rows, cleared = record.get(str(address)), list[Row](), list[Row]()
    olds = _olds(snapshot, line, address, old_text)
    for item in items:
        status = Status(item.status)
        names: list[str] = built.moved(line, snapshot.parts(address)) if line is not None else []
        if status in (
            Status.CODE_CHANGED,
            Status.DOC_CHANGED,
            Status.CODE_GONE,
            Status.CODE_MOVED,
            Status.CODE_SEVERAL,
            Status.NOT_RECORDED,
            Status.UNCITED_RECEIPT,
        ):
            rows += _sourced(snapshot, read, item)
        elif line is None or not names:
            rows.append(("change", "moved", str(address), item.note))  # a test whose receipt moved: the note says which
        else:
            rows += [
                _field(snapshot, line, address, name, olds)
                if name.startswith("own.")
                else _input(snapshot, record, address, name)
                if name.startswith("input.")
                else _proofs(snapshot, line, address)
                if name == "proofs"
                else ("change", "everything", str(address), "a line of the old format holds one hash: run `ogy migrate`")
                for name in names
            ]
        if status == Status.CHANGED:
            rows += _built_at(snapshot, read, address)
        token = (
            confirmed.token(snapshot, address, confirmed.pairs(snapshot, address, line, read))
            if read is not None and line is not None
            else "<token>"
        )
        cleared.append(("clears", str(status), str(address), clears(snapshot, address, status, names, token)))
    return [*rows, *cleared]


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
