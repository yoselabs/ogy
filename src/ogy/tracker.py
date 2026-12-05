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

A task's text opens with what it achieves, why, how and when, then the brief (decision product/inspection/decision/task-body,
answered what-why-how-when; `ogy.brief.story`, `ogy.render.render_task`). A decision's task gets the same head, then `SESSION_MARK`,
then the text its session wrote (the runner keeps that as written). A key the runner holds a task for whose work is gone and whose
entry stands comes back as an item that is not owed, its text as the entry now stands (decision
product/inspection/decision/task-and-work-disagree: the task is refreshed before it closes).

A row of a text check (`ogy.textwork.TEXT_CHECKS`) is no entry's item: one item per check, keyed `check:<status>`, lists every
entry the check flags with the row's detail. An entry keeps an item only for its other statuses.

A recheck (an entry that reads a changed one, `ogy.marks`) is never an item (decision product/inspection/decision/recheck-is-a-task,
answered inside-the-change-task): the task of the change lists the rechecks it caused now (`ogy.marks.caused`), a recheck that goes
red leaves that list and its entry, now unbuilt, is an item of its own, and a task a runner holds for a recheck's key comes back
as an item that is not owed (the work is gone), so it closes.

Built here: decision product/inspection/decision/recheck-is-a-task.
Built here: decision product/inspection/decision/text-rows-grouped.
Built here: decision product/inspection/decision/task-body.
"""

import json
from dataclasses import asdict, dataclass, replace

from ogy.brief import brief, decision_story, rows, sentence, story
from ogy.briefchange import CLEARS_REMOVED, lead
from ogy.render import render_task
from ogy.settle import decisions
from ogy.textwork import TEXT_CHECKS
lazy from ogy.built import Line
lazy from ogy.receipts import Status, Work
lazy from ogy.snapshot import Snapshot

__all__ = [
    "DECISION_KEY",
    "LABEL_ENUM",
    "SESSION_MARK",
    "TEXT_CHECKS",
    "Item",
    "Wanted",
    "acceptance",
    "acceptances",
    "items",
    "items_json",
    "label_of",
]

DECISION_KEY = "decision:"  # the key prefix of a task named by an answered decision
# the last line of the text printed for a decision's task: what follows it is the text its session wrote, which the sync keeps as written
SESSION_MARK = "--- written by the session that opened this task: kept as written ---"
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
        # ACCEPTANCE CALL SITE: pass `acceptance=acceptances(...)[key]` here once the shelf's `Item.acceptance` lands
        found.append(Item(f"check:{status}", title, "\n".join([title, *lines])))
    return found


def _decided(snapshot: Snapshot, cited: frozenset[str]) -> list[Item]:
    """One item per decision answered with an option; done once a kind file cites it (`cited`: the addresses named as `because`)."""
    found = []
    for decision in decisions(snapshot):
        force = decision.in_force
        if force is None or not force.by_answer:
            continue
        address = str(decision.address)
        head = "\n".join(render_task(decision_story(snapshot, decision.address), [])).strip()
        body = f"{head}\n\n{SESSION_MARK}"
        # ACCEPTANCE CALL SITE: pass `acceptance=acceptances(...)[key]` here once the shelf's `Item.acceptance` lands
        found.append(
            Item(f"{DECISION_KEY}{address}", f"Build {address.rsplit('/', 1)[-1]}: {force.option}", body, owed=address not in cited)
        )
    return found


def _done(snapshot: Snapshot, record: dict[str, Line], held: frozenset[str]) -> list[Item]:
    """The text of each key a runner holds a task for whose work is gone and whose entry still exists, as the entry now stands (rule
    product/inspection/rule/task-follows-its-work): `owed` False, so the task is refreshed before it closes. A key naming no entry
    (a removed one, a check) gets none: its task closes as it is."""
    found = []
    for text in sorted(held):
        address = snapshot.resolve(text) if not text.startswith((DECISION_KEY, "check:")) else None
        if address is None or address not in snapshot.entries:
            continue
        says = sentence(snapshot, address)
        gone = brief(snapshot, address, [], record, read=None, old_text=None)
        body = "\n".join(render_task(story(snapshot, gone), rows(snapshot, gone, record), owed=False))
        # ACCEPTANCE CALL SITE: pass `acceptance=acceptances(...)[key]` here once the shelf's `Item.acceptance` lands
        found.append(Item(text, f"{text} ({says[:80]})" if says else text, body, owed=False))
    return found


def _owned(work: list[Work]) -> tuple[list[Work], list[Work]]:
    """Split the work left as the items read it: the rows of text checks (each an item of its `check:<status>`) and the rows an entry's
    own task owns (everything else but a recheck). The one split `items` and `acceptance` both read."""
    texts = [row for row in work if str(row.status) in TEXT_CHECKS]
    # a recheck is a line of the change that causes it, never a task of its own (decision product/inspection/decision/recheck-is-a-task)
    return texts, [row for row in work if str(row.status) not in TEXT_CHECKS and row.status != Status.RECHECK]


def _lines(rows: list[Work]) -> list[str]:
    return list(dict.fromkeys(f"{row.status}" + (f": {row.note}" if row.note else "") for row in rows))


def acceptance(snapshot: Snapshot, key: str, work: list[Work], record: dict[str, Line], cited: frozenset[str] = frozenset()) -> str:
    """The done condition of the task keyed `key`, read from the data and the predicate that decides whether the item is owed (`items`
    calls this with the same `work`, `record` and `cited`): an entry's task is done when `ogy work <key>` lists none of the rows it
    owns (each with its status and note, and what clears a change); a removed entry's, the same with a plain word that nothing clears a
    removed line yet; a decision's, when a kind file cites it; a check's, when that check lists no row. A key whose condition is met
    says so (`Done:`), listing no open row."""
    texts, owned = _owned(work)
    if key.startswith("check:"):
        status = key.removeprefix("check:")
        rows_of = sorted(f"{row.address}: {row.note}" for row in texts if str(row.status) == status)
        if not rows_of:
            return f"Done: `ogy work` lists no `{status}` row."
        return f"Done when `ogy work` lists no `{status}` row: " + "; ".join(rows_of)
    if key.startswith(DECISION_KEY):
        text = key.removeprefix(DECISION_KEY)
        address = snapshot.resolve(text)
        if text in cited:
            return f"Done: a kind file cites {text} as `because` (it is built)."
        found = next((d for d in decisions(snapshot) if d.address == address), None)
        force = found.in_force if found else None
        sets = sorted(at for at, given in (force.sets.items() if force else ()) if given is not None)
        says = f"; the entries its answer sets: {', '.join(sets)}" if sets else ""
        return f"Done when a kind file cites {text} as `because` (built: cite it from the entry it decides){says}"
    address = snapshot.resolve(key)
    mine = [row for row in owned if row.address in {key, str(address)}]
    if not mine:
        return f"Done: `ogy work {key}` lists no work."
    owed = _lines(mine)
    if address is None or address not in snapshot.entries:
        owed.append(CLEARS_REMOVED)
    else:
        rows = lead(snapshot, record, address, owned, read=None, old_text=None)
        owed += list(dict.fromkeys(f"{status} clears when {says}" for part, status, _, says in rows if part == "clears"))
    return f"Done when `ogy work {key}` lists no work: " + "; ".join(owed)


def items(
    snapshot: Snapshot, work: list[Work], record: dict[str, Line], cited: frozenset[str] = frozenset(), held: frozenset[str] = frozenset()
) -> list[Item]:
    every = work
    texts, work = _owned(work)
    by_address: dict[str, list[Work]] = {}
    for row in work:
        by_address.setdefault(row.address, []).append(row)
    found = []
    for text, rows_of in sorted(by_address.items()):
        statuses = tuple(dict.fromkeys(str(row.status) for row in rows_of))
        address = snapshot.resolve(text)
        if address is None or address not in snapshot.entries:  # removal work: the entry is gone, its line is not
            note = "; ".join(row.note for row in rows_of if row.note)
            # ACCEPTANCE CALL SITE: pass `acceptance=acceptances(...)[key]` here once the shelf's `Item.acceptance` lands
            found.append(Item(text, f"{', '.join(statuses)}: {text}", note))
            continue
        says = sentence(snapshot, address)
        found_brief = brief(snapshot, address, work, record, read=None, old_text=None, every=every)
        text_brief = "\n".join(render_task(story(snapshot, found_brief), rows(snapshot, found_brief, record)))
        title = f"{', '.join(statuses)}: {text}" + (f" ({says[:80]})" if says else "")
        # ACCEPTANCE CALL SITE: pass `acceptance=acceptances(...)[key]` here once the shelf's `Item.acceptance` lands
        found.append(Item(text, title, text_brief))
    label = label_of(snapshot)
    wanted = [*found, *_checks(texts), *_decided(snapshot, cited), *_done(snapshot, record, held - {item.key for item in found})]
    return sorted([replace(item, labels=(label,) if label else ()) for item in wanted], key=lambda item: item.key)


def acceptances(
    snapshot: Snapshot, work: list[Work], record: dict[str, Line], cited: frozenset[str] = frozenset(), held: frozenset[str] = frozenset()
) -> dict[str, str]:
    """The done condition of every item `items` returns, by key: one each, never blank, read from the rows and the `cited` set that
    decide whether the item is owed."""
    return {item.key: acceptance(snapshot, item.key, work, record, cited) for item in items(snapshot, work, record, cited, held)}


def items_json(wanted: Wanted) -> list[str]:
    """The label and the items as one JSON object, for a runner to read."""
    return [json.dumps({"label": wanted.label, "items": [asdict(item) for item in wanted.items]}, indent=1)]
