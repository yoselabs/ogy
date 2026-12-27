"""One answer given twice counts once: whoever brought the two together is told, and nothing fails."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.adapters.clash_words import Telling
from ogy.effective.assignments import effective_answers, given_as, pending_answers
from ogy.storage.git_reader import GitError, brought_together, event_authors

if TYPE_CHECKING:
    from ogy.storage.snapshot import Snapshot

__all__ = ["told"]


def told(snapshot: Snapshot) -> list[str]:
    """A line for each answer given twice that no commit before HEAD held both of: said in the merge, silent from the next
    commit on."""
    root = snapshot.storage_root
    if root is None:
        return []
    standing = (*effective_answers(snapshot), *pending_answers(snapshot))
    twice = [keys for answer in standing if len(keys := given_as(snapshot, answer.id)) > 1]
    if not twice:
        return []
    try:
        new = [keys for keys in twice if brought_together(root, keys)]
        telling = Telling(snapshot, event_authors(root) if new else {})
    except GitError:
        new, telling = twice, Telling(snapshot, {})
    lines = []
    for keys in new:
        card = telling.event(keys[0]).child("choice").text("decision")
        names = " and ".join(dict.fromkeys(map(telling.name, keys)))
        lines.append(
            f'the same answer twice, counted once: "{telling.question(card)}" {telling.label(keys[0]).rstrip(".")} ({names});'
            " nothing to settle\n"
        )
    return lines
