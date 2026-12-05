"""A statement: a mind's word that a change was built, or that none was needed, for an entry whose fields moved and whose own test or
place did not move with it (decision software/ontology/decision/built-line-writer, answered pairs-or-statement; design 3.4).

`ogy stamp <address> --seen <hash> --did|--nothing "<words>" --where <who>` writes the entry's line as it is now with `how: stated` and
the words, and every statement is listed (`listed`, printed by `ogy dropped`): the owner may veto it. A statement clears a change only:
never an `unbuilt` entry (it has no old value), never a recheck (a green run clears it) and never a `code changed`.
`--via <builder>` adds one checked fact and is still listed: the named builder's own test or place moved since its line.
The program cannot check that the edit was about this change."""

import dataclasses
from typing import TYPE_CHECKING

from ogy import built, captured
from ogy.marks import reach
from ogy.reach import passes
from ogy.stamping import line_of
from ogy.stampsrc import inherit
from ogy.verdict import NotFoundError, RefusalError
from ogy.writes import Clock, locked, utc_now

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy import evidence
    from ogy.model import Address
    from ogy.snapshot import Snapshot
    from ogy.target import Target

__all__ = ["DID", "NOTHING", "listed", "state"]

DID, NOTHING = "did", "nothing"


def listed(record: Mapping[str, built.Line]) -> tuple[str, ...]:
    """One line per statement the built record holds: it leaves the list when a green run writes the entry's line again."""
    return tuple(
        f'{address}: {line.stated["flag"]} "{line.stated["said"]}" ({line.stated["where"]}, {line.stated["at"]}'
        + (f", via {line.stated['via']}" if "via" in line.stated else ", no checked fact")
        + ")"
        for address, line in sorted(record.items())
        if line.stated
    )


def _refusal(line: built.Line | None, names: list[str], address: str, *, proved: bool, flag: str) -> list[str]:
    if line is None:
        return [f"{address} has no built line: it is unbuilt, and a statement has no old value to say anything about"]
    if line.legacy:
        return [f"{address} has a line of the old format: run `ogy migrate` first"]
    if not built.owns(names):
        moved = ", ".join(names) or "nothing"
        return [
            f"{address} has no change of its own to state ({moved} moved): a statement clears a change, never a recheck or a code change"
        ]
    if proved and flag == DID:
        return [f"{address} has a proof: its change clears when its test moves with it, or by --nothing (it needs no work)"]
    return []


def _checked_builder(snapshot: Snapshot, record: Mapping[str, built.Line], read: evidence.Read, via: str, address: Address) -> str:
    """What `--via` checks: the named builder reads the entry (`ogy.marks.reach`: directly, or through carried entries), needs a proof,
    has a line, and one of its proof receipts moved since that line."""
    builder = snapshot.resolve(via)
    if builder is None or builder == address:
        raise NotFoundError([f"--via {via} is no other entry of the knowledge base"])
    marked = reach(snapshot, address)
    if builder not in marked.marked:
        found = ", ".join(map(str, marked.builders[:3])) or "none"
        raise RefusalError([f"--via {builder}: it does not read {address}, directly or through carried entries; its builders: {found}"])
    old = record.get(str(builder))
    if not snapshot.needs_proof(builder) or old is None or old.legacy:
        raise RefusalError([f"--via {builder}: it needs a test or a place of its own and a line, to have one that moved"])
    if all(old.proofs.get(item) == receipt for item, receipt in line_of(snapshot, read, builder).proofs.items()):
        raise RefusalError([f"--via {builder}: its test and place have not moved since its line"])
    return str(builder)


def state(
    target: Target,
    text: str,
    *,
    seen: str,
    flag: str,
    said: str,
    where: str,
    at: str | None = None,
    via: str | None = None,
    now: Clock = utc_now,
) -> built.Line:
    """Read the line, check and write the statement under one hold of the write lock. Raises NotFoundError for an address that is no
    entry, RefusalError otherwise."""
    if not said.strip():
        raise RefusalError(["said is one line: your words for what was done or why nothing was needed"])
    with locked(target, "stamp"):  # the line read, the checks and the write are one hold: what was read cannot move under them
        source, snapshot = target.read()
        address = snapshot.resolve(text)
        if address is None or not snapshot.tracked(address):
            raise NotFoundError([f"{text} is no tracked entry: only an entry with a built line takes a statement"])
        record, _ = built.read_source(source)
        old, parts = record.get(str(address)), snapshot.parts(address)
        names = [] if old is None or old.legacy else built.moved(old, parts)
        if snapshot.needs_proof(address) and not snapshot.parts(address).proofs:
            raise RefusalError([f"{address} needs a proof and names none: it is unbuilt, so nothing was built to state"])
        if refused := _refusal(old, names, str(address), proved=snapshot.needs_proof(address), flag=flag):
            raise RefusalError(refused)
        if via is not None and not passes(snapshot.kind_of(address)):
            raise RefusalError([f"--via names the builder of a carried entry; {address} is not one (its own test or place is its witness)"])
        if snapshot.build_hash(address) != seen:
            raise RefusalError([f"{address} changed since you saw hash {seen}; it is {snapshot.build_hash(address)} now: read it again"])
        stated = {"flag": flag, "said": " ".join(said.split()), "where": where, "at": at or now().isoformat(timespec="seconds")}
        if via is not None:
            stated["via"] = _checked_builder(snapshot, record, source.repo_file, via, address)
        new = line_of(snapshot, source.repo_file, address, built.STATED, captured.head_of(target.repo))
        prior = old if old is not None else built.tombstones(source).get(str(address), ("", None))[1]  # a red run's receipts
        line = dataclasses.replace(inherit(prior, new), stated=stated)
        built.stamp(target.repo / target.kb, snapshot.entries[address].path, str(address), line)
    return line
