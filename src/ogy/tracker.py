"""The work left as items a tracker can hold (decision software/cli/decision/work-to-tracker, answered print-and-runner;
decision software/ontology/decision/delivery-record, answered tracker-names-the-entry;
decision product/inspection/decision/text-rows-grouped, answered per-check).

One item per address in the work left: its key is the address, its body what `ogy work <address>` prints (the work of an address
whose entry is gone: its note). The tracker holds the key (its external ref, decision product/inspection/decision/task-identity,
answered external-ref) and marks a change by a fingerprint over title and body, which the runner computes; the item has no mark of
its own. Every item carries the label the sync puts on its tasks, read from the enum `product/inspection/enum/task-label` at the
commit read (decision product/inspection/decision/task-labelled, answered label-kb), never written in code. ogy talks to no tracker:
a runner outside ogy reads these items and creates, rewrites or closes the tracker's own. Computed, never stored.

An answered decision whose answer in force is by an answer has an item too, keyed `decision:<address>` (decision
software/cli/decision/decision-items-close, answered external-ref-key): it is `owed` unless a kind file cites the decision with
`because`. The sync never creates one (the session that records the answer opens it); it rewrites one whose answer changed and closes
one no longer owed.

A row of a text check (`ogy.textwork.TEXT_CHECKS`) is no entry's item: one item per check, keyed `check:<status>`, lists every
entry the check flags with the row's detail. An entry keeps an item only for its other statuses.

Built here: decision product/inspection/decision/text-rows-grouped.
"""

import json
from dataclasses import asdict, dataclass, replace

from ogy.brief import brief, rows, sentence
from ogy.render import render_brief
from ogy.settle import decisions
from ogy.textwork import TEXT_CHECKS
lazy from ogy.built import Line
lazy from ogy.receipts import Status, Work
lazy from ogy.snapshot import Snapshot

__all__ = ["DECISION_KEY", "LABEL_ENUM", "TEXT_CHECKS", "Item", "Wanted", "items", "items_json", "label_of"]

DECISION_KEY = "decision:"  # the key prefix of a task named by an answered decision
LABEL_ENUM = "product/inspection/enum/task-label"  # where the sync's label is read from (rule task-label-is-a-value)


@dataclass(frozen=True)
class Item:
    key: str
    title: str
    body: str
    labels: tuple[str, ...] = ()
    owed: bool = True  # False: the work is done and the task closes


@dataclass(frozen=True)
class Wanted:
    """What a runner reads: the label of the sync's tasks ("" when the knowledge base names none) and every item."""

    label: str
    items: list[Item]


def label_of(snapshot: Snapshot) -> str:
    """The one member of the enum `product/inspection/enum/task-label`; "" when the knowledge base has no such enum."""
    address = snapshot.resolve(LABEL_ENUM)
    if address is None:
        return ""
    members = snapshot.entries[address].fields.get("members")
    if not isinstance(members, list) or len(members) != 1 or not isinstance(members[0], str) or not members[0].strip():
        msg = f"{LABEL_ENUM} must name exactly one member, the label of the sync's tasks; it has {members!r}"
        raise ValueError(msg)
    return members[0]


def _checks(work: list[Work]) -> list[Item]:
    by_check: dict[str, list[Work]] = {}
    for row in work:
        by_check.setdefault(str(row.status), []).append(row)
    found = []
    for status, rows_of in sorted(by_check.items()):
        lines = sorted(f"{row.address}: {row.note}" for row in rows_of)
        entries = len({row.address for row in rows_of})
        title = f"{status}: {entries} {'entry' if entries == 1 else 'entries'}"
        found.append(Item(f"check:{status}", title, "\n".join([title, *lines])))
    return found


def _with_criterion(item: Item) -> Item:
    """The section a tracker may require of a task it is made with (bd's lint refuses a new task without `## Acceptance Criteria`)
    and that tells a person when it is done: the key has left the work list."""
    return replace(item, body=f"{item.body}\n\n## Acceptance Criteria\nogy work no longer lists {item.key}")


def _decided(snapshot: Snapshot, cited: frozenset[str]) -> list[Item]:
    """One item per decision answered with an option; done once a kind file cites it (`cited`: the addresses named as `because`)."""
    found = []
    for decision in decisions(snapshot):
        force = decision.in_force
        if force is None or not force.by_answer:
            continue
        address = str(decision.address)
        option = snapshot.resolve(f"{address}/{decision.names.option}/{force.option}")
        label = sentence(snapshot, option) if option else ""
        body = f"Answered decision {address} (option {force.option}): {label}"
        found.append(
            Item(f"{DECISION_KEY}{address}", f"Build {address.rsplit('/', 1)[-1]}: {force.option}", body, owed=address not in cited)
        )
    return found


def items(snapshot: Snapshot, work: list[Work], record: dict[str, Line], cited: frozenset[str] = frozenset()) -> list[Item]:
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
            found.append(Item(text, f"{', '.join(statuses)}: {text}", note))
            continue
        says = sentence(snapshot, address)
        text_brief = "\n".join(render_brief(rows(snapshot, brief(snapshot, address, work, record, read=None, old_text=None, every=every))))
        title = f"{', '.join(statuses)}: {text}" + (f" ({says[:80]})" if says else "")
        found.append(Item(text, title, text_brief))
    label = label_of(snapshot)
    wanted = [*(_with_criterion(item) for item in [*found, *_checks(texts)]), *_decided(snapshot, cited)]
    return sorted([replace(item, labels=(label,) if label else ()) for item in wanted], key=lambda item: item.key)


def items_json(wanted: Wanted) -> list[str]:
    """The label and the items as one JSON object, for a runner to read."""
    return [json.dumps({"label": wanted.label, "items": [asdict(item) for item in wanted.items]}, indent=1)]
