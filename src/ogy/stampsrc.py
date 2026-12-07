"""What a stamping run keeps of the code a line cites: the stored `src` receipts, the captures, and what it says of a capture it gave
a commit. No writer but `ogy stamp --confirm` (`ogy.confirm`) replaces a `code:` receipt (rule software/checks/rule/moved-citation-found).

Built here: decision software/checks/decision/moved-citation-found, answered repoint-exact.
"""

import dataclasses
from typing import TYPE_CHECKING

from ogy import built, captured, evidence

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["captures", "inherit", "notes", "sources"]


def sources(old: built.Line, new: built.Line) -> tuple[dict[str, str], dict[str, str]]:
    """The `sourced` and `captured` of a line written from `new` over the stored `old`. No write but `ogy stamp --confirm` replaces
    a receipt: every citation the line holds keeps its stored receipt, whatever the entry names now (respelling a citation, naming
    another place, dropping it and naming it again change nothing). A citation the line does not hold takes its receipt only when
    the entry still names every one the line holds (a plain addition); with one renamed or dropped nothing is adopted, so a gone
    citation re-named by hand is never cleared by a run. A capture is kept, and a citation without one (or one that names no commit)
    gets it now when its body is the stored one."""
    sourced = dict(old.sourced)
    if set(old.sourced) <= set(new.sourced):
        sourced |= {link: hash_ for link, hash_ in new.sourced.items() if link not in old.sourced}
    kept = {link: text for link, text in old.captured.items() if link in old.sourced}
    for link, text in new.captured.items():
        if sourced.get(link) == new.sourced.get(link) and (
            link not in kept or (not captured.parse(kept[link]).commit and captured.parse(text).commit)
        ):
            kept[link] = text
    return sourced, kept


def inherit(prior: built.Line | None, new: built.Line) -> built.Line:
    """`new` with the `src` receipts of the line `prior` stored for the citations they share (`_sources`), and who confirmed them:
    a line written fresh (a paired write, a statement, an entry whose line a red run deleted) copies them forward."""
    if prior is None or prior.legacy:
        return new
    sourced, kept = sources(prior, new)
    confirmed = {link: who for link, who in prior.confirmed.items() if link in sourced}
    return dataclasses.replace(new, sourced=sourced, captured=kept, confirmed=confirmed)


def captures(old: built.Line, made: built.Line, read: evidence.Read) -> dict[str, str]:
    """The captures of a line with those it lacks added, those that name no commit given one once HEAD holds the stored body, and
    those whose commit does not hold the stored body repaired (the capture of the body read now when that is the stored one, else the
    context alone). A capture is never written for a body that is not the stored one."""
    kept = dict(old.captured)
    for link, hash_ in old.sourced.items():
        fresh = made.captured.get(link) if made.sourced.get(link) == hash_ else None
        have = captured.parse(kept[link]) if link in kept else None
        if have is None:
            kept |= {link: fresh} if fresh else {}
        elif not captured.holds_body(have, link, hash_, read):
            kept[link] = fresh or captured.Capture(have.context).text
        elif not have.commit and fresh and captured.parse(fresh).commit:
            kept[link] = fresh
    return kept


def notes(record: Mapping[str, built.Line], written: Mapping[str, built.Line]) -> list[str]:
    """What the written lines did to a capture the line already held: `filled` (it named no commit, and HEAD holds the code now) or
    `repaired` (its commit did not hold the body it was stored with), from every writer alike."""
    said: list[str] = []
    for text, line in written.items():
        old = record.get(text)
        for link, kept in (old.captured if old is not None else dict[str, str]()).items():
            then, now = captured.parse(kept), captured.parse(line.captured[link]) if link in line.captured else None
            if now is not None and now.commit != then.commit:
                how = (
                    "filled: it names commit" if not then.commit else f"repaired: its commit {then.commit} did not hold its body, it names"
                )
                said.append(f"capture {how} {now.commit} {text} {link}")
    return said
