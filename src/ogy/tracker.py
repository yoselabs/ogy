"""The work left as items a tracker can hold (decision software/cli/decision/work-to-tracker, answered print-and-runner;
decision software/ontology/decision/delivery-record, answered tracker-names-the-entry;
decision product/inspection/decision/text-rows-grouped, answered per-check).

One item per address in the work left: its key is the address (permanent), its fingerprint the entry's fingerprint now (empty for
an address whose entry is gone), its brief what `ogy work <address>` prints. ogy talks to no tracker: a runner outside ogy reads
these items and creates, rewrites or closes the tracker's own. Computed, never stored.

A row of a text check (`ogy.textwork.TEXT_CHECKS`) is no entry's item: one item per check, keyed `check:<status>`, lists every
entry the check flags with the row's detail, its fingerprint over that list. An entry keeps an item only for its other statuses.

Built here: decision product/inspection/decision/text-rows-grouped.
"""

import json
from dataclasses import asdict, dataclass

from content_digest import digest_text

from ogy.brief import brief, rows, sentence
from ogy.render import render_brief
from ogy.textwork import TEXT_CHECKS
lazy from ogy.built import Line
lazy from ogy.receipts import Status, Work
lazy from ogy.snapshot import Snapshot

__all__ = ["TEXT_CHECKS", "Item", "items", "items_json"]


@dataclass(frozen=True)
class Item:
    key: str
    title: str
    statuses: tuple[str, ...]
    fingerprint: str
    brief: str


def _checks(work: list[Work]) -> list[Item]:
    by_check: dict[str, list[Work]] = {}
    for row in work:
        by_check.setdefault(str(row.status), []).append(row)
    found = []
    for status, rows_of in sorted(by_check.items()):
        lines = sorted(f"{row.address}: {row.note}" for row in rows_of)
        entries = len({row.address for row in rows_of})
        title = f"{status}: {entries} {'entry' if entries == 1 else 'entries'}"
        found.append(Item(f"check:{status}", title, (status,), digest_text("\n".join(lines)), "\n".join([title, *lines])))
    return found


def items(snapshot: Snapshot, work: list[Work], record: dict[str, Line]) -> list[Item]:
    every = work
    texts = [row for row in work if str(row.status) in TEXT_CHECKS]
    # a recheck is a line of the change that causes it, never a task of its own (decision product/inspection/decision/recheck-is-a-task)
    work = [row for row in work if str(row.status) not in TEXT_CHECKS and row.status != Status.RECHECK]
    by_address: dict[str, list[Work]] = {}
    for row in work:
        by_address.setdefault(row.address, []).append(row)
    found = []
    for text, rows_of in sorted(by_address.items()):
        statuses = tuple(dict.fromkeys(str(row.status) for row in rows_of))
        address = snapshot.resolve(text)
        if address is None or address not in snapshot.entries:  # removal work: the entry is gone, its line is not
            note = "; ".join(row.note for row in rows_of if row.note)
            found.append(Item(text, f"{', '.join(statuses)}: {text}", statuses, "", note))
            continue
        says = sentence(snapshot, address)
        text_brief = "\n".join(render_brief(rows(snapshot, brief(snapshot, address, work, record, read=None, old_text=None, every=every))))
        title = f"{', '.join(statuses)}: {text}" + (f" ({says[:80]})" if says else "")
        found.append(Item(text, title, statuses, snapshot.fingerprint(address), text_brief))
    return sorted([*found, *_checks(texts)], key=lambda item: item.key)


def items_json(found: list[Item]) -> list[str]:
    """The items as one JSON array, for a runner to read."""
    return [json.dumps([asdict(item) for item in found], indent=1)]
