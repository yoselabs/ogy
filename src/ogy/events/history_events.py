"""Operation-specific durable event shapes; decoding establishes no assent."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast
from uuid import uuid4

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, address_key, literal_data, text_matches
from ogy.events.history_keys import content_key, event_key, require
from ogy.events.receipt_records import read_receipt
from ogy.events.speaker import validate_name, validate_owner_delegation
lazy from ogy.entries.values import Value

COMMON = frozenset({"operation", "at", "where", "by", "before", "after", "note", "supersedes", "condition", "base", "follows"})
SPECIFIC = {
    "put": frozenset(),
    "answer": frozenset({"receipt", "choice", "said", "delegated", "binding", "area_members", "name", "until"}),
    "remove": frozenset({"reason", "content"}),
    "convert": frozenset({"reason"}),
    "move": frozenset({"from", "content"}),
    "resolve": frozenset({"resolve", "said", "binding", "name"}),
}
DEFAULTS: dict[str, Value] = {"condition": "effective", "supersedes": []}


def new_event(data: dict[str, Value], *, at: str | None = None) -> tuple[str, Record]:
    """Issue content-independent identity and time; interaction adapters supply attribution. `at` (an instant with a timezone) is
    for an event that records something said earlier, as the converter does with a v1 answer; it is sealed into the binding."""
    identity = uuid4().hex
    data = {**data, "at": datetime.now(UTC).isoformat() if at is None else at}
    if data.get("operation") in {"answer", "resolve"}:
        data = seal_answer(identity, data)
    return identity, read_event(identity, data)


def answer_binding(identity: str, data: dict[str, Value]) -> str:
    """Bind identity and every completed durable member except the seal itself.

    There is deliberately no effect-field allowlist: future event members are bound
    automatically. Defaults match decoding. This is integrity, not speaker authentication
    or a retained-display decoder (C15/C16); wholesale resealing remains outside trust.
    """
    try:
        return fingerprint([identity, literal_data({**DEFAULTS, **{key: value for key, value in data.items() if key != "binding"}})])
    except TypeError as error:
        message = "answer binding requires canonical event content"
        raise ValueError(message) from error


def seal_answer(identity: str, data: dict[str, Value]) -> dict[str, Value]:
    """Seal only at the writer boundary, after all answer-time members are known."""
    completed = cast("dict[str, Value]", literal_data(data))
    return {**completed, "binding": answer_binding(identity, completed)}


def nonempty(value: Value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def references(value: Value) -> dict[str, Value]:
    require(isinstance(value, dict), "before and after must be address-to-fingerprint mappings")
    if not isinstance(value, dict):
        return {}
    require(
        all(isinstance(key, str) and address_key(key) and (ref is None or content_key(ref)) for key, ref in value.items()),
        "invalid content reference",
    )
    return value


def read_supersedes(value: Value) -> None:
    require(isinstance(value, list), "supersedes must be a list")
    if not isinstance(value, list):
        return
    for item in value:
        require(isinstance(item, dict), "supersedes requires event, target and fields")
        if not isinstance(item, dict):
            continue
        require(set(item) == {"event", "target", "fields"}, "supersedes requires exactly event, target and fields")
        key, target, fields = item["event"], item["target"], item["fields"]
        require(isinstance(key, str) and event_key(key), "invalid superseded event id")
        require(isinstance(target, str) and address_key(target), "invalid superseded target")
        require(isinstance(fields, list), "superseded fields must be a list of paths")
        if isinstance(fields, list):
            require(
                all(isinstance(path, list) and bool(path) and all(nonempty(part) for part in path) for path in fields),
                "superseded fields must be nonempty text paths; an empty list names the whole target",
            )


def read_answer(identity: str, data: dict[str, Value]) -> None:
    require(nonempty(data.get("said")), "answer requires a live paraphrase in said")
    read_receipt(data.get("receipt"))
    choice = data.get("choice")
    require(isinstance(choice, dict), "answer requires choice")
    if isinstance(choice, dict):
        require({"decision"} <= set(choice) <= {"decision", "option", "fills"}, "invalid choice members")
        decision, option = choice.get("decision"), choice.get("option")
        require(isinstance(decision, str) and decision.startswith("decision/") and address_key(decision), "invalid choice decision")
        if "option" in choice:
            require(isinstance(option, str) and text_matches(option, "id"), "invalid choice option")
        else:
            postponed = data.get("condition") == "pending" and "until" in data
            require(postponed and "fills" not in choice, "only a postponed answer may name no option")
        require(isinstance(choice.get("fills", {}), dict), "choice fills must be a mapping")
    if data["by"] == "agent":
        require(nonempty(data.get("delegated")), "every agent answer requires delegated authority")
    delegated = Record(data).text("delegated") if "delegated" in data else None
    validate_owner_delegation(str(data["by"]), delegated)
    require(data.get("binding") == answer_binding(identity, data), "answer binding mismatch: completed event differs from its fingerprint")
    members = data.get("area_members", {})
    require(isinstance(members, dict), "invalid area grant membership: expected a mapping")
    if isinstance(members, dict):
        for target, decisions in members.items():
            require(
                target.startswith("area/")
                and address_key(target)
                and isinstance(decisions, list)
                and all(isinstance(item, str) and item.startswith("decision/") and address_key(item) for item in decisions),
                "invalid area grant membership: expected area targets and decision lists",
            )
            if isinstance(decisions, list):
                texts = [item for item in decisions if isinstance(item, str)]
                require(decisions == sorted(set(texts)), "invalid area grant membership: decisions must be sorted and unique")


def read_base(value: dict[str, Value], before: dict[str, Value]) -> None:
    bases = value.get("base", {})
    require(isinstance(bases, dict), "base must be a target-to-independent-content mapping")
    if not isinstance(bases, dict):
        return
    require(bases.keys() <= before.keys(), "base target is outside this event")
    require(all(item is None or isinstance(item, dict) for item in bases.values()), "base values must be mappings or null")
    follows = value.get("follows", [])
    require(isinstance(follows, list), "follows must be a list")
    if not isinstance(follows, list):
        return
    targets = set()
    for edge in follows:
        require(isinstance(edge, dict) and set(edge) == {"event", "target"}, "follows requires exactly event and target")
        if not isinstance(edge, dict):
            continue
        key, target = edge["event"], edge["target"]
        require(isinstance(key, str) and event_key(key), "invalid followed event id")
        based = target in bases or value.get("operation") == "resolve"  # a resolve also orders the unbased decision it settles
        require(isinstance(target, str) and target in before and based, "followed target must be touched and based")
        require(isinstance(target, str) and (key, target) not in targets, "duplicate follows edge")
        if isinstance(target, str):
            targets.add((key, target))


def read_resolve(identity: str, data: dict[str, Value]) -> None:
    """A resolve records each question of a clash, what was shown and what was chosen; only the owner makes it, sealed like an
    answer. An older one names the line it kept instead."""
    require(nonempty(data.get("said")), "resolve requires the owner's paraphrase in said")
    require(data["by"] == "owner", "only the owner resolves a history fork")
    require(data.get("binding") == answer_binding(identity, data), "resolve binding mismatch: completed event differs from its fingerprint")
    claim = data.get("resolve")
    require(isinstance(claim, dict) and isinstance(claim.get("seen"), str) and bool(claim["seen"]), "resolve requires what it was shown")
    if not isinstance(claim, dict):
        return
    before, after = references(data["before"]), references(data["after"])
    require(before == after and all(isinstance(ref, str) for ref in before.values()), "a resolve restates its live targets")
    bases = data.get("base", {})
    require(isinstance(bases, dict) and bases.keys() <= before.keys(), "resolve carries the content of its targets as its base")
    if "keep" in claim:
        read_kept_line(data, claim, before)
        return
    require(set(claim) == {"seen", "choices"}, "resolve requires seen and choices")
    choices = claim["choices"]
    require(isinstance(choices, list) and bool(choices), "resolve requires the choices made")
    for choice in choices if isinstance(choices, list) else []:
        read_choice(choice, before)


def read_choice(choice: Value, before: dict[str, Value]) -> None:
    members = {"choice", "target", "field", "shown", "chosen", "set_aside", "said"}
    require(isinstance(choice, dict) and set(choice) == members, "a resolve choice requires " + ", ".join(sorted(members)))
    if not isinstance(choice, dict):
        return
    require(choice["target"] in before and nonempty(choice["said"]), "a resolve choice names its target and the owner's words")
    field, options, aside = choice["field"], choice["shown"], choice["set_aside"]
    require(isinstance(field, list) and all(nonempty(part) for part in field), "a resolve choice names one field")
    require(
        isinstance(aside, list) and all(isinstance(key, str) and event_key(key) for key in aside),
        "a resolve choice sets events aside",
    )
    require(isinstance(options, list) and bool(options), "a resolve choice shows its options")
    for option in options if isinstance(options, list) else []:
        require(
            isinstance(option, dict) and {"id", "events"} <= set(option) <= {"id", "events", "value"},
            "a resolve option has id, events and value",
        )
        events = option.get("events") if isinstance(option, dict) else None
        require(isinstance(events, list) and all(isinstance(key, str) and event_key(key) for key in events), "a resolve option has events")
    require(
        sum(isinstance(option, dict) and option.get("id") == choice["chosen"] for option in (options if isinstance(options, list) else []))
        == 1,
        "a resolve chooses one of the options shown",
    )


def read_kept_line(data: dict[str, Value], claim: dict[str, Value], before: dict[str, Value]) -> None:
    require(set(claim) == {"targets", "tips", "keep", "seen", "discarded"}, "resolve requires targets, tips, keep, seen and discarded")
    targets, tips, keep, discarded = claim.get("targets"), claim.get("tips"), claim.get("keep"), claim.get("discarded")
    require(
        all(isinstance(item, list) and item == sorted(set(map(str, item))) for item in (targets, tips, discarded)),
        "resolve lists are sorted and unique",
    )
    if not (isinstance(targets, list) and isinstance(tips, list) and isinstance(discarded, list)):
        return
    require(bool(targets) and all(address_key(str(item)) for item in targets), "invalid resolve targets")
    require(len(tips) >= 2 and all(event_key(str(tip)) for tip in tips), "resolve joins two or more tips")
    require(bool(discarded) and all(event_key(str(key)) for key in discarded), "resolve sets events aside")
    require(keep in tips and keep not in discarded, "resolve keeps one of its tips")
    require(list(before) == targets, "a resolve restates its live targets")
    follows = data.get("follows")
    require(
        isinstance(follows, list) and sorted({str(edge.get("event")) for edge in follows if isinstance(edge, dict)}) == tips,
        "resolve follows exactly its tips",
    )


def read_move(value: dict[str, Value], before: dict[str, Value], after: dict[str, Value]) -> None:
    """A move names the entry's new address, once, and the old address it came from; its content is the same on both sides."""
    target = next(iter(before), "")
    origin = value.get("from")
    require(len(before) == 1 and isinstance(before[target], str) and before == after, "a move names one entry, unchanged by the move")
    require(isinstance(origin, str) and address_key(origin) and "#" not in origin, "move requires the old address in from")
    require(isinstance(origin, str) and origin != target and origin.partition("/")[0] == target.partition("/")[0], "a move keeps the kind")
    read_content_map(value)


def read_content_map(value: dict[str, Value]) -> None:
    rewritten = value.get("content", {})
    require(
        isinstance(rewritten, dict) and all(content_key(old) and content_key(new) for old, new in rewritten.items()),
        "content maps each rewritten entry's fingerprint to its new one",
    )


def read_until(value: Value, *, pending: bool) -> None:
    require(pending, "only a postponed answer names until")
    named = datetime.fromisoformat(value) if isinstance(value, str) else None
    require(named is not None and named.utcoffset() is not None, "until must be an instant with a timezone")


def read_event(identity: str, value: Value) -> Record:
    require(event_key(identity), "invalid event file identity")
    require(isinstance(value, dict), "event must be a mapping")
    if not isinstance(value, dict):
        return Record({})
    operation = value.get("operation")
    require(isinstance(operation, str) and operation in SPECIFIC, "event operation must be put, answer, remove, convert, move or resolve")
    if not isinstance(operation, str):
        return Record({})
    require(set(value) <= COMMON | SPECIFIC[operation], "unknown or inapplicable event member (id belongs only in the filename)")
    require({"operation", "at", "where", "by", "before", "after"} <= set(value), "missing required event members")
    require(value["by"] in ("owner", "agent"), "by must identify owner or agent at the interaction boundary")
    require(nonempty(value["where"]), "where must be session text or explicit unknown")
    if "name" in value:
        validate_name(str(value["by"]), value["name"])
    instant = value["at"]
    require(isinstance(instant, str), "at must be an instant string")
    parsed = datetime.fromisoformat(instant) if isinstance(instant, str) else None
    require(parsed is not None and parsed.utcoffset() is not None, "at must include a timezone")
    before, after = references(value["before"]), references(value["after"])
    require(bool(before) and before.keys() == after.keys(), "before and after must name the same nonempty target set")
    pending = operation == "answer" and value.get("condition") == "pending"
    require(  # an answer may: what it already removed stays absent (checked with the history)
        operation == "answer" or all(before[key] is not None or after[key] is not None for key in before),
        "an event cannot reference absence on both sides",
    )
    if "note" in value:
        require(nonempty(value["note"]), "note must be nonempty text")
    require(value.get("condition", "effective") in ("effective", "pending"), "invalid event condition")
    require(operation == "answer" or value.get("condition", "effective") == "effective", "only answers can be pending")
    read_supersedes(value.get("supersedes", []))
    read_base(value, before)
    if operation == "answer":
        read_answer(identity, value)
    if "until" in value:  # after the seal is checked: an edited condition is reported as tampering
        read_until(value["until"], pending=pending)
    if operation in {"remove", "convert"}:
        require(nonempty(value.get("reason")), "removal or conversion requires reason")
    if operation == "move":
        read_move(value, before, after)
    if operation == "resolve":
        read_resolve(identity, value)
    if operation == "put":
        require(all(ref is not None for ref in after.values()), "put cannot encode a whole-entry removal; use remove, answer or convert")
    if operation == "remove":
        read_content_map(value)
        require(any(before[key] is not None and before[key] != after[key] for key in before), "remove must retain a removed target or part")
    return Record(cast("dict[str, Value]", literal_data({**DEFAULTS, **value})), readonly=True)
