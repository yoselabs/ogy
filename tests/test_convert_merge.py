"""Entries of one id that merge into one v3 entry (owner, software/ontology/decision/v3-convert-id-clash-kinds = merge)."""

from typing import cast
lazy from collections.abc import Mapping
lazy from pathlib import Path

from tests.test_convert import small, statuses
from tests.test_convert_answers import Fake

from ogy.convert import convert_kb
from ogy.convert.coerce import mapping, sequence
lazy from ogy.convert.model import Conversion

LAW = "product/shop/decision/hold-law.yml"
PRINCIPLES = "constitution/principles.yml"
PRINCIPLE = {"id": "hold-law", "says": "A hold is always kept.", "why": "product/shop/pain/lost-holds", "src": ["code:src/hold.py#keep"]}
PAIN = {"product/shop/pains.yml": [{"id": "lost-holds", "says": "Holds are lost."}]}
ASKED = {
    "question": "Does the constitution keep holds?",
    "options": {
        "yes": {"label": "Yes", "sets": {"constitution/principle/hold-law": {"says": "A hold is always kept."}}},
        "no": {"label": "No", "sets": {"constitution/principle/hold-law": None}},
    },
}
ANSWER = {"chose": "yes", "said": "Keep holds.", "at": "2026-12-01T22:16:34+01:00", "where": "ai:claude/session-1"}


def losses(conversion: Conversion, v1: str) -> set[str]:
    return {row.name for row in conversion.losses if row.v1 == v1}


def test_an_entity_and_a_term_of_one_id_are_one_term_that_carries_both_sentences(tmp_path: Path) -> None:
    root = small(
        tmp_path,
        {
            "product/shop/entity/pet.yml": {"says": "A pet in the shop.", "states": {"live": {"says": "Lives."}}},
            "product/shared/glossary.yml": [{"id": "pet", "word": "pet", "says": "An animal.", "avoid": ["critter"]}],
            "product/shared/area.yml": {"says": "Shared."},
        },
    )
    conversion = convert_kb(root)
    assert statuses(conversion, "product/shop/entity/pet") == ["converted"]
    assert statuses(conversion, "product/shared/term/pet") == ["merged"]
    entry = conversion.entries["term/pet"]
    assert entry["says"] == "A pet in the shop. — Merged term: An animal."
    assert entry["avoid"] == ["critter"]
    assert "live" in mapping(entry["states"])
    assert conversion.merged_pairs == 1
    assert not conversion.refusals


def test_an_actor_and_a_term_of_one_id_are_one_actor(tmp_path: Path) -> None:
    root = small(
        tmp_path,
        {
            "product/shop/actors.yml": [{"id": "clerk", "says": "Sells.", "nature": "human"}],
            "product/shared/glossary.yml": [{"id": "clerk", "word": "clerk", "says": "A seller.", "avoid": ["cashier"]}],
            "product/shared/area.yml": {"says": "Shared."},
        },
    )
    conversion = convert_kb(root)
    assert statuses(conversion, "product/shop/actor/clerk") == ["converted"]
    assert statuses(conversion, "product/shared/term/clerk") == ["merged"]
    assert conversion.entries["actor/clerk"]["nature"] == "human"
    assert conversion.entries["actor/clerk"]["says"] == "Sells. — Merged term: A seller."
    assert "avoid" in losses(conversion, "product/shared/term/clerk")


def test_a_principle_and_a_decision_of_one_id_are_one_decision(tmp_path: Path) -> None:
    root = small(tmp_path, {LAW: {**ASKED, "because": []}, PRINCIPLES: [PRINCIPLE], **PAIN})
    conversion = convert_kb(root)
    assert statuses(conversion, "product/shop/decision/hold-law") == ["converted"]
    assert statuses(conversion, "constitution/principle/hold-law") == ["merged"]
    entry = conversion.entries["decision/hold-law"]
    assert entry["says"] == "Does the constitution keep holds? — Merged principle: A hold is always kept."
    assert entry["because"] == ["pain/lost-holds"]
    assert [item["location"] for item in sequence(entry["src"]) if isinstance(item, dict)] == ["src/hold.py#keep"]
    assert "says" not in losses(conversion, "constitution/principle/hold-law")
    assert "decision/hold-law" in conversion.entries and "principle/hold-law" not in conversion.entries


def test_a_rule_a_principle_and_a_decision_of_one_id_are_one_decision(tmp_path: Path) -> None:
    root = small(
        tmp_path,
        {LAW: ASKED, PRINCIPLES: [PRINCIPLE], "product/shop/rule/hold-law.yml": {"says": "Keep holds."}, **PAIN},
    )
    conversion = convert_kb(root)
    assert statuses(conversion, "product/shop/rule/hold-law") == ["merged"]
    assert statuses(conversion, "constitution/principle/hold-law") == ["merged"]
    assert not conversion.refusals
    assert conversion.merged_pairs == 1


def test_kinds_that_make_no_one_v3_entry_stay_refused(tmp_path: Path) -> None:
    root = small(
        tmp_path,
        {
            LAW: ASKED,
            "product/shop/quantities.yml": [{"id": "hold-law", "says": "Days.", "is": 5, "unit": "days"}],
            "product/shop/capabilities.yml": [{"id": "keep", "says": "Keeps."}],
        },
    )
    conversion = convert_kb(root)
    assert statuses(conversion, "product/shop/decision/hold-law") == ["refused"]
    assert statuses(conversion, "product/shop/quantity/hold-law") == ["refused"]
    assert "one id, several v1 entries" in conversion.refusals[0].reason


def test_a_decision_that_sets_its_merged_principle_still_carries_the_owner_answer(tmp_path: Path) -> None:
    """The principle sits in the decision's own entry, so the effect on it has no v3 form; Git shows it as the option prescribes."""
    asked = {**ASKED, "answers": [ANSWER]}
    after = {LAW: asked, PRINCIPLES: [PRINCIPLE], **PAIN}
    before = {LAW: ASKED, **PAIN}
    fake = Fake({"c1": cast("dict[str, Mapping[str, object]]", after), "c1^": before}, {})
    conversion = convert_kb(small(tmp_path, cast("dict[str, object]", after)), history=fake)
    assert [(row.v1, row.emitted) for row in conversion.answers] == [("product/shop/decision/hold-law", True)]
    (event,) = conversion.events.values()
    assert set(mapping(event["before"])) == {"decision/hold-law"}
    assert any("no v3 form" in row.row for row in conversion.losses if row.v1 == "product/shop/decision/hold-law")
    assert sequence(conversion.entries["decision/hold-law"]["options"])


def test_a_part_of_a_merged_entity_is_proven_like_a_workflow_part(tmp_path: Path) -> None:
    asked = {
        "question": "Is a pet live?",
        "options": {"yes": {"label": "Yes", "sets": {"product/shop/entity/pet/state/live": {"says": "Lives."}}}},
    }
    answer = {**ANSWER, "chose": "yes"}
    pet = {"says": "A pet.", "states": {"live": {"says": "Lives."}}}
    glossary = {
        "product/shared/glossary.yml": [{"id": "pet", "word": "pet", "says": "An animal."}],
        "product/shared/area.yml": {"says": "S."},
    }
    after = {"product/shop/decision/is-live.yml": {**asked, "answers": [answer]}, "product/shop/entity/pet.yml": pet, **glossary}
    before = {"product/shop/decision/is-live.yml": asked, "product/shop/entity/pet.yml": {"says": "A pet."}, **glossary}
    fake = Fake({"c1": cast("dict[str, Mapping[str, object]]", after), "c1^": cast("dict[str, Mapping[str, object]]", before)}, {})
    conversion = convert_kb(small(tmp_path, cast("dict[str, object]", after)), history=fake)
    row = next(row for row in conversion.answers if row.v1 == "product/shop/decision/is-live")
    assert row.emitted, row.reason


def test_a_merged_principle_keeps_the_constitutions_area(tmp_path: Path) -> None:
    """v3 knows a principle only by its area: merging it into a decision must not move it out of the constitution."""
    root = small(tmp_path, {LAW: ASKED, PRINCIPLES: [PRINCIPLE, {"id": "other", "says": "Another."}], **PAIN})
    conversion = convert_kb(root)
    constitution = {a for a, e in conversion.entries.items() if e["kind"] == "decision" and e["area"] == "principles"}
    assert constitution == {"decision/hold-law", "decision/other"}
    assert conversion.invalid == []


def test_a_rule_reason_naming_the_merged_decision_is_no_self_reference(tmp_path: Path) -> None:
    rule = {"says": "Keep holds.", "because": ["product/shop/decision/hold-law"]}
    root = small(tmp_path, {LAW: ASKED, PRINCIPLES: [PRINCIPLE], "product/shop/rule/hold-law.yml": rule, **PAIN})
    because = sequence(convert_kb(root).entries["decision/hold-law"].get("because"))
    assert "decision/hold-law" not in because


def test_the_receipt_shows_the_question_the_owner_saw_not_the_merged_sentence(tmp_path: Path) -> None:
    asked = {**ASKED, "answers": [ANSWER]}
    after = {LAW: asked, PRINCIPLES: [PRINCIPLE], **PAIN}
    fake = Fake({"c1": cast("dict[str, Mapping[str, object]]", after), "c1^": {LAW: ASKED, **PAIN}}, {})
    conversion = convert_kb(small(tmp_path, cast("dict[str, object]", after)), history=fake)
    assert "Merged principle" in str(conversion.entries["decision/hold-law"]["says"])
    (event,) = conversion.events.values()
    assert "Merged principle" not in str(event["receipt"])
    assert "Does the constitution keep holds?" in str(event["receipt"])
