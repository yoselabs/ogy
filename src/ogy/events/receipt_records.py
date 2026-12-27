"""C15 retained receipt codec and historical cross-checks, independent of rendering."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import EffectiveAnswer, Record, Value, address_key, record_data, validate
from ogy.entries.records import thaw_value
from ogy.events.history_keys import content_key, event_key, require
lazy from ogy.events.authority import authority

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping


def card_fingerprint(header: str, identity: str, lines: Value) -> str:
    return fingerprint({"header": header, "identity": identity, "lines": lines})


type KnownCards = dict[tuple[str, str, tuple[str, ...]], str]


def display_fingerprints(display: Record, known: KnownCards | None = None) -> list[str]:
    """`known` holds the cards one pass has read: many answers retain the same reviewed card."""
    known = {} if known is None else known
    header, result = display.text("header"), list[str]()
    for card in display.records("cards"):
        lines = card.strings("lines")
        key = header, card.text("id"), tuple(lines)
        if key not in known:
            known[key] = card_fingerprint(header, card.text("id"), card.value("lines"))
        result.append(known[key])
    return result


def receipt_meaning(data: dict[str, Value], fingerprints: list[str] | None = None) -> str:
    """`fingerprints` are `display_fingerprints` of the data's display, where the caller has them already."""
    display = Record(data).child("display")
    cards: list[Value] = [
        {
            "identity": card.text("id"),
            "fingerprint": found,
            "targets": card.value("targets"),
        }
        for card, found in zip(display.records("cards"), fingerprints or display_fingerprints(display), strict=True)
    ]
    return fingerprint(
        {"header": display.text("header"), "cards": cards, **{key: data[key] for key in ("targets", "effects", "authority")}}
    )


def area_member_lines(members: Record) -> list[str]:
    """Encode retained option boundaries in the exact fingerprinted display lines."""
    lines = []
    for option, raw in sorted(members.data.items()):
        require(isinstance(raw, dict), "invalid reviewed area membership")
        for target, decisions in sorted(members.child(option).data.items()):
            require(
                target.startswith("area/")
                and isinstance(decisions, list)
                and all(isinstance(item, str) and item.startswith("decision/") for item in decisions),
                "invalid reviewed area membership",
            )
            names = members.child(option).strings(target)
            require(names == sorted(set(names)), "invalid reviewed area membership order")
            lines.append(f"  Area grant {option} {target} decisions: {', '.join(names) or 'none'}")
    return lines


def reviewed_area_members(receipt: Record, decision: str, option: str) -> dict[str, Value]:
    """Read the selected boundary already computed by the lock-held rendered review."""
    return next(
        card.child("area_members").child(option).data for card in receipt.child("display").records("cards") if card.text("id") == decision
    )


def read_receipt(value: Value) -> Record:
    require(isinstance(value, dict), "answer requires a receipt mapping")
    if not isinstance(value, dict):
        return Record({})
    require(set(value) == {"cards", "meaning", "targets", "effects", "authority", "display"}, "receipt requires five members and display")
    receipt = Record(value)
    cards = receipt.value("cards")
    require(
        isinstance(cards, list)
        and bool(cards)
        and all(isinstance(card, str) and card.startswith("decision/") and address_key(card) for card in cards),
        "receipt cards must be nonempty ordered decision identities",
    )
    require(len(receipt.strings("cards")) == len(set(receipt.strings("cards"))), "duplicate receipt card")
    require(content_key(receipt.value("meaning")), "receipt requires a meaning fingerprint")
    for key in ("targets", "effects", "authority", "display"):
        require(isinstance(receipt.value(key), dict), f"invalid receipt {key}")
    display = receipt.child("display")
    require(set(record_data(display)) == {"header", "cards"} and isinstance(display.value("header"), str), "invalid retained display")
    require(isinstance(display.value("cards"), list) and bool(display.records("cards")), "invalid retained cards")
    raw_cards = cast("list[Value]", display.value("cards"))
    require(len(display.records("cards")) == len(raw_cards), "invalid retained card records")
    for card in display.records("cards"):
        require(
            {"id", "lines", "targets"} <= set(record_data(card)) <= {"id", "lines", "targets", "area_members"}
            and isinstance(card.value("id"), str),
            "invalid retained card",
        )
        lines = card.value("lines")
        require(isinstance(lines, list) and all(isinstance(line, str) for line in lines), "invalid retained lines")
        require(not card.has("area_members") or isinstance(card.value("area_members"), dict), "invalid reviewed area membership")
        require(
            [line for line in card.strings("lines") if line.startswith("  Area grant ")] == area_member_lines(card.child("area_members")),
            "reviewed area membership differs from display",
        )
        targets = card.value("targets")
        require(isinstance(targets, list) and all(isinstance(target, str) for target in targets), "invalid retained card targets")
        require(len(card.strings("targets")) == len(set(card.strings("targets"))), "duplicate retained card target")
    require(
        {target for card in display.records("cards") for target in card.strings("targets")} == set(receipt.child("targets").data),
        "retained card targets differ from receipt targets",
    )
    for subject, ref in receipt.child("targets").data.items():
        require(isinstance(subject, str) and bool(subject) and (ref is None or content_key(ref)), "invalid receipt subject baseline")
    for key, ref in receipt.child("effects").data.items():
        require(bool(key) and content_key(ref), "invalid receipt effect fingerprint")
    read_authority(receipt.child("authority"))
    return receipt


def read_authority(blocks: Record) -> None:
    for identity, block in record_data(blocks).items():
        require(isinstance(block, dict), f"invalid authority for {identity}")
        if not isinstance(block, dict):
            continue
        authority = Record(block)
        require(set(record_data(authority)) == {"owner", "grants"} and authority.text("owner") == "owner", "invalid owner authority path")
        require(isinstance(authority.value("grants"), dict), "invalid authority grants")
        for basis, grant in record_data(authority.child("grants")).items():
            require(isinstance(basis, str) and event_key(basis), "invalid grant event identity")
            require(isinstance(grant, dict), "invalid authority grant")
            if isinstance(grant, dict):
                require(content_key(grant.get("fingerprint")), "invalid grant fingerprint")
                content = {key: item for key, item in grant.items() if key != "fingerprint"}
                validate(content, "Grant")
                require(fingerprint(content) == grant["fingerprint"], "grant content differs from fingerprint")


def validate_authority(
    receipt: Record,
    decision: str,
    by: str,
    delegated: str | None,
    *,
    area: str = "",
    live: bool = False,
    answers: tuple[EffectiveAnswer, ...] = (),
    option: Record | None = None,
    event: Record | None = None,
    events: Mapping[str, Record] | None = None,
    entries: Mapping[str, Record] | None = None,
    unchanged_inputs: Callable[[EffectiveAnswer], bool] | None = None,
) -> None:
    block = receipt.child("authority").child(decision)
    require(bool(block.data), f"missing authority for {decision}")
    account = event or Record({"by": by, **({"delegated": delegated} if delegated is not None else {})})
    authority(
        decision,
        area=area,
        live=live,
        answers=answers,
        event=account,
        option=option,
        displayed=block,
        events=events,
        entries=entries,
        unchanged_inputs=unchanged_inputs,
    )


def validate_receipt(event: Record, option: Record, *, events: Mapping[str, Record] | None = None, known: KnownCards | None = None) -> None:
    receipt = read_receipt(event.value("receipt"))
    display = receipt.child("display")
    identities = [card.text("id") for card in display.records("cards")]
    fingerprints = display_fingerprints(display, known)
    fresh = dict(zip(identities, fingerprints, strict=True))
    require(receipt_meaning(receipt.data, fingerprints) == receipt.text("meaning"), f"receipt meaning mismatch; card fingerprints: {fresh}")
    require(receipt.strings("cards") == identities, "receipt cards differ from retained display order")
    require(set(receipt.child("authority").data) == set(identities), "receipt authority differs from cards")
    choice = event.child("choice")
    decision = choice.text("decision")
    require(decision in identities, "answer decision is outside reviewed cards")
    effects = thaw_value(option.sets())
    expected = fingerprint(record_data(option))
    reviewed = receipt.child("effects").value(f"{decision}#{choice.text('option')}")
    require(not choice.has("option") or reviewed == expected, "receipt effect differs from reviewed option")
    before = event.child("before").data
    targets = receipt.child("targets").data
    for target in effects if isinstance(effects, dict) else ():
        require(target in targets and target in before, f"receipt missing set target: {target}")
        require((targets[target] is None) == (before[target] is None), f"receipt absence differs from before: {target}")
    for target, ref in before.items():
        if event.text("condition") == "pending" and ref is None and event.child("after").value(target) is None:
            require(isinstance(effects, dict) and isinstance(effects.get(target), dict), "invalid pending absence")
    delegated = event.text("delegated") if event.has("delegated") else None
    validate_authority(receipt, decision, event.text("by"), delegated, option=option, event=event, events=events)
