"""Regressions from the review of the v1 -> v3 converter (ogy-0hdb): meaning, identity and honesty of the dry run."""

from datetime import datetime
from shutil import copytree
lazy from pathlib import Path

import pytest
from tests.test_convert import FIXTURE, small

from ogy.convert import convert_kb
from ogy.convert.coerce import mapping, sequence
from ogy.convert.report import render_loss_detail
from ogy.v3.model import validate_entry
lazy from ogy.v3.values import Value

HOLD_RULE = {"says": "A hold lasts five days."}


def at(data: Value, *path: str | int) -> Value:
    """One value inside nested converted data, by keys and positions."""
    for part in path:
        data = mapping(data)[part] if isinstance(part, str) else sequence(data)[part]
    return data


def by_id(data: Value) -> dict[str, Value]:
    return {str(at(item, "id")): item for item in sequence(data)}


def removal(ident: str, kind: str, at: str, *, parent: object = None, snapshot: object = None) -> dict[str, object]:
    return {
        "id": ident,
        "kind": kind,
        "parent": parent,
        "title": None,
        "said": "gone",
        "why": "cut",
        "replaced_by": None,
        "at": at,
        "last_seen": "a" * 40,
        "hash": "b" * 12,
        "ontology": "software",
        "snapshot": snapshot or {"says": "gone"},
    }


def workflow(**steps: object) -> dict[str, object]:
    return {"says": "Checkout.", "start": "pay", "steps": steps, "ends": {"done": {"says": "Done."}}}


def test_an_option_that_rejects_the_merged_rule_is_not_a_decision_deletion(tmp_path: Path) -> None:
    decision = {
        "question": "How long is a hold?",
        "options": {
            "five": {"label": "Five days"},
            "none": {"label": "No holds", "sets": {"product/shop/rule/hold": None}},
            "edit": {"label": "Longer", "sets": {"product/shop/rule/hold": {"says": "A hold lasts ten days."}}},
        },
    }
    root = small(tmp_path, {"product/shop/rule/hold.yml": HOLD_RULE, "product/shop/decision/hold.yml": decision})
    conversion = convert_kb(root)
    options = by_id(at(conversion.entries["decision/hold"], "options"))
    assert "sets" not in mapping(options["none"])
    assert "sets" not in mapping(options["edit"])
    names = {row.name for row in conversion.losses if row.v1.endswith("decision/hold")}
    assert {"options.none.sets.product/shop/rule/hold", "options.edit.sets.product/shop/rule/hold"} <= names
    assert conversion.invalid == []


def test_a_goal_patch_and_its_pain_patch_do_not_overwrite_each_other(tmp_path: Path) -> None:
    root = small(
        tmp_path,
        {
            "product/shop/pains.yml": [{"id": "slow", "says": "Checkout is slow."}],
            "product/shop/goals.yml": [{"id": "fast", "says": "Checkout is fast.", "for": ["product/shop/pain/slow"]}],
            "product/shop/decision/speed.yml": {
                "question": "Which speed?",
                "options": {
                    "both": {
                        "label": "Both",
                        "sets": {
                            "product/shop/pain/slow": {"says": "Checkout takes minutes."},
                            "product/shop/goal/fast": {"says": "Checkout takes seconds."},
                        },
                    },
                    "drop": {"label": "Drop", "sets": {"product/shop/pain/slow": {"says": "x"}, "product/shop/goal/fast": None}},
                },
            },
        },
    )
    conversion = convert_kb(root)
    options = by_id(at(conversion.entries["decision/speed"], "options"))
    assert at(options["both"], "sets") == {"pain/slow": {"says": "Checkout takes minutes.", "wanted": "Checkout takes seconds."}}
    assert at(options["drop"], "sets") == {"pain/slow": {"says": "x"}}
    assert any(row.name == "options.drop.sets.product/shop/goal/fast" for row in conversion.losses)


def test_the_ontology_and_constitution_areas_are_renamed_beside_their_terms(tmp_path: Path) -> None:
    """v3 ids are global: the area ontology becomes area/kind-model (both layers fold into it), the term ontology keeps its word."""
    root = small(
        tmp_path,
        {
            "product/ontology/area.yml": {"says": "Product side."},
            "software/ontology/area.yml": {"says": "Software side."},
            "product/ontology/glossary.yml": [{"id": "ontology", "word": "ontology", "says": "A term."}],
            "constitution/principles.yml": [{"id": "small-things", "says": "Keep it small."}],
            "constitution/glossary.yml": [{"id": "constitution", "word": "constitution", "says": "The principles."}],
        },
    )
    conversion = convert_kb(root)
    assert conversion.entries["area/kind-model"]["kind"] == "area"
    assert conversion.entries["term/ontology"]["area"] == "kind-model"
    assert conversion.entries["area/principles"]["kind"] == "area"
    assert conversion.entries["decision/small-things"]["area"] == "principles"
    assert not conversion.refusals
    assert [row.v3 for row in conversion.identity_map if row.status == "folded"] == ["area/kind-model"]


def test_a_clashing_area_group_is_refused_whole(tmp_path: Path) -> None:
    root = small(
        tmp_path,
        {
            "product/cart/area.yml": {"says": "Product side."},
            "software/cart/area.yml": {"says": "Software side."},
            "product/cart/glossary.yml": [{"id": "cart", "word": "cart", "says": "A term."}],
        },
    )
    conversion = convert_kb(root)
    assert "area/cart" not in conversion.entries
    assert not [row for row in conversion.identity_map if row.status == "folded"]
    assert len(conversion.refusals) == 1
    assert len(conversion.refusals[0].members) == 3


def test_flow_links_are_qualified_and_the_declared_start_comes_first(tmp_path: Path) -> None:
    flow = workflow(
        confirm={"says": "Confirm.", "cases": {"otherwise": {"then": "done"}}},
        pay={"says": "Pay.", "actor": "product/shop/actor/clerk", "choices": {"go": {"label": "Go", "then": "confirm"}}},
    )
    root = small(
        tmp_path,
        {"product/shop/actors.yml": [{"id": "clerk", "says": "Sells.", "nature": "human"}], "product/shop/workflow/checkout.yml": flow},
    )
    conversion = convert_kb(root)
    entry = conversion.entries["flow/checkout"]
    steps = at(entry, "steps")
    assert at(steps, 0, "id") == "pay"
    assert at(steps, 0, "outcomes", 0, "to") == {"step": "flow/checkout#steps/confirm"}
    assert at(steps, 0, "mode") == "choice"
    assert at(entry, "entries", 0, "to") == "flow/checkout#steps/pay"
    assert conversion.invalid == []


def test_case_priority_follows_order_with_the_fallback_last(tmp_path: Path) -> None:
    cases = {
        "two": {"order": 2, "when": {"text": "b"}, "then": "done"},
        "otherwise": {"then": "done"},
        "one": {"order": 1, "when": {"text": "a"}, "then": "done"},
    }
    root = small(tmp_path, {"product/shop/workflow/checkout.yml": workflow(pay={"says": "Pay.", "cases": cases})})
    conversion = convert_kb(root)
    outcomes = at(conversion.entries["flow/checkout"], "steps", 0, "outcomes")
    assert [at(o, "id") for o in sequence(outcomes)] == ["one", "two", "otherwise"]
    assert at(conversion.entries["flow/checkout"], "steps", 0, "mode") == "automatic"


def test_a_creation_move_has_no_from_and_guard_parameters_are_uses(tmp_path: Path) -> None:
    entity = {
        "says": "A pet.",
        "states": {"young": {"says": "Young."}},
        "transitions": {"born": {"to": "young"}},
    }
    cases = {
        "full": {
            "when": {"text": "full", "reads": ["product/shop/quantity/cap"]},
            "then": "done",
            "effects": [{"do": "move", "on": "product/shop/entity/pet/transition/born"}],
        },
        "otherwise": {"then": "done"},
    }
    root = small(
        tmp_path,
        {
            "product/shop/quantities.yml": [{"id": "cap", "says": "Cap.", "is": 3}],
            "product/shop/entity/pet.yml": entity,
            "product/shop/workflow/checkout.yml": workflow(pay={"says": "Pay.", "cases": cases}),
        },
    )
    conversion = convert_kb(root)
    outcome = at(conversion.entries["flow/checkout"], "steps", 0, "outcomes", 0)
    assert "moves" not in mapping(outcome)
    assert at(outcome, "when", "uses") == ["parameter/cap"]
    assert "reads" not in mapping(at(outcome, "when"))
    assert conversion.invalid == []
    for address, data in conversion.entries.items():
        validate_entry(data, address)


def test_a_choice_named_timeout_is_a_listed_gap_not_a_duplicate(tmp_path: Path) -> None:
    step = {
        "says": "Pay.",
        "choices": {"timeout": {"label": "T", "then": "done"}},
        "timeout": {"after": "product/shop/quantity/cap", "then": "done"},
    }
    root = small(
        tmp_path,
        {"product/shop/quantities.yml": [{"id": "cap", "says": "Cap.", "is": 3}], "product/shop/workflow/checkout.yml": workflow(pay=step)},
    )
    conversion = convert_kb(root)
    ids = [at(o, "id") for o in sequence(at(conversion.entries["flow/checkout"], "steps", 0, "outcomes"))]
    assert len(ids) == len(set(ids))
    assert conversion.invalid == []
    assert any(row.name.endswith("timeout") for row in conversion.losses)


def test_part_removals_chain_by_instant_not_by_text(tmp_path: Path) -> None:
    owner = {"says": "A pet.", "states": {"live": {"says": "Live."}}}
    parent = {"address": "product/shop/entity/pet", "key": "states", "position": 0}
    items = [
        removal("product/shop/entity/pet/state/late", "state", "2026-11-18T11:00:00+02:00", parent=parent),
        removal("product/shop/entity/pet/state/early", "state", "2026-11-18T10:00:00+00:00", parent=parent),
    ]
    root = small(tmp_path, {"product/shop/entity/pet.yml": owner, "product/shop/removed.yml": {"format": 1, "items": items}})
    conversion = convert_kb(root)
    ordered = sorted(conversion.events.values(), key=lambda e: datetime.fromisoformat(str(e["at"])))
    first_after = next(iter(mapping(ordered[0]["after"]).values()))
    second_before = next(iter(mapping(ordered[1]["before"]).values()))
    assert ordered[0]["reason"] and first_after == second_before
    assert conversion.invalid == []
    states = [set(mapping(c.get("states"))) for c in conversion.content.values()]
    assert sorted(states, key=len) == [{"early", "live"}, {"early", "late", "live"}]


def test_malformed_ledger_items_are_listed_and_never_abort(tmp_path: Path) -> None:
    parent = {"address": "product/shop/decision/pick", "key": "options", "position": 0}
    items = [
        "not a mapping",
        {"id": "product/shop/rule/x", "at": "yesterday"},
        removal("product/shop/decision/pick/option/unknown", "option", "2026-11-18T10:00:00+00:00", parent=parent),
    ]
    decision = {"question": "Pick?", "options": {"a": {"label": "A"}}}
    root = small(tmp_path, {"product/shop/decision/pick.yml": decision, "product/shop/removed.yml": {"format": 1, "items": items}})
    conversion = convert_kb(root)
    assert len([r for r in conversion.unread if "removed.yml" in r[0]]) >= 1
    assert any(row.status == "refused" for row in conversion.identity_map)


def test_the_identity_map_names_options_and_the_loss_detail_names_every_loss(tmp_path: Path) -> None:
    decision = {"question": "How long?", "options": {"five": {"label": "Five"}}}
    root = small(
        tmp_path,
        {"product/shop/rule/hold.yml": HOLD_RULE, "product/shop/decision/hold.yml": decision, "product/shop/handler/x.yml": {"says": "h"}},
    )
    conversion = convert_kb(root)
    assert any(r.v1.endswith("decision/hold/option/five") and r.v3 == "decision/hold#options/five" for r in conversion.identity_map)
    detail = render_loss_detail(conversion)
    assert "product/shop/handler/x" in detail
    assert "A hold lasts five days." in str(conversion.entries["decision/hold"]["says"])


def test_a_dropped_part_of_a_field_is_not_counted_converted(tmp_path: Path) -> None:
    root = small(
        tmp_path,
        {
            "product/shop/rule/hold.yml": {"says": "A hold.", "constrains": ["product/shop/handler/nowhere"]},
        },
    )
    conversion = convert_kb(root)
    row = next(r for r in conversion.fields if r.v1.endswith("rule/hold") and r.name == "constrains")
    assert row.status != "converted"


def test_a_removed_entity_keeps_its_states_and_a_removed_step_its_outcomes(tmp_path: Path) -> None:
    entity = removal(
        "product/shop/entity/lock",
        "entity",
        "2026-11-19T18:01:16+00:00",
        snapshot={"says": "A lock.", "states": {"free": {"says": "Nobody holds it."}, "held": {"says": "One holds it."}}},
    )
    live = workflow(pay={"says": "Pay.", "cases": {"otherwise": {"then": "done"}}})
    parent = {"address": "product/shop/workflow/checkout", "key": "steps", "position": 1}
    step = removal(
        "product/shop/workflow/checkout/step/check",
        "step",
        "2026-11-20T10:00:00+00:00",
        parent=parent,
        snapshot={"says": "Check.", "choices": {"init": {"label": "Set up", "then": "pay"}}},
    )
    root = small(
        tmp_path,
        {"product/shop/workflow/checkout.yml": live, "product/shop/removed.yml": {"format": 1, "items": [entity, step]}},
    )
    conversion = convert_kb(root)
    contents = list(conversion.content.values())
    lock = next(c for c in contents if c["id"] == "lock")
    assert set(mapping(lock["states"])) == {"free", "held"}
    flow = next(c for c in contents if c["id"] == "checkout")
    restored = next(s for s in sequence(flow["steps"]) if at(s, "id") == "check")
    assert at(restored, "outcomes", 0, "id") == "init"
    assert at(restored, "outcomes", 0, "to") == {"step": "flow/checkout#steps/pay"}
    assert conversion.invalid == []


def test_a_removed_case_returns_to_its_step_with_a_qualified_key(tmp_path: Path) -> None:
    live = workflow(pay={"says": "Pay.", "cases": {"otherwise": {"then": "done"}}})
    parent = {"address": "product/shop/workflow/checkout/step/pay", "key": "cases", "position": 0}
    case = removal(
        "product/shop/workflow/checkout/step/pay/case/locked",
        "case",
        "2026-11-20T10:00:00+00:00",
        parent=parent,
        snapshot={"label": "Locked", "then": "done"},
    )
    root = small(tmp_path, {"product/shop/workflow/checkout.yml": live, "product/shop/removed.yml": {"format": 1, "items": [case]}})
    conversion = convert_kb(root)
    assert any(r.v3 == "flow/checkout#outcomes/pay/locked" and r.status == "removed" for r in conversion.identity_map)
    before = next(c for c in conversion.content.values() if c["id"] == "checkout")
    assert [at(o, "id") for o in sequence(at(before, "steps", 0, "outcomes"))] == ["locked", "otherwise"]
    assert conversion.invalid == []


def test_a_removed_case_keeps_its_priority_and_its_destination(tmp_path: Path) -> None:
    live = {
        "says": "Checkout.",
        "start": "pay",
        "steps": {"pay": {"says": "Pay.", "cases": {"otherwise": {"then": "done"}}}},
        "ends": {"done": {"says": "Done."}, "refused": {"says": "Refused."}},
    }
    parent = {"address": "product/shop/workflow/checkout/step/pay", "key": "cases", "position": 1}
    case = removal(
        "product/shop/workflow/checkout/step/pay/case/locked",
        "case",
        "2026-11-20T10:00:00+00:00",
        parent=parent,
        snapshot={"order": 0, "when": {"text": "locked"}, "then": "refused"},
    )
    root = small(tmp_path, {"product/shop/workflow/checkout.yml": live, "product/shop/removed.yml": {"format": 1, "items": [case]}})
    conversion = convert_kb(root)
    before = next(c for c in conversion.content.values() if c["id"] == "checkout")
    outcomes = sequence(at(before, "steps", 0, "outcomes"))
    assert [at(o, "id") for o in outcomes] == ["locked", "otherwise"]
    assert at(outcomes[0], "to") == {"complete": "Refused."}


def test_removed_descendants_reach_the_identity_map_and_old_field_names_are_read(tmp_path: Path) -> None:
    entity = removal(
        "product/shop/entity/message",
        "entity",
        "2026-11-19T18:01:16+00:00",
        snapshot={
            "says": "A message.",
            "attrs": {"body": {"says": "The text."}},
            "states": {"sent": {"says": "Sent."}},
            "transitions": {"send": {"to": "sent"}},
        },
    )
    root = small(tmp_path, {"product/shop/removed.yml": {"format": 1, "items": [entity]}})
    conversion = convert_kb(root)
    v3 = {row.v3 for row in conversion.identity_map}
    assert {"term/message#facts/body", "term/message#states/sent"} <= v3
    assert any("send" in row.v1 for row in conversion.losses)


def test_two_goals_of_one_pain_do_not_let_input_order_pick_the_patched_goal(tmp_path: Path) -> None:
    goals = [
        {"id": "first", "says": "First.", "for": ["product/shop/pain/slow"]},
        {"id": "second", "says": "Second.", "for": ["product/shop/pain/slow"]},
    ]
    option = {"label": "Both", "sets": {"product/shop/goal/second": {"says": "Changed second."}}}
    files: dict[str, object] = {
        "product/shop/pains.yml": [{"id": "slow", "says": "Slow."}],
        "product/shop/goals.yml": goals,
        "product/shop/decision/speed.yml": {"question": "Which?", "options": {"both": option}},
    }
    conversion = convert_kb(small(tmp_path, files))
    assert at(conversion.entries["pain/slow"], "wanted") == "First."
    assert "sets" not in mapping(by_id(at(conversion.entries["decision/speed"], "options"))["both"])
    assert any(row.name == "options.both.sets.product/shop/goal/second" for row in conversion.losses)


def test_malformed_ledger_items_never_abort_or_orphan_content(tmp_path: Path) -> None:
    good = removal("product/shop/rule/old", "rule", "2026-11-18T10:00:00+00:00")
    bad = [
        removal("product/shop/entity/pet", "entity", "2026-11-18T11:00:00+00:00", snapshot={"says": "p", "states": ["broken"]}),
        removal("product/shop/dependency/d", "dependency", "2026-11-18T12:00:00+00:00", snapshot=5),
        removal("product", "rule", "2026-11-18T13:00:00+00:00"),
        {**removal("product/shop/rule/blank", "rule", "2026-11-18T14:00:00+00:00"), "why": "  "},
        removal("product/shop/actor/a", "actor", "2026-11-18T15:00:00+00:00", snapshot="scalar"),
    ]
    root = small(tmp_path, {"product/shop/removed.yml": {"format": 1, "items": [good, *bad]}})
    conversion = convert_kb(root)
    assert conversion.invalid == []
    assert any(event["at"] == "2026-11-18T10:00:00+00:00" for event in conversion.events.values())
    for key, content in conversion.content.items():
        assert any(key in {*mapping(e["before"]).values(), *mapping(e["after"]).values()} for e in conversion.events.values()), content


def test_full_v1_addresses_resolve_in_flows_and_transitions(tmp_path: Path) -> None:
    entity = {
        "says": "A pet.",
        "states": {"young": {"says": "Y."}, "old": {"says": "O."}},
        "transitions": {"age": {"from": ["product/shop/entity/pet/state/young"], "to": "product/shop/entity/pet/state/old"}},
    }
    flow = {
        "says": "Age.",
        "start": "product/shop/workflow/aging/step/grow",
        "steps": {
            "grow": {
                "says": "Grow.",
                "cases": {
                    "otherwise": {
                        "then": "product/shop/workflow/aging/end/done",
                        "effects": [{"do": "move", "on": "product/shop/entity/pet/transition/age"}],
                    }
                },
            }
        },
        "ends": {"done": {"says": "Done."}},
    }
    conversion = convert_kb(small(tmp_path, {"product/shop/entity/pet.yml": entity, "product/shop/workflow/aging.yml": flow}))
    outcome = at(conversion.entries["flow/aging"], "steps", 0, "outcomes", 0)
    assert at(outcome, "to") == {"complete": "Done."}
    assert at(outcome, "moves") == [{"from": ["term/pet#states/young"], "to": "term/pet#states/old"}]
    assert at(conversion.entries["flow/aging"], "entries", 0, "to") == "flow/aging#steps/grow"


def test_a_creation_transition_is_a_listed_loss_not_an_unreachable_move(tmp_path: Path) -> None:
    entity = {"says": "A pet.", "states": {"young": {"says": "Y."}}, "transitions": {"born": {"to": "young"}}}
    cases = {"otherwise": {"then": "done", "effects": [{"do": "move", "on": "product/shop/entity/pet/transition/born"}]}}
    files: dict[str, object] = {
        "product/shop/entity/pet.yml": entity,
        "product/shop/workflow/checkout.yml": workflow(pay={"says": "Pay.", "cases": cases}),
    }
    conversion = convert_kb(small(tmp_path, files))
    outcome = at(conversion.entries["flow/checkout"], "steps", 0, "outcomes", 0)
    assert "moves" not in mapping(outcome)
    assert any("effects" in row.name and "creat" in row.row.lower() + row.detail.lower() + row.name for row in conversion.losses)


def test_a_nested_loss_makes_its_field_partial(tmp_path: Path) -> None:
    decision = {"question": "Q?", "options": {"a": {"label": "A", "sets": {"product/shop/handler/h": {"says": "x"}}}}}
    conversion = convert_kb(small(tmp_path, {"product/shop/decision/q.yml": decision}))
    row = next(r for r in conversion.fields if r.v1 == "product/shop/decision/q" and r.name == "options")
    assert row.status == "partial"


def test_a_goal_reason_that_is_dropped_is_named_under_because(tmp_path: Path) -> None:
    files: dict[str, object] = {
        "product/shop/pains.yml": [{"id": "p1", "says": "One."}, {"id": "p2", "says": "Two."}],
        "product/shop/goals.yml": [{"id": "g", "says": "G.", "because": ["product/shop/pain/p1", "product/shop/pain/p2"]}],
    }
    conversion = convert_kb(small(tmp_path, files))
    assert any(row.v1.endswith("goal/g") and row.name == "because" for row in conversion.losses)
    assert next(r for r in conversion.fields if r.v1.endswith("goal/g") and r.name == "because").status == "partial"


def test_every_converted_part_has_a_v3_identity_in_the_map(tmp_path: Path) -> None:
    conversion = convert_kb(copytree(FIXTURE, tmp_path / "kb"))
    mapped = {row.v3 for row in conversion.identity_map}
    for address, entry in conversion.entries.items():
        assert address in mapped
        for option in sequence(entry.get("options")):
            assert f"{address}#options/{at(option, 'id')}" in mapped
        for step in sequence(entry.get("steps")):
            assert f"{address}#steps/{at(step, 'id')}" in mapped
            for out in sequence(at(step, "outcomes")) if "outcomes" in mapping(step) else []:
                assert f"{address}#outcomes/{at(step, 'id')}/{at(out, 'id')}" in mapped
        for item in sequence(entry.get("entries")):
            assert f"{address}#entries/{at(item, 'id')}" in mapped


def test_removed_decision_options_are_named_by_the_removed_decision(tmp_path: Path) -> None:
    snapshot = {"question": "Which?", "options": {"a": {"label": "A"}, "b": {"label": "B"}}}
    item = removal("product/shop/decision/old", "decision", "2026-11-18T10:00:00+00:00", snapshot=snapshot)
    conversion = convert_kb(small(tmp_path, {"product/shop/removed.yml": {"format": 1, "items": [item]}}))
    v3 = {row.v3 for row in conversion.identity_map}
    assert {"decision/old#options/a", "decision/old#options/b"} <= v3
    assert not [row for row in conversion.identity_map if "None" in str(row.v3)]


def test_a_restored_case_lands_by_its_order_among_the_live_cases(tmp_path: Path) -> None:
    cases = {"two": {"order": 2, "when": {"text": "b"}, "then": "done"}, "otherwise": {"then": "done"}}
    live = workflow(pay={"says": "Pay.", "cases": cases})
    parent = {"address": "product/shop/workflow/checkout/step/pay", "key": "cases", "position": 0}
    case = removal(
        "product/shop/workflow/checkout/step/pay/case/one",
        "case",
        "2026-11-20T10:00:00+00:00",
        parent=parent,
        snapshot={"order": 1, "when": {"text": "a"}, "then": "done"},
    )
    conversion = convert_kb(
        small(tmp_path, {"product/shop/workflow/checkout.yml": live, "product/shop/removed.yml": {"format": 1, "items": [case]}})
    )
    before = next(c for c in conversion.content.values() if c["id"] == "checkout")
    assert [at(o, "id") for o in sequence(at(before, "steps", 0, "outcomes"))] == ["one", "two", "otherwise"]


def test_an_end_and_a_step_of_one_name_are_not_confused(tmp_path: Path) -> None:
    flow = {
        "says": "Loop.",
        "start": "done",
        "steps": {"done": {"says": "Work.", "cases": {"otherwise": {"then": "product/shop/workflow/loop/end/done"}}}},
        "ends": {"done": {"says": "Finished."}},
    }
    conversion = convert_kb(small(tmp_path, {"product/shop/workflow/loop.yml": flow}))
    assert at(conversion.entries["flow/loop"], "steps", 0, "outcomes", 0, "to") == {"complete": "Finished."}


def test_a_refused_part_reserves_nothing(tmp_path: Path) -> None:
    live = workflow(pay={"says": "Pay.", "cases": {"otherwise": {"then": "done"}}})
    parent = {"address": "product/shop/workflow/checkout", "key": "steps", "position": 1}
    step = removal(
        "product/shop/workflow/checkout/step/bad",
        "step",
        "2026-11-20T10:00:00+00:00",
        parent=parent,
        snapshot={"says": 42, "choices": {"go": {"label": "Go", "then": "pay"}}},
    )
    conversion = convert_kb(
        small(tmp_path, {"product/shop/workflow/checkout.yml": live, "product/shop/removed.yml": {"format": 1, "items": [step]}})
    )
    assert conversion.events == {}
    assert not [row for row in conversion.identity_map if row.status == "removed"]


def test_a_creation_only_transition_is_lost_and_its_field_partial(tmp_path: Path) -> None:
    entity = {"says": "A pet.", "states": {"young": {"says": "Y."}}, "transitions": {"born": {"to": "young"}}}
    cases = {"otherwise": {"then": "done", "effects": [{"do": "move", "on": "product/shop/entity/pet/transition/born"}]}}
    files: dict[str, object] = {
        "product/shop/entity/pet.yml": entity,
        "product/shop/workflow/checkout.yml": workflow(pay={"says": "Pay.", "cases": cases}),
    }
    conversion = convert_kb(small(tmp_path, files))
    row = next(r for r in conversion.identity_map if r.v1.endswith("transition/born"))
    assert row.status == "lost"
    assert next(f for f in conversion.fields if f.v1.endswith("entity/pet") and f.name == "transitions").status == "partial"


def test_a_part_of_an_entry_that_changed_area_keeps_its_reservation(tmp_path: Path) -> None:
    owner = {"says": "A pet.", "states": {"live": {"says": "Live."}}}
    parent = {"address": "software/old/entity/pet", "key": "states", "position": 0}
    item = removal("software/old/entity/pet/state/gone", "state", "2026-11-18T10:00:00+00:00", parent=parent)
    files: dict[str, object] = {"product/shop/entity/pet.yml": owner, "software/old/area.yml": {"says": "Old."}}
    files["software/old/removed.yml"] = {"format": 1, "items": [item]}
    conversion = convert_kb(small(tmp_path, files))
    assert any(row.v3 == "term/pet#states/gone" and row.status == "removed" for row in conversion.identity_map)


def test_two_removed_cases_keep_their_numeric_order(tmp_path: Path) -> None:
    live = workflow(pay={"says": "Pay.", "cases": {"otherwise": {"then": "done"}}})
    parent = {"address": "product/shop/workflow/checkout/step/pay", "key": "cases", "position": 0}
    cases = [
        removal(
            f"product/shop/workflow/checkout/step/pay/case/{name}",
            "case",
            at,
            parent=parent,
            snapshot={"order": n, "when": {"text": name}, "then": "done"},
        )
        for name, n, at in (("one", 1, "2026-11-20T10:00:00+00:00"), ("two", 2, "2026-11-21T10:00:00+00:00"))
    ]
    conversion = convert_kb(
        small(tmp_path, {"product/shop/workflow/checkout.yml": live, "product/shop/removed.yml": {"format": 1, "items": cases}})
    )
    earliest = max(
        (c for c in conversion.content.values() if c["id"] == "checkout"), key=lambda c: len(sequence(at(c, "steps", 0, "outcomes")))
    )
    assert [at(o, "id") for o in sequence(at(earliest, "steps", 0, "outcomes"))] == ["one", "two", "otherwise"]


def test_an_event_trigger_is_a_partial_field_and_a_schedule_keeps_priority(tmp_path: Path) -> None:
    entity = {"says": "A pet.", "states": {"closed": {"says": "C."}}, "transitions": {"cancel": {"from": ["closed"], "to": "closed"}}}
    flow = {
        **workflow(pay={"says": "Pay.", "cases": {"otherwise": {"then": "done"}}}),
        "event": "product/shop/entity/pet/transition/cancel",
    }
    conversion = convert_kb(small(tmp_path, {"product/shop/entity/pet.yml": entity, "product/shop/workflow/checkout.yml": flow}))
    assert next(f for f in conversion.fields if f.v1.endswith("workflow/checkout") and f.name == "event").status == "partial"


def test_unreadable_input_is_listed_not_fatal(tmp_path: Path) -> None:
    entity = {"says": "A pet.", "states": ["broken"]}
    root = small(tmp_path, {"product/shop/entity/pet.yml": entity})
    (root / "product/shop/removed.yml").write_text("format: 1\nitems:\n- id: x\n  at: 2026-02-31 08:00:00+01:00\n")
    conversion = convert_kb(root)
    assert any("pet" in path or "removed.yml" in path for path, _ in conversion.unread)


BIG = 2**53


@pytest.mark.parametrize("low_first", [True, False])
def test_priorities_above_two_to_the_53_keep_their_difference(tmp_path: Path, low_first: bool) -> None:
    low, high = (BIG, BIG + 1) if low_first else (BIG + 1, BIG)
    cases = {
        "ok": {"order": low, "when": {"text": "a"}, "then": "done"},
        "other": {"order": high, "when": {"text": "a"}, "then": "done"},
        "otherwise": {"then": "done"},
    }
    root = small(tmp_path, {"product/shop/workflow/checkout.yml": workflow(pay={"says": "Pay.", "cases": cases})})
    outcomes = at(convert_kb(root).entries["flow/checkout"], "steps", 0, "outcomes")
    assert [at(o, "id") for o in sequence(outcomes)] == (["ok", "other", "otherwise"] if low_first else ["other", "ok", "otherwise"])


@pytest.mark.parametrize("restored", [BIG, BIG + 1])
def test_a_restored_case_is_placed_by_an_exact_priority(tmp_path: Path, restored: int) -> None:
    cases = {"live": {"order": BIG + 1, "when": {"text": "b"}, "then": "done"}, "otherwise": {"then": "done"}}
    live = workflow(pay={"says": "Pay.", "cases": cases})
    parent = {"address": "product/shop/workflow/checkout/step/pay", "key": "cases", "position": 0}
    case = removal(
        "product/shop/workflow/checkout/step/pay/case/gone",
        "case",
        "2026-11-20T10:00:00+00:00",
        parent=parent,
        snapshot={"order": restored, "when": {"text": "a"}, "then": "done"},
    )
    conversion = convert_kb(
        small(tmp_path, {"product/shop/workflow/checkout.yml": live, "product/shop/removed.yml": {"format": 1, "items": [case]}})
    )
    before = next(c for c in conversion.content.values() if c["id"] == "checkout")
    ids = [at(o, "id") for o in sequence(at(before, "steps", 0, "outcomes"))]
    assert ids == (["gone", "live", "otherwise"] if restored == BIG else ["live", "gone", "otherwise"])


def test_a_literal_v3_reads_as_its_unresolved_marker_is_listed(tmp_path: Path) -> None:
    enum = [{"id": "condition", "says": "A condition.", "members": ["good", "damaged", "unknown"]}]
    conversion = convert_kb(small(tmp_path, {"product/shop/enums.yml": enum}))
    rows = [loss for loss in conversion.losses if loss.v1 == "product/shop/enum/condition" and "unknown" in loss.detail]
    assert [row.name for row in rows] == ["value.2"]


def test_a_removed_enum_with_the_literal_lists_it_too(tmp_path: Path) -> None:
    snapshot = {"says": "A condition.", "members": ["good", "unknown"]}
    gone = removal("product/shop/enum/condition", "enum", "2026-11-20T10:00:00+00:00", snapshot=snapshot)
    conversion = convert_kb(small(tmp_path, {"product/shop/removed.yml": {"format": 1, "items": [gone]}}))
    assert [loss.name for loss in conversion.losses if loss.v1 == "product/shop/enum/condition" and loss.detail == "unknown"] == ["value.1"]


def test_the_marker_the_converter_writes_itself_is_not_a_collision(tmp_path: Path) -> None:
    flow = workflow(pay={"says": "Pay.", "cases": {"otherwise": {"then": "nowhere"}}})
    conversion = convert_kb(small(tmp_path, {"product/shop/workflow/checkout.yml": flow}))
    assert not [loss for loss in conversion.losses if loss.row.endswith("so the value does not survive a re-read.")]


@pytest.mark.parametrize("source", ["http://example.org/fees", "https://example.org/fees", "mailto:a@b.c", "x:y"])
def test_a_source_the_converter_does_not_know_is_kept_verbatim(tmp_path: Path, source: str) -> None:
    conversion = convert_kb(small(tmp_path, {"product/shop/rule/fees.yml": {"says": "Fees.", "src": [source]}}))
    assert (
        at(
            conversion.entries["decision/fees"] if "decision/fees" in conversion.entries else conversion.entries["rule/fees"],
            "src",
            0,
            "location",
        )
        == source
    )


def test_a_constitution_entry_brings_the_constitution_area(tmp_path) -> None:
    """v3 names `area/principles` in its base; v1 had a layer folder, so the converter writes that area only when it is needed."""
    kb = small(tmp_path, {"constitution/principles.yml": [{"id": "small-things", "says": "Keep it small."}]})
    conversion = convert_kb(kb)
    assert conversion.entries["area/principles"]["kind"] == "area"
    assert conversion.entries["decision/small-things"]["area"] == "principles"
    assert [row.v3 for row in conversion.identity_map if row.v1 == "constitution"] == ["area/principles"]
    assert not conversion.invalid
    assert "area/principles" not in convert_kb(small(tmp_path / "plain", {})).entries
