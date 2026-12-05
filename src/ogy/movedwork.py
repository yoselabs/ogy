"""The work rows of a code citation that resolves to nothing, and the re-point of one whose body moved unchanged.

`ogy work`, `ogy check` and the agent hook only read: they say what is wrong and never write (a read holds the read lock, and a tool
that says it changes nothing must change nothing). `ogy work` tells "cited code gone" (the place is not there) from "code changed
since captured" (it is there with another body) and from a citation that names several places (not gone: ambiguous). A gone
citation is searched for (`ogy.moved`): one place that is the same body and new is an exact move, a row that says `ogy stamp`
applies it; `ogy stamp`, the write that refreshes the built lines, re-points it (`repoint`) and prints each one, so a re-point is
never silent and lands in the commit's diff. A place of the same name or context with another body is a proposal, a row that names
what clears it; several places, or none, are a row for hands.

Built here: decision software/checks/decision/moved-citation-found, answered repoint-exact.
"""

import dataclasses
from typing import TYPE_CHECKING

from ogy import built, captured, evidence, moved, put, seen
from ogy.declared import Reader
from ogy.model import link_values
from ogy.receipts import SEPARATOR, Status, Work, link_of
from ogy.writes import locked

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

    from ogy.snapshot import Snapshot
    from ogy.source import Source
    from ogy.target import Target


def describe(address: str, link: str, found: moved.Move) -> str:
    """What the search found for a gone citation of an entry, and what clears the row."""
    where = f"searched {found.searched}"
    if found.kind == moved.EXACT:
        place = found.found[0]
        return f"exact move: {link} -> {place}, the same body and new there; `ogy stamp` applies it for {address}; {where}"
    if found.kind == moved.PROPOSED:
        place = found.found[0]
        how = found.why or "the same name or context, another body"
        clears = f"clears when the src of {address} names {place} (`ogy put`; `just stamp` records it) or when {link} is back"
        return f"proposed {place}: {how}; {clears}; {where}"
    several = f"{len(found.found)} places match ({', '.join(found.found)}): name the one" if found.found else "no place matches"
    return f"{several}; {where}"


def _say(item: Work, found: moved.Move) -> Work:
    """The row of a gone citation with what the search found."""
    link, text = link_of(item), describe(item.address, link_of(item), found)
    status = Status.CODE_MOVED if found.kind in {moved.EXACT, moved.PROPOSED} else item.status
    return dataclasses.replace(item, status=status, note=f"{link}{SEPARATOR}{text}", link=link)


def citations(snapshot: Snapshot) -> dict[str, list[str]]:
    """Every code citation of the knowledge base (an entry's `src` or `proof`), each with the addresses that name it."""
    roles, schemes = snapshot.ontology.roles, snapshot.ontology.declared.evidence
    found: dict[str, list[str]] = {}
    for address, entry in snapshot.entries.items():
        for field in (roles.src, roles.proof):
            for link in link_values(entry.fields.get(field)):
                parsed = evidence.parse_link(link, schemes)
                if isinstance(parsed, evidence.Link) and parsed.reads is Reader.SYMBOL and str(address) not in found.get(link, []):
                    found.setdefault(link, []).append(str(address))
    return found


def gone(snapshot: Snapshot, source: Source) -> list[str]:
    """The code citations that name no place now (any entry, a built line or none). One that names several places is not gone: it is
    ambiguous (`Status.CODE_SEVERAL`), and nothing is searched for it."""
    schemes = snapshot.ontology.declared.evidence
    found = {link: evidence.lookup_of(link, source.repo_file, schemes) for link in citations(snapshot)}
    return [link for link, got in found.items() if got is not None and got.place is None and not got.several]


def _known(record: Mapping[str, built.Line], link: str) -> tuple[str, captured.Capture | None]:
    """The body hash a built line stored for a citation (any entry's, as `sourced` or as the receipt of a place proof) and its capture."""
    for line in record.values():
        if link in line.sourced or link in line.proofs:
            stored = line.captured.get(link)
            return line.sourced.get(link) or line.proofs[link], captured.parse(stored) if stored else None
    return "", None


def finder(target: Target, source: Source) -> moved.Finder:
    """The search of one run: every citation asked of it is answered from the same reads, here and in the hook alike."""
    return moved.Finder(target.repo, source.repo_file, source.repo_paths, target.rev)


def searched(search: moved.Finder, record: Mapping[str, built.Line], links: Iterable[str]) -> dict[str, moved.Move]:
    """The search of each citation in `links` (once, however many entries name it). No stored hash: only a place of the same name."""
    found: dict[str, moved.Move] = {}
    for link in dict.fromkeys(links):
        body, stored = _known(record, link)
        found[link] = search.search(link, body, stored)
    return found


def proposals(target: Target, source: Source, record: Mapping[str, built.Line]) -> Callable[[str], tuple[str, ...]]:
    """`proposed(link)`: the places the search proposes for a gone citation (an exact move or a proposal), none for anything else;
    one search of the run answers every ask."""
    search = finder(target, source)

    def proposed(link: str) -> tuple[str, ...]:
        move = searched(search, record, [link])[link]
        return move.found if move.kind in {moved.EXACT, moved.PROPOSED} else ()

    return proposed


def explain(rows: list[Work], found: Mapping[str, moved.Move]) -> list[Work]:
    """`rows` with each gone citation's row saying what the search found."""
    return [_say(item, found[link_of(item)]) if item.status == Status.CODE_GONE and link_of(item) in found else item for item in rows]


def explained(target: Target, source: Source, record: Mapping[str, built.Line], rows: list[Work]) -> list[Work]:
    """What `ogy work` shows: `rows` with every gone citation searched for."""
    links = [link_of(item) for item in rows if item.status == Status.CODE_GONE]
    return explain(rows, searched(finder(target, source), record, links)) if links else rows


def repoint_all(target: Target, loaded: tuple[Source, Snapshot]) -> list[str]:
    """Search for every gone citation of the worktree and re-point the exact moves (`ogy stamp`, a write); the lines it printed, none
    for a commit read."""
    source, snapshot = loaded
    if target.rev != ".":
        return []
    record = built.read_source(source)[0]
    links = gone(snapshot, source)
    return repoint(target, searched(finder(target, source), record, links)) if links else []


def _renamed(items: object, old: str, new: str) -> list[str] | None:
    """The citations of a field with `old` written as `new`; None when it holds no `old`."""
    values = list(link_values(items))
    return [new if value == old else value for value in values] if old in values else None


def _swap(table: Mapping[str, str], old: str, new: str) -> dict[str, str]:
    return {(new if key == old else key): value for key, value in table.items()}


def _line(line: built.Line, old: str, new: str, now: captured.Capture | None) -> built.Line:
    """The built line with the receipts of `old` kept under `new` (the body is the same) and the capture of the new place."""
    fresh = {new: now.text} if now is not None else {}
    swapped = dataclasses.replace(line, sourced=_swap(line.sourced, old, new), proofs=_swap(line.proofs, old, new))
    return dataclasses.replace(swapped, captured={**_swap(line.captured, old, new), **fresh})


def repoint(target: Target, found: Mapping[str, moved.Move]) -> list[str]:
    """Re-point every citation that moved with the same body, in each entry that names it (`src` and `proof`) and in each built line
    that holds it, and say each one: a re-point is never silent. Only a worktree is written; a commit is read, never changed."""
    if target.rev != ".":
        return []
    said: list[str] = []
    for old, move in found.items():
        if move.kind == moved.EXACT and (done := _repoint(target, old, move.found[0])):
            said.append(f"re-pointed {', '.join(done)}: {old} -> {move.found[0]} (the same body; searched {move.searched})")
    return said


def _repoint(target: Target, old: str, new: str) -> list[str]:
    """One citation's re-point: the put of every entry that names it, then their built lines. The addresses changed."""
    source, snapshot = target.read()
    roles = snapshot.ontology.roles
    records: list[Mapping[object, object]] = []
    where: dict[str, str] = {}  # address -> the file its built line is in
    for address in citations(snapshot).get(old, []):
        at = snapshot.resolve(address)
        if at is None or at not in snapshot.entries:
            continue
        entry, fields = snapshot.entries[at], dict[str, list[str]]()
        for field in (roles.src, roles.proof):
            if (changed := _renamed(entry.fields.get(field), old, new)) is not None:
                fields[field] = changed
        records.append({"address": address, "seen": seen.shown_print(snapshot, at), **fields})
        where[address] = entry.path
    if not records:
        return []
    with locked(target, "repoint"):
        put.put(target, records)
    kb, schemes = target.repo / target.kb, snapshot.ontology.declared.evidence
    now = captured.of(new, source.repo_file, schemes, captured.head_of(target.repo))
    for address, path in where.items():
        line = built.read(kb, path).get(address)
        if line is not None and (old in line.sourced or old in line.proofs or old in line.captured):
            with locked(target, "repoint"):
                built.stamp(kb, path, address, _line(line, old, new, now))
    return list(where)
