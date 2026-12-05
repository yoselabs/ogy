"""`ogy stamp --confirm <address> --seen <hash> --where <who>`: a mind's word that an entry still says what its cited code does.

Nothing else clears a `code changed since captured`, a citation that was gone and is named by hand, a citation that named several
places and now names one, or a receipt of a citation the entry no longer names: a run of the tests never writes a receipt of code that
moved alone (it would clear a real change unread). This verb re-reads the entry's current `src`, writes the receipts of exactly that
entry's line (and a capture valid for each), and prints each receipt it replaced, old -> new, so the confirmation is never silent and
lands in the commit's diff. A citation that names no place, or several, refuses it: name one place first (`ogy put`).

Built here: decision software/checks/decision/moved-citation-found, answered repoint-exact.
"""

import dataclasses
from typing import TYPE_CHECKING

from ogy import built, captured, evidence
from ogy.model import link_values
from ogy.stamping import line_of
from ogy.verdict import NotFoundError, RefusalError
from ogy.writes import locked

if TYPE_CHECKING:
    from ogy.target import Target

__all__ = ["confirm"]


def _why(link: str, text: str | None) -> str:
    found = evidence.lookup(text, *link.removeprefix("code:").partition("#")[::2]) if text is not None else None
    return found.why if found is not None and found.why else "it names no place"


def confirm(target: Target, text: str, *, seen: str, where: str) -> list[str]:
    """Write the receipts of one entry's line as its `src` reads now; the lines that say each one. Raises NotFoundError for an address
    that is no tracked entry with a line, RefusalError for a stale `--seen` or a citation that names no single place."""
    source, snapshot = target.read()
    address = snapshot.resolve(text)
    if address is None or not snapshot.tracked(address):
        raise NotFoundError([f"{text} is no tracked entry: only an entry with a built line is confirmed"])
    old = built.read_source(source)[0].get(str(address))
    if old is None or old.legacy:
        raise RefusalError([f"{address} has no built line (or one of the old format): stamp it first, there is nothing to confirm"])
    if snapshot.build_hash(address) != seen:
        raise RefusalError([f"{address} changed since you saw hash {seen}; it is {snapshot.build_hash(address)} now: read it again"])
    named = link_values(snapshot.entries[address].fields.get(snapshot.ontology.roles.src))
    new = line_of(snapshot, source.repo_file, address, commit=captured.head_of(target.repo))
    refused = [
        f"{link}: {_why(link, source.repo_file(link.removeprefix('code:').partition('#')[0]))}" for link in named if link not in new.sourced
    ]
    if refused:
        raise RefusalError([f"{address}: name one place for each citation first (`ogy put`), then confirm:", *refused])
    said = [
        f"confirmed {address} {link}: {old.sourced.get(link, '(not recorded)')} -> {new.sourced[link]} (by {where})"
        for link in new.sourced
        if old.sourced.get(link) != new.sourced[link]
    ]
    said += [
        f"dropped {address} {link}: {hash_} (the entry no longer cites it)"
        for link, hash_ in old.sourced.items()
        if link not in new.sourced
    ]
    line = dataclasses.replace(old, sourced=new.sourced, captured=new.captured)
    if line != old:
        with locked(target, "confirm"):
            built.stamp(target.repo / target.kb, snapshot.entries[address].path, str(address), line)
    return said or [f"{address}: nothing to confirm, every receipt of its src is the one read now"]
