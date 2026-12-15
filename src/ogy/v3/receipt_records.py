"""C15 retained receipt codec and historical cross-checks, independent of rendering."""

from __future__ import annotations

import json
from typing import cast

from ogy.v3.fingerprints import fingerprint
from ogy.v3.history_keys import address_key, content_key, event_key, require
from ogy.v3.model import Record, Value, parse_fields, record_data, same_literal, validate
from ogy.v3.records import thaw_value
from ogy.v3.schema import KINDS, SHAPES


def card_fingerprint(header: str, identity: str, lines: Value) -> str:
    return fingerprint({"header": header, "identity": identity, "lines": lines})


def receipt_meaning(data: dict[str, Value]) -> str:
    display = Record(data).child("display")
    cards: list[Value] = [
        {"identity": card.text("id"), "fingerprint": card_fingerprint(display.text("header"), card.text("id"), card.value("lines"))}
        for card in display.records("cards")
    ]
    return fingerprint(
        {"header": display.text("header"), "cards": cards, **{key: data[key] for key in ("targets", "effects", "authority")}}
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
        require(set(record_data(card)) == {"id", "lines"} and isinstance(card.value("id"), str), "invalid retained card")
        lines = card.value("lines")
        require(isinstance(lines, list) and all(isinstance(line, str) for line in lines), "invalid retained lines")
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


def validate_authority(receipt: Record, decision: str, by: str, delegated: str | None) -> None:
    require(by in {"owner", "agent"}, "unknown answer identity")
    block = receipt.child("authority").child(decision)
    require(bool(block.data), f"missing authority for {decision}")
    if by == "owner":
        require(delegated is None, "owner answers cannot claim delegated authority")
    else:
        require(
            delegated is not None and delegated in record_data(block.child("grants")), f"missing displayed authority basis for {decision}"
        )


def displayed_mapping(text: str) -> dict[str, Value]:
    value = cast("Value", json.loads(text))
    require(isinstance(value, dict), "invalid retained display mapping")
    return cast("dict[str, Value]", value)


def retained_basis(card: Record) -> tuple[dict[str, Value], dict[str, Record], Value]:
    """Decode the retained display grammar, without consulting today's renderer or history."""
    targets: dict[str, Value] = {}
    options: dict[str, Record] = {}
    authorities = []
    in_targets = False
    for line in card.strings("lines"):
        if line.startswith("  Authority: "):
            authorities.append(displayed_mapping(line.removeprefix("  Authority: ")))
        if line.startswith("    Reviewed option: "):
            data = displayed_mapping(line.removeprefix("    Reviewed option: "))
            option = Record(parse_fields(data, "Option"))
            require(option.text("id") not in options, f"duplicate displayed option: {card.text('id')}")
            options[option.text("id")] = option
        if line.startswith("  Targets (effective baseline;"):
            in_targets = True
        elif in_targets and not line.startswith("    "):
            in_targets = False
        elif in_targets:
            subject, separator, text = line.strip().partition(": ")
            require(bool(separator) and subject not in targets, f"invalid displayed target: {subject}")
            if text == "absent":
                targets[subject] = None
            else:
                data = displayed_mapping(text)
                part = subject.partition("#")[2].partition("/")[0]
                shape = {"steps": "Step", "outcomes": "Outcome", "facts": "Fact", "states": "State"}.get(part, subject.partition("/")[0])
                require(shape in KINDS or shape in SHAPES, f"invalid displayed target: {subject}")
                targets[subject] = fingerprint(parse_fields(data, shape))
    require(len(authorities) == 1, f"missing or duplicate displayed authority: {card.text('id')}")
    return targets, options, authorities[0]


def validate_display_basis(receipt: Record) -> dict[str, Record]:
    targets: dict[str, Value] = {}
    effects: dict[str, Value] = {}
    authority: dict[str, Value] = {}
    options: dict[str, Record] = {}
    for card in receipt.child("display").records("cards"):
        baselines, branches, eligibility = retained_basis(card)
        for target, ref in baselines.items():
            require(target not in targets or targets[target] == ref, f"inconsistent displayed target: {target}")
            targets[target] = ref
        authority[card.text("id")] = eligibility
        for identity, option in branches.items():
            key = f"{card.text('id')}#{identity}"
            options[key] = option
            effects[key] = fingerprint(thaw_value(option.sets()))
    require(same_literal(record_data(receipt.child("targets")), targets), "receipt targets differ from displayed baselines or absence")
    require(same_literal(record_data(receipt.child("effects")), effects), "receipt effects differ from displayed alternatives")
    require(same_literal(record_data(receipt.child("authority")), authority), "receipt authority differs from displayed eligibility")
    return options


def validate_receipt(event: Record, option: Record) -> None:
    receipt = read_receipt(event.value("receipt"))
    display = receipt.child("display")
    identities = [card.text("id") for card in display.records("cards")]
    fresh = {
        card.text("id"): card_fingerprint(display.text("header"), card.text("id"), card.value("lines")) for card in display.records("cards")
    }
    require(receipt_meaning(receipt.data) == receipt.text("meaning"), f"receipt meaning mismatch; card fingerprints: {fresh}")
    require(receipt.strings("cards") == identities, "receipt cards differ from retained display order")
    require(set(receipt.child("authority").data) == set(identities), "receipt authority differs from cards")
    options = validate_display_basis(receipt)
    choice = event.child("choice")
    decision = choice.text("decision")
    require(decision in identities, "answer decision is outside reviewed cards")
    require(options.get(f"{decision}#{choice.text('option')}") == option, "receipt selected option differs from reviewed option")
    effects = thaw_value(option.sets())
    expected = fingerprint(effects)
    require(
        receipt.child("effects").value(f"{decision}#{choice.text('option')}") == expected, "receipt effect differs from reviewed option"
    )
    before = event.child("before").data
    targets = receipt.child("targets").data
    for target in effects if isinstance(effects, dict) else ():
        require(target in targets and target in before, f"receipt missing set target: {target}")
        require((targets[target] is None) == (before[target] is None), f"receipt absence differs from before: {target}")
    for target, ref in before.items():
        if ref is None and event.child("after").value(target) is None:
            require(
                event.text("condition") == "pending" and isinstance(effects, dict) and isinstance(effects.get(target), dict),
                "invalid pending absence",
            )
    delegated = event.text("delegated") if event.has("delegated") else None
    validate_authority(receipt, decision, event.text("by"), delegated)
