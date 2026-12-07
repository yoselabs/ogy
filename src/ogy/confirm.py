"""`ogy stamp --confirm <address> --seen <token> --where <who>`: a mind's word that an entry still says what its cited code does.

Nothing else writes a `code:` receipt whose body differs from the stored one: a run of the tests, a statement and a paired write
keep the stored receipts. This verb re-reads the entry's current `src`, replaces the `code:` receipts of its line (the document and
proof receipts stay), writes a valid capture for each, records who confirmed it on the line, and prints each receipt it replaced,
old -> new, so the confirmation is never silent and lands in the commit's diff. `--seen` is the token of the entry's text and those pairs
(`ogy.confirmed`), so an edit of the code or of the entry after the row was read makes it stale. A citation the line holds no receipt
for is recorded, and a receipt of a place the entry no longer cites is dropped, each printed. A citation that names no place, or
several, refuses it.

Built here: decision software/checks/decision/moved-citation-found, answered repoint-exact.
"""

import dataclasses
from typing import TYPE_CHECKING

from ogy import built, captured, confirmed, evidence
from ogy.verdict import NotFoundError, RefusalError
from ogy.writes import locked

if TYPE_CHECKING:
    from ogy.target import Target

__all__ = ["confirm"]


def _why(link: str, text: str | None) -> str:
    found = evidence.lookup(text, *link.removeprefix("code:").partition("#")[::2]) if text is not None else None
    return found.why if found is not None and found.why else "it names no place"


def confirm(target: Target, text: str, *, seen: str, where: str) -> list[str]:
    """Replace the `code:` receipts of one entry's line with the code as it reads now, record the citations the line holds no receipt for
    and drop the receipts of places the entry no longer cites (`code:` and document both); the lines that say each one. Raises
    NotFoundError for an address that is no tracked entry with a line, RefusalError for a stale `--seen`, a worktree-less target or a
    citation that names no single place. The read, the check of `--seen` and the write are one hold of the write lock."""
    if target.rev != ".":
        raise RefusalError(["a confirm writes the worktree: it takes no --rev"])
    with locked(target, "confirm"):
        source, snapshot = target.read()
        address = snapshot.resolve(text)
        if address is None or not snapshot.tracked(address):
            raise NotFoundError([f"{text} is no tracked entry: only an entry with a built line is confirmed"])
        old = built.read_source(source)[0].get(str(address))
        if old is None or old.legacy:
            raise RefusalError([f"{address} has no built line (or one of the old format): stamp it first, there is nothing to confirm"])
        found = confirmed.pairs(snapshot, address, old, source.repo_file)
        if (now := confirmed.token(snapshot, address, found)) != seen:
            raise RefusalError([f"{address}: the code changed since you saw token {seen}; it is {now} now: read the row again"])
        cited = set(confirmed.evidence_links(snapshot, address))
        refused = [
            f"{link}: {_why(link, source.repo_file(link.removeprefix('code:').partition('#')[0]))}"
            for link in cited
            if found[link][1] is None
        ]
        if refused:
            raise RefusalError([f"{address}: name one place for each citation first (`ogy put`), then confirm:", *refused])
        schemes, holds = snapshot.ontology.declared.evidence, captured.head_of(target.repo)
        sourced = {link: hash_ for link, hash_ in old.sourced.items() if link not in found}  # a held document receipt stays
        keep = {link: text for link, text in old.captured.items() if link in sourced}
        who = {link: name for link, name in old.confirmed.items() if link in cited}
        said = []
        for link, (was, now_hash) in found.items():
            if link not in cited:
                said.append(f"dropped {address} {link}: {was} (the entry no longer cites it)")
                continue
            sourced[link] = now_hash or ""
            if (capture := captured.of(link, source.repo_file, schemes, holds)) is not None:
                keep[link] = capture.text
            if was != now_hash:
                said.append(f"confirmed {address} {link}: {was or '(not recorded)'} -> {now_hash} (by {where})")
                who[link] = where
        line = dataclasses.replace(old, sourced=sourced, captured=keep, confirmed=who)
        if line != old:
            built.stamp(target.repo / target.kb, snapshot.entries[address].path, str(address), line)
    return said or [f"{address}: nothing to confirm, every code receipt of its src is the one read now"]
