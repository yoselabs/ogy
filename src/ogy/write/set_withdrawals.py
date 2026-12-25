"""A rule an answered question sets goes in one write: `withdraw: {reason, set_by}` keeps the owner's answer in force."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from ogy.effective.assignments import effective_answers
from ogy.effective.candidates import without_set
from ogy.entries.batch import BatchMember
from ogy.entries.fingerprints import fingerprint
from ogy.entries.identities import collision_key
from ogy.entries.model import KINDS, Record, Value, record_data, same_literal, shape_error, text_matches, validate_entry
from ogy.entries.records import thaw_value
from ogy.events.history import History
from ogy.events.history_events import read_event
from ogy.events.history_moves import rewritten_content
from ogy.storage.history_write import resolve_history
from ogy.write.mutations import operation_events, reserve_losses

if TYPE_CHECKING:
    from ogy.storage.snapshot import Snapshot

type Rules = dict[str, tuple[str, str]]  # rule address -> (question address, reason)


def listing(value: Value) -> list[Value]:
    return value if isinstance(value, list) else []


def mapping(value: Value) -> dict[str, Value]:
    return value if isinstance(value, dict) else {}


def set_by_requests(batch: Value) -> Rules | None:
    """The withdrawals of a batch whose members carry `set_by`; None when none does. Such a batch stands alone: every member is one."""
    if not isinstance(batch, list) or not any("set_by" in mapping(mapping(item).get("withdraw")) for item in batch):
        return None
    requests: Rules = {}
    for member in batch:
        fields = mapping(mapping(member).get("withdraw"))
        if not (isinstance(member, dict) and set(member) == {"address", "withdraw"} and fields):
            shape_error("a withdraw that names its question stands alone: every member of its batch is one", "withdraw")
        rule, question, reason = member["address"], fields.get("set_by"), fields.get("reason")
        if set(fields) != {"reason", "set_by"} or not (isinstance(reason, str) and reason.strip() and isinstance(question, str)):
            shape_error("a withdraw that names its question carries a reason and set_by: decision/<question>", "withdraw")
        for address in (rule, question):
            kind, _, identity = str(address).partition("/")
            if kind not in KINDS or kind == "area" or not text_matches(identity, "id"):
                shape_error(f"invalid address {address}: expected kind/id", "withdraw")
        if rule == question or str(rule) in requests:
            shape_error(f"{rule} is withdrawn once, and not by itself", "withdraw")
        requests[str(rule)] = (question, reason.strip())
    return requests


def setting_questions(snapshot: Snapshot, rule: str) -> list[str]:
    """The questions whose answer in force picked an option that sets the rule."""
    return sorted({answer.decision for answer in effective_answers(snapshot) if rule in mapping(thaw_value(answer.option.sets()))})


def sets_rule(entry: Record, rule: str) -> bool:
    """Whether any option of an entry sets `rule`, chosen or not."""
    return any(rule in mapping(thaw_value(option.sets())) for option in entry.options())


def retained_forms(snapshot: Snapshot, question: str) -> list[Record]:
    """Every form of an entry the history still holds."""
    return [held for held in snapshot.history.stored_content.values() if held.address == question]


def names_setter(snapshot: Snapshot, rule: str, question: str) -> bool:
    """The question set the rule: through its chosen option, or (answer sets nothing) through another option, or while it was live."""
    answered = {answer.decision for answer in effective_answers(snapshot)}
    if question in snapshot.entries:
        return question in setting_questions(snapshot, rule) or (question in answered and sets_rule(snapshot.entries[question], rule))
    return question in answered and any(sets_rule(form, rule) for form in retained_forms(snapshot, question))


def require_withdrawable(snapshot: Snapshot, rules: Rules, targets: set[str]) -> None:
    reserved = {collision_key(identity) for identity in snapshot.reserved_ids}
    for rule, (question, _) in rules.items():
        if rule not in snapshot.entries:
            shape_error(f"withdraw target does not exist: {rule}", "withdraw")
        if question not in snapshot.entries and collision_key(question.partition("/")[2]) not in reserved:
            shape_error(f"withdraw target does not exist: {question}", "withdraw")
        if not names_setter(snapshot, rule, question):
            shape_error(f"{question} does not set {rule} through an answered option; name the question whose answer sets it", "set_by")
    if unseen := sorted({question for question, _ in rules.values() if question in snapshot.entries} - targets):
        shape_error(f"a withdraw that names its question needs the seen of {', '.join(unseen)}; show it again", "set_by")


def recited(data: dict[str, Value], address: str, rule: str, question: str | None) -> dict[str, Value]:
    """`data` with each `because` citation of the rule pointing at its question (once, never itself); None: the citation goes."""
    reasons = listing(data.get("because"))
    if rule not in reasons:
        return data
    cited: list[Value] = []
    for reason in reasons:
        item = question if reason == rule else reason
        if item not in cited and item != address and item is not None:
            cited.append(item)
    return {key: value for key, value in data.items() if key != "because"} | ({"because": cited} if cited else {})


def absorbed(data: dict[str, Value], rule_data: dict[str, Value]) -> dict[str, Value]:
    """The question's data with the rule's `src` and `applies_to` added to its own."""
    result = dict(data)
    for field in ("src", "applies_to"):
        have = listing(data.get(field))
        if moved := [item for item in listing(rule_data.get(field)) if item not in have]:
            result[field] = [*have, *moved]
    return result


def withdrawn_data(snapshot: Snapshot, rules: Rules, address: str, data: dict[str, Value]) -> dict[str, Value]:
    """One form of an entry (live or retained) after the withdrawals: citations followed, a question freed of what it set."""
    for rule, (question, _) in rules.items():
        data = recited(data, address, rule, question if question in snapshot.entries else None)
        if address == question:
            data = without_set(data, rule)
            if question in snapshot.entries:  # a gone question takes nothing: the rule's src and applies_to go with it
                data = absorbed(data, record_data(snapshot.entries[rule]))
    return data


def withdrawn_entries(snapshot: Snapshot, rules: Rules) -> dict[str, Record]:
    """Every entry but the rules, rewritten; untouched entries stay the same objects."""
    entries: dict[str, Record] = {}
    for address, entry in snapshot.entries.items():
        if address not in rules:
            data = withdrawn_data(snapshot, rules, address, record_data(entry))
            entries[address] = entry if same_literal(data, record_data(entry)) else validate_entry(data, address)
    return entries


def carried_bases(snapshot: Snapshot, done: dict[str, str]) -> list[tuple[str, dict[str, Value]]]:
    """Each distinct base an event carries for an entry, in a form no stored content holds: it is rewritten with the rest."""
    held = snapshot.history.stored_content.keys() | done.keys()
    found: dict[str, tuple[str, dict[str, Value]]] = {}
    for event in snapshot.history.stored_events.values():
        for address, base in event.child("base").data.items():
            if isinstance(base, dict) and (key := fingerprint(base)) not in held:
                found[key] = (address, base)
    return list(found.values())


def rewritten_forms(snapshot: Snapshot, rules: Rules) -> tuple[dict[str, Value], dict[str, Record]]:
    """Old fingerprint -> new for every live and retained form of a rewritten entry, with the new forms' content."""
    mapped: dict[str, Value] = {}
    content: dict[str, Record] = {}
    gone = {question for question, _ in rules.values() if question not in snapshot.entries}
    done = rewritten_content(snapshot.history.stored_events)  # forms an earlier withdrawal rewrote already lead on through it
    olds = [(address, record_data(entry)) for address, entry in snapshot.entries.items()]
    olds += [(held.address, record_data(held)) for key, held in snapshot.history.stored_content.items() if key not in done]
    olds += carried_bases(snapshot, done)
    for address, old in olds:
        if (
            (address in snapshot.entries or address in gone)
            and address not in rules
            and not same_literal(new := withdrawn_data(snapshot, rules, address, old), old)
        ):
            new = record_data(validate_entry(new))  # a base is raw data: content is stored as an entry reads it
            mapped[fingerprint(old)] = fingerprint(new)
            content[fingerprint(new)] = Record(new, readonly=True)
    return mapped, content


def with_rewrites(
    source: Snapshot, candidate: Snapshot, data: dict[str, Value], heads: dict[str, tuple[tuple[str, ...], Value]], key: str
) -> dict[str, Value]:
    """The event also names each rewritten entry that already has a history chain, with its base (the view reads refs as rewritten).

    `heads` holds each chain's current head; the event becomes the head, so a batch of several withdrawals chains instead of forking.
    """
    before, after, base = dict(mapping(data["before"])), dict(mapping(data["after"])), dict(mapping(data.get("base")))
    follows = list(listing(data.get("follows")))
    for address, entry in candidate.entries.items():
        if entry is source.entries[address]:
            continue
        if (previous := heads.get(address) or source.history.head(address, source.entries)) is None:
            continue
        heads[address] = ((key,), previous[1])
        before[address] = after[address] = fingerprint(record_data(entry))
        base[address] = previous[1]
        follows.extend({"event": parent, "target": address} for parent in previous[0])
    return {**data, "before": before, "after": after, "base": base, **({"follows": follows} if follows else {})}


def withdrawn_snapshot(snapshot: Snapshot, rules: Rules) -> Snapshot:
    """The base after the withdrawals: one remove event per rule carrying the old-to-new fingerprints, the rule's id reserved."""
    candidate = replace(snapshot, entries=withdrawn_entries(snapshot, rules), subjects={}, selection_origins={}, answers=None)
    rewritten, forms = rewritten_forms(snapshot, rules)
    members = tuple(BatchMember(rule, "withdraw", {}, (), reason) for rule, (_, reason) in rules.items())
    drafts = operation_events(snapshot, candidate, members)
    heads: dict[str, tuple[tuple[str, ...], Value]] = {}
    events = {
        key: read_event(key, with_rewrites(snapshot, candidate, {**mapping(data), "content": rewritten}, heads, key))
        for key, data in sorted(drafts.items())
    }
    history = History({**snapshot.history.stored_events, **events}, {**snapshot.history.stored_content, **forms})
    candidate = reserve_losses(snapshot, replace(candidate, history=history))
    stored = resolve_history(snapshot, candidate, replace(history, baseline=snapshot.history.baseline))
    return replace(candidate, history=stored.reviewed(candidate.entries))
