"""Stale inspection refuses a batch before applying any member (ogy-9ncx)."""

from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from shutil import copytree
from typing import cast

import any_yaml
import pytest
from tests.v3_protection import DECISION, encoded_policy, shop
from tests.v3_records import edit_options, load_fixture, patch_record, record_answer, write_answer

from ogy.v3.assignments import effective_answers
from ogy.v3.candidates import option_snapshot, reviewed_history
from ogy.v3.cli import check, run
from ogy.v3.history_events import seal_answer
from ogy.v3.inspections import binding_value, fingerprint
from ogy.v3.model import ApprovalClaim, EffectiveAnswer, Record, Supersession, literal_data, parse_fields
from ogy.v3.records import record_data
from ogy.v3.snapshot import base_path, load
from ogy.v3.transactions import preview_batch
from ogy.v3.values import FillValue, Unresolved, Value

SHOP = Path("tests/fixtures/v3/pet-shop")


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("binding", [False, True])
@pytest.mark.parametrize("change", ["reviewed", "candidate", "unrelated"])
def test_cross_call_save_checks_only_carried_reviewed_meaning(tmp_path, capsys, layout, binding, change):
    """ogy-njo7: Given a CLI preview, a later save refuses changed carried meaning only."""
    root = tmp_path / layout
    copytree(SHOP, root)
    decision = "decision/hold-policy"
    write_answer(root, decision, "long", identity="first")
    snapshot = load(root)
    any_yaml.replace(root / "parameter/hold.yml", {**record_data(snapshot.entries["parameter/hold"]), "value": 5})
    snapshot = load(root)
    batch: Value = {
        "members": [{"address": "area/shop", "patch": {"says": "Updated shop."}}],
        "inspection": {
            "targets": [{"address": "area/shop", "seen": fingerprint(record_data(snapshot.entries["area/shop"]))}],
            "bindings": [{"address": decision, "seen": fingerprint(binding_value(snapshot, decision))}] if binding else [],
        },
    }
    batch_file = tmp_path / "batch.yml"
    any_yaml.replace(batch_file, batch)
    assert run(["put", str(root), "--preview", "--file", str(batch_file)]) == 0
    assert "preview valid" in capsys.readouterr().out
    if change == "reviewed":
        write_answer(root, decision, "short", identity="second", synthetic=True)
        event_path = root / "history/events/second.yml"
        event = record_data(load(root).history.events["second"])
        event["supersedes"] = [{"event": "first", "target": "parameter/hold", "fields": []}]
        any_yaml.replace(event_path, literal_data(seal_answer("second", event)))
        any_yaml.replace(root / "parameter/hold.yml", {**record_data(snapshot.entries["parameter/hold"]), "value": 3})
    elif change == "candidate":
        options = [record_data(option) for option in snapshot.entries[decision].options()]
        options[1]["sets"] = {"parameter/hold": {"value": 2, "unit": "calendar days"}}
        any_yaml.replace(root / "decision/hold-policy.yml", {**record_data(snapshot.entries[decision]), "options": options})
    else:
        any_yaml.replace(root / "actor/clerk.yml", {**record_data(snapshot.entries["actor/clerk"]), "says": "Shop clerk."})
    before = {path: path.read_bytes() for path in tmp_path.rglob("*.yml")}
    refused = binding and change == "reviewed"
    assert run(["put", str(root), "--file", str(batch_file)]) == (3 if refused else 0)
    output = capsys.readouterr().out
    if refused:
        assert "R2 decision/hold-policy" in output
        assert "displayed binding is missing or stale" in output
        assert {path: path.read_bytes() for path in tmp_path.rglob("*.yml")} == before
    else:
        assert "candidate saved atomically" in output
        saved = load(root)
        assert saved.entries["area/shop"].text("says") == "Updated shop."
        assert saved.entries["parameter/hold"].value("value") == (3 if change == "reviewed" else 5)


def hypothetical_base(case):
    snapshot = shop()
    if case in {"data-only", "round-trip"}:
        snapshot = option_snapshot(snapshot, Record({"id": "draft", "sets": {"pain/draft-only": {"area": "shop", "says": "Draft."}}}))
    if case == "data-only":
        return snapshot
    if case == "round-trip":
        for choice in ("short", "long"):
            snapshot = option_snapshot(snapshot, Record({"id": choice, "sets": {DECISION: {"proposal": {"chose": choice}}}}))
        return snapshot
    remote, policy = "parameter/remote", "decision/remote-policy"
    snapshot.answers = None
    long = record_data(snapshot.entries[DECISION].options()[1])
    snapshot.add(Record({"id": "remote", "kind": "parameter", "area": "shop", "because": [policy], "value": 5, "unit": "days"}))
    snapshot.add(Record({"id": "remote-problem", "kind": "pain", "area": "shop", "says": "Remote holds need a duration."}))
    approved: Value = {"id": "long", "sets": {remote: {"value": 5}}}
    snapshot.add(
        Record(
            {
                "id": "remote-policy",
                "kind": "decision",
                "area": "shop",
                "because": ["pain/remote-problem"],
                "uses": [remote],
                "options": [approved],
            }
        )
    )
    # Retain the reviewed answer before adding checking-only evidence.
    record_answer(snapshot, policy, "long", identity="remote")
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)), ApprovalClaim(remote, (("value",),)))
    outer = Record(
        {
            "id": "outer",
            "sets": {
                remote: {"value": 3},
                policy: {"options": [{"id": "long", "sets": {remote: {"value": 3}}}]},
                DECISION: {"options": [long, {"id": "inner", "sets": {remote: {"value": 4}}}]},
            },
        }
    )
    snapshot.entries[policy].write("options", [approved, record_data(outer)])
    snapshot = option_snapshot(snapshot, outer)
    if case == "nested-round-trip":
        for choice in ("inner", "long"):
            snapshot = option_snapshot(snapshot, Record({"id": choice, "sets": {DECISION: {"proposal": {"chose": choice}}}}))
    return snapshot


def description_batch(snapshot) -> dict[str, Value]:
    return {
        "members": [{"address": "parameter/hold", "patch": {"says": "Shop hold duration."}}],
        "inspection": {"targets": [{"address": "parameter/hold", "seen": fingerprint(record_data(snapshot.entries["parameter/hold"]))}]},
    }


@pytest.mark.parametrize("case", ["data-only", "round-trip", "nested-scopes", "nested-round-trip"])
def test_hypothetical_bases_cannot_authorize_inspected_edits(case):
    """ogy-lmpg A14/A15: provenance survives data-only effects and nested selection round trips."""
    snapshot = hypothetical_base(case)
    before = deepcopy(snapshot)
    result = preview_batch(snapshot, description_batch(snapshot))
    assert result.snapshot is None and not result.can_save, result.findings
    assert any(f.check == "R2" for f in result.findings)
    assert snapshot == before


@pytest.mark.parametrize("case", ["data-only", "round-trip", "nested-scopes", "nested-round-trip"])
@pytest.mark.parametrize("envelope", [False, True])
def test_detached_edits_keep_hypothetical_provenance(case, envelope):
    """ogy-lmpg: detached exploration works but cannot launder a projected base for storage."""
    snapshot = hypothetical_base(case)
    batch = description_batch(snapshot)
    result = preview_batch(snapshot, batch if envelope else batch["members"], preview_only=True)
    assert result.snapshot is not None and not result.can_save, result.findings
    assert result.snapshot.entries.keys() == snapshot.entries.keys()
    assert reviewed_history(result.snapshot) == reviewed_history(snapshot)
    assert result.snapshot.hypothetical
    protected = preview_batch(result.snapshot, description_batch(result.snapshot))
    assert protected.snapshot is None and not protected.can_save


@pytest.mark.parametrize("encoding", ["inline", "explicit", "mirrored"])
def test_reviewed_bases_still_authorize_inspected_edits(encoding):
    """ogy-lmpg: genuine reviewed bases retain history and raw assent through unrelated edits."""
    snapshot = shop()
    snapshot.answers = None
    encoded_policy(snapshot, encoding)
    before = deepcopy(snapshot)
    result = preview_batch(snapshot, description_batch(snapshot))
    assert result.snapshot is not None and result.can_save, result.findings
    assert not result.snapshot.hypothetical
    assert reviewed_history(result.snapshot) == reviewed_history(before)
    assert record_data(result.snapshot.entries[DECISION]) == record_data(before.entries[DECISION])
    assert snapshot == before


@pytest.mark.parametrize("reverse", [False, True])
def test_signed_zero_prescriptions_refuse_inspection_in_either_answer_order(reverse):
    """ogy-sr4b: Round-2 B1: signed-zero projections cannot select a binding by answer order."""
    snapshot = load_fixture(SHOP)
    owner = "decision/hold-policy"
    snapshot.add(Record({"kind": "parameter", "id": "scale", "area": "shop", "value": 0.0, "unit": "degrees"}))
    options = [Record({"id": "short", "sets": {"parameter/scale": {"value": value}}}) for value in (0.0, -0.0)]
    snapshot.entries[owner].write("options", [record_data(options[0]), {"id": "long"}])
    snapshot.answers = tuple(EffectiveAnswer(str(index), owner, option) for index, option in enumerate(options))
    if reverse:
        snapshot.answers = tuple(reversed(snapshot.answers))
    batch: Value = {
        "members": [],
        "inspection": {
            "bindings": [
                {
                    "address": "parameter/scale",
                    "path": ["value"],
                    "decision": owner,
                    "option": "short",
                    "seen": fingerprint(0.0),
                }
            ]
        },
    }
    assert binding_value(snapshot, "parameter/scale", ("value",), owner, "short") is Unresolved.MISSING
    result = preview_batch(snapshot, batch)
    assert not result.can_save and any(finding.check == "R2" for finding in result.findings)


@pytest.mark.parametrize("edit", ["empty", "omitted", "base-value"])
def test_empty_edited_candidate_invalidates_a_reviewed_projection_binding(edit):
    """ogy-sr4b: Round-2 B2: dropping effects projects the base value and must not retain old assent."""
    snapshot = load_fixture(SHOP)
    owner = "decision/hold-policy"
    snapshot.entries["parameter/hold"].write("value", 5)
    snapshot.answers = (EffectiveAnswer("reviewed", owner, snapshot.entries[owner].options()[0]),)
    seen = fingerprint(binding_value(snapshot, "parameter/hold", ("value",), owner, "short"))
    choice = edit_options(snapshot.entries[owner])[0]
    if edit == "omitted":
        choice.drop("sets")
    else:
        choice.write("sets", {} if edit == "empty" else {"parameter/hold": {"value": 5}})
    batch: Value = {
        "members": [],
        "inspection": {
            "bindings": [
                {
                    "address": "parameter/hold",
                    "path": ["value"],
                    "decision": owner,
                    "option": "short",
                    "seen": seen,
                }
            ]
        },
    }
    result = preview_batch(snapshot, batch)
    assert not result.can_save and any(finding.check == "R2" for finding in result.findings)


@pytest.mark.parametrize("inspection", [None, {}, {"targets": []}])
@pytest.mark.parametrize("operation,address", [("patch", "parameter/hold"), ("create", "pain/new")])
def test_save_requires_inspection_for_each_member(inspection, operation, address):
    """ogy-9ncx: An omitted read cannot authorize a stale patch or an unchecked create."""
    snapshot = load_fixture(SHOP)
    snapshot.entries["parameter/hold"].write("value", 5)
    batch: dict[str, Value] = {"members": [{"address": address, operation: {"area": "shop"}}]}
    if inspection is not None:
        batch["inspection"] = inspection
    result = preview_batch(snapshot, batch, preview_only=False)
    assert result.snapshot is None
    assert {finding.check for finding in result.findings} == {"R2"}
    assert {finding.subject for finding in result.findings} == {address}


@pytest.mark.parametrize(
    "second",
    [
        {"address": "actor/clerk", "patch": {"says": "Clerk."}},
        {"address": "pain/new", "create": {"area": "shop"}},
    ],
)
def test_partial_inspection_cannot_save_two_targets(second):
    snapshot = load_fixture(SHOP)
    batch: Value = {
        "members": [{"address": "parameter/hold", "patch": {"value": 5}}, second],
        "inspection": {"targets": [{"address": "parameter/hold", "seen": fingerprint(record_data(snapshot.entries["parameter/hold"]))}]},
    }
    result = preview_batch(snapshot, batch)
    assert result.snapshot is None
    assert [(finding.check, finding.subject) for finding in result.findings] == [("R2", second["address"])]


def test_uninspected_preview_is_explicitly_unsaveable():
    batch: Value = [{"address": "parameter/hold", "patch": {"value": 5}}]
    preview = preview_batch(load_fixture(SHOP), batch)
    assert preview.snapshot is not None and preview.preview_only
    assert not preview.can_save
    assert preview_batch(load_fixture(SHOP), batch, preview_only=False).findings[0].check == "R2"


def test_repeated_answer_with_empty_superseded_projection_keeps_binding():
    snapshot = load_fixture(SHOP)
    decision = "decision/hold-policy"
    short = snapshot.entries[decision].options()[0]
    snapshot.answers = (EffectiveAnswer("first", decision, short),)
    seen = fingerprint(binding_value(snapshot, "parameter/hold", ("value",), decision, "short"))
    snapshot.answers += (EffectiveAnswer("second", decision, short, (Supersession("first", "parameter/hold", ((),)),)),)
    batch: Value = {
        "members": [],
        "inspection": {
            "bindings": [{"address": "parameter/hold", "path": ["value"], "decision": decision, "option": "short", "seen": seen}]
        },
    }
    result = preview_batch(snapshot, batch)
    assert binding_value(snapshot, "parameter/hold", ("value",), decision, "short") == 3
    assert result.snapshot is not None and not result.findings


def test_changed_shop_hold_rejects_entire_batch(tmp_path, capsys, v3_fixtures):
    """Given an inspected hold, changing it requires showing it again to the agent."""
    snapshot = load_fixture(SHOP)
    batch: Value = {
        "members": [{"address": "parameter/hold", "patch": {"value": 7}}],
        "inspection": {"targets": [{"address": "parameter/hold", "seen": fingerprint(record_data(snapshot.entries["parameter/hold"]))}]},
    }
    assert preview_batch(snapshot, batch).can_save
    changed = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"value": 5}}]).snapshot
    assert changed is not None
    before = deepcopy(changed)
    result = preview_batch(changed, batch)
    assert result.snapshot is None and changed == before
    assert len(result.findings) == 1
    finding = result.findings[0]
    assert finding.check == "R2" and finding.subject == "parameter/hold"
    assert finding.responsible_party == "agent" and finding.category == "integrity"
    assert not finding.next_action.startswith("ask:")
    assert finding.addresses == ("parameter/hold",)
    batch_file = tmp_path / "batch.yml"
    any_yaml.replace(batch_file, batch)
    assert run(["put", str(v3_fixtures / "pet-shop"), "--preview", "--file", str(batch_file)]) == 0
    assert "preview valid" in capsys.readouterr().out
    root = tmp_path / "entries"
    copytree(SHOP, root)
    path = root / "parameter/hold.yml"
    any_yaml.replace(path, {**record_data(snapshot.entries["parameter/hold"]), "value": 5})
    stored = {path: path.read_bytes() for path in root.rglob("*.yml")}
    assert run(["put", str(root), "--preview", "--file", str(batch_file)]) == 3
    assert "R2 parameter/hold" in capsys.readouterr().out
    assert {path: path.read_bytes() for path in root.rglob("*.yml")} == stored


@pytest.mark.parametrize("address", ["parameter/hold", "pain/HOLD", "term/HoLd"])
def test_absence_assertion_detects_base_wide_create_collisions(address):
    snapshot = load_fixture(SHOP)
    batch: Value = {
        "members": [{"address": address, "create": {"area": "shop"}}],
        "inspection": {"absent": [address]},
    }
    result = preview_batch(snapshot, batch)
    assert result.snapshot is None
    assert result.findings[0].check == "R2"
    assert "parameter/hold" in result.findings[0].addresses


def test_absence_assertion_uses_unicode_normalizer_and_allows_own_create():
    snapshot = load_fixture(SHOP)
    batch: Value = {
        "members": [{"address": "pain/café", "create": {"area": "shop"}}],
        "inspection": {"absent": ["pain/café"]},
    }
    created = preview_batch(snapshot, batch).snapshot
    assert created is not None
    collision: Value = {"members": [], "inspection": {"absent": ["term/cafe\u0301"]}}
    assert preview_batch(created, collision).findings[0].check == "R2"
    assert preview_batch(snapshot, batch).snapshot is not None


@pytest.mark.parametrize("patch,stale", [({"value": 5}, True), ({"says": "Another description."}, False)])
def test_displayed_field_binding_ignores_unrelated_fields(patch, stale):
    snapshot = load_fixture(SHOP)
    seen = fingerprint(binding_value(snapshot, "parameter/hold", ("value",)))
    batch: Value = {"members": [], "inspection": {"bindings": [{"address": "parameter/hold", "path": ["value"], "seen": seen}]}}
    changed = preview_batch(snapshot, [{"address": "parameter/hold", "patch": patch}]).snapshot
    assert changed is not None
    result = preview_batch(changed, batch)
    assert (result.snapshot is None) == stale
    if stale:
        assert result.findings[0].check == "R2" and result.findings[0].field_path == "value"


def test_unrelated_entry_passes_but_whole_target_includes_all_fields():
    snapshot = load_fixture(SHOP)
    batch: Value = {
        "members": [],
        "inspection": {"targets": [{"address": "parameter/hold", "seen": fingerprint(record_data(snapshot.entries["parameter/hold"]))}]},
    }
    unrelated = preview_batch(snapshot, [{"address": "actor/clerk", "patch": {"says": "Shop clerk."}}]).snapshot
    assert unrelated is not None and preview_batch(unrelated, batch).snapshot is not None
    same_entry = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"says": "Changed."}}]).snapshot
    assert same_entry is not None and preview_batch(same_entry, batch).snapshot is None


def test_option_binding_uses_surviving_effective_view():
    snapshot = load_fixture(SHOP)
    decision = "decision/hold-policy"
    option = snapshot.entries[decision].options()[0]
    snapshot.answers = (EffectiveAnswer("reviewed", decision, option),)
    seen = fingerprint(binding_value(snapshot, "parameter/hold", ("value",), decision, "short"))
    batch: Value = {
        "members": [],
        "inspection": {
            "bindings": [{"address": "parameter/hold", "path": ["value"], "decision": decision, "option": "short", "seen": seen}]
        },
    }
    labelled = deepcopy(snapshot)
    edit_options(labelled.entries[decision])[0].write("label", "The same hold.")
    assert preview_batch(labelled, batch).snapshot is not None
    changed = deepcopy(snapshot)
    patch_record(edit_options(changed.entries[decision])[0]).child("parameter/hold").write("value", 9)
    assert preview_batch(changed, batch).findings[0].check == "R2"
    changed.answers = (EffectiveAnswer("new", decision, Record({"id": "short", "sets": {"parameter/hold": {"value": 8}}})),)
    assert preview_batch(changed, batch).findings[0].check == "R2"
    pending = replace(snapshot, answers=())
    pending_seen = fingerprint(binding_value(pending, "parameter/hold", ("value",), decision, "short"))
    assert pending_seen == seen
    changed.answers = ()
    assert preview_batch(changed, batch).findings[0].check == "R2"


def test_option_binding_cannot_hide_a_changed_candidate_behind_its_reviewed_id():
    """ogy-sr4b: Sonnet D: bindings disclose the same distinct candidate effects checked for identity."""
    snapshot = load_fixture(SHOP)
    owner = "decision/hold-policy"
    snapshot.answers = (EffectiveAnswer("reviewed", owner, snapshot.entries[owner].options()[0]),)
    patch_record(edit_options(snapshot.entries[owner])[0]).child("parameter/hold").write("value", 9)
    assert binding_value(snapshot, "parameter/hold", ("value",), owner, "short") is Unresolved.MISSING


def test_decision_binding_observes_effective_prescriptions_only():
    snapshot = load_fixture(SHOP)
    address = "decision/hold-policy"
    short, long = snapshot.entries[address].options()
    snapshot.answers = (EffectiveAnswer("a", address, long),)
    batch: Value = {
        "members": [],
        "inspection": {"bindings": [{"address": address, "seen": fingerprint(binding_value(snapshot, address))}]},
    }
    snapshot.entries[address].child("proposal").write("chose", "long")
    assert preview_batch(snapshot, batch).snapshot is not None
    snapshot.answers = (EffectiveAnswer("b", address, short),)
    assert preview_batch(snapshot, batch).findings[0].check == "R2"


def test_effective_binding_is_independent_of_prescription_mapping_order():
    snapshot = load_fixture(SHOP)
    address = "decision/hold-policy"
    option = Record({"id": "short", "sets": {"parameter/hold": {"value": 3, "unit": "calendar days"}}})
    snapshot.answers = (EffectiveAnswer("a", address, option),)
    seen = fingerprint(binding_value(snapshot, address))
    reordered = Record({"id": "short", "sets": {"parameter/hold": {"unit": "calendar days", "value": 3}}})
    snapshot.answers = (EffectiveAnswer("a", address, reordered),)
    assert fingerprint(binding_value(snapshot, address)) == seen


def test_effective_option_without_effects_still_displays_unchanged_target():
    snapshot = load_fixture(SHOP)
    address = "decision/hold-policy"
    snapshot.answers = (EffectiveAnswer("keep", address, Record({"id": "short"})),)
    assert binding_value(snapshot, "parameter/hold", ("value",), address, "short") == 3
    batch: Value = {
        "members": [],
        "inspection": {
            "bindings": [{"address": "parameter/hold", "path": ["value"], "decision": address, "option": "short", "seen": fingerprint(3)}]
        },
    }
    assert preview_batch(snapshot, batch).snapshot is not None


def test_missing_targets_and_bindings_report_every_changed_card_without_mutation():
    snapshot = load_fixture(SHOP)
    batch: Value = {
        "members": [{"address": "parameter/hold", "patch": {"value": 10}}],
        "inspection": {
            "targets": [
                {"address": "parameter/missing", "seen": fingerprint({})},
                {"address": "parameter/hold", "seen": fingerprint(record_data(snapshot.entries["parameter/hold"]))},
            ],
            "absent": ["pain/hold"],
            "bindings": [{"address": "parameter/hold", "path": ["value"], "seen": "changed"}],
        },
    }
    before = deepcopy((snapshot, batch))
    result = preview_batch(snapshot, batch)
    assert result.snapshot is None
    assert len({finding.identity for finding in result.findings}) == 3
    assert all(finding.check == "R2" and finding.snapshot == snapshot.context for finding in result.findings)
    assert (snapshot, batch) == before


def test_reserved_absence_and_missing_projection_fail():
    snapshot = replace(load_fixture(SHOP), reserved_ids=frozenset({"Gone"}))
    batch: Value = {
        "members": [],
        "inspection": {
            "absent": ["pain/gone"],
            "bindings": [{"address": "parameter/hold", "decision": "decision/hold-policy", "option": "gone", "seen": fingerprint(3)}],
        },
    }
    result = preview_batch(snapshot, batch)
    assert result.snapshot is None and len(result.findings) == 2
    assert all(finding.check == "R2" for finding in result.findings)


@pytest.mark.parametrize(
    "left,right",
    [
        (True, 1),
        (1, 1.0),
        (1, "1"),
        (None, Unresolved.MISSING),
        ("unknown", Unresolved.UNKNOWN),
        ({"fill": "x"}, FillValue("x")),
        ([1, 2], [2, 1]),
    ],
)
def test_fingerprints_preserve_literal_types(left, right):
    assert fingerprint(left) != fingerprint(right)


def test_fingerprints_ignore_mapping_order_and_yaml_formatting():
    assert fingerprint({"a": [1, True], "b": "é"}) == fingerprint({"b": "é", "a": [1, True]})
    assert fingerprint(cast("Value", any_yaml.load_plain("a: 1\nb: true"))) == fingerprint(
        cast("Value", any_yaml.load_plain("{b: true, a: 1}"))
    )


@pytest.mark.parametrize("seen", [None, "", "altered"])
def test_missing_or_altered_binding_fails_even_for_answer_path(seen):
    snapshot = load_fixture(SHOP)
    batch: Value = {"members": [], "inspection": {"bindings": [{"address": "decision/hold-policy", "path": ["answer"], "seen": seen}]}}
    result = preview_batch(snapshot, batch)
    assert result.snapshot is None
    assert result.findings[0].check == "R2" and result.findings[0].responsible_party == "agent"


@pytest.mark.parametrize(
    "inspection",
    [
        False,
        {"unexpected": []},
        {"targets": [True]},
        {"bindings": [{"address": "parameter/hold", "path": [1]}]},
        {"bindings": [{"address": "parameter/hold", "option": "short"}]},
    ],
)
def test_malformed_inspection_is_r1(inspection):
    result = preview_batch(load_fixture(SHOP), {"members": [], "inspection": inspection})
    assert result.snapshot is None and result.findings[0].check == "R1"


def identified_fill_edit(root, case):
    source = load(root)
    original = cast("list[dict[str, Value]]", record_data(source.entries["flow/launch"])["steps"])
    steps = deepcopy(original)
    reserve, wait = steps
    if case.startswith("unidentified"):
        effect: dict[str, Value] = {"verify": [{"runner": FillValue("action")}, {"runner": "known"}]}
        patch: dict[str, Value] = {"verify": [{"runner": FillValue("action")}, {"runner": "changed"}]}
        if case == "unidentified-transfer":
            patch["verify"] = [{"runner": "known"}, {"runner": FillValue("action")}]
    else:
        if case.startswith("step"):
            reserve["does"] = FillValue("action")
        else:
            outcomes = cast("list[dict[str, Value]]", reserve["outcomes"])
            outcomes[0]["label"] = FillValue("action")
            outcomes.append({"id": "other", "label": "Other result", "to": {"complete": "Done"}})
        effect = {"steps": cast("Value", deepcopy(steps))}
        if case == "step-transfer":
            reserve["does"] = original[0]["does"]
            wait["does"] = FillValue("action")
        elif case == "outcome-replace":
            cast("list[dict[str, Value]]", reserve["outcomes"])[0]["id"] = "replacement"
        elif case == "outcome-anonymous":
            cast("list[dict[str, Value]]", reserve["outcomes"])[0].pop("id")
        elif case == "outcome-move":
            cast("list[dict[str, Value]]", reserve["outcomes"]).reverse()
        elif case == "ancestor-replace":
            reserve["id"] = "replacement"
        elif case == "ancestor-transfer":
            wait["outcomes"] = deepcopy(reserve["outcomes"])
            reserve["outcomes"] = original[0]["outcomes"]
        if case in {"step-transfer", "step-move", "outcome-move", "ancestor-transfer"}:
            steps.reverse()
        patch = {"steps": cast("Value", steps)}
    target = "parameter/hold" if case.startswith("unidentified") else "flow/launch"
    source = option_snapshot(source, Record(parse_fields({"id": "draft", "sets": {target: effect}}, "Option")))
    return source, [{"address": target, "patch": patch}]


@pytest.mark.parametrize("layout", ["entries", "direct"])
@pytest.mark.parametrize("surface", ["api", "cli"])
@pytest.mark.parametrize(
    "case",
    [
        "step-transfer",
        "step-move",
        "outcome-replace",
        "outcome-anonymous",
        "outcome-move",
        "ancestor-replace",
        "ancestor-transfer",
        "unidentified-kept",
        "unidentified-transfer",
    ],
)
def test_inherited_fills_follow_qualified_parts(tmp_path, monkeypatch, capsys, layout, surface, *, case):
    """ogy-5x56 A1: moving a part retains its hole; changing any ancestor cannot transfer it."""
    root = tmp_path / layout
    copytree(SHOP, root)
    source, members = identified_fill_edit(root, case)
    assert not [f for f in check(source) if f.check == "R1"]
    before = deepcopy(source)
    accepted = case in {"step-move", "outcome-move", "unidentified-kept"}
    if surface == "cli":
        monkeypatch.setattr("ogy.v3.storage.load", lambda *args, **kwargs: deepcopy(source))
        batch_file = tmp_path / "batch.yml"
        any_yaml.replace(batch_file, literal_data(cast("Value", members)))
        assert run(["put", str(root), "--preview", "--file", str(batch_file)]) == (0 if accepted else 3)
        assert ("R1 " in capsys.readouterr().out) is not accepted
    else:
        result = preview_batch(source, cast("Value", members))
        assert (result.snapshot is not None) is accepted, result.findings
        assert any(f.check == "R1" for f in result.findings) is not accepted
        if not accepted:
            assert any(f.variant.value == "R1.entry-shape" for f in result.findings), result.findings
        if result.snapshot is not None:
            assert result.snapshot.hypothetical and not result.can_save
    assert source == before


@pytest.mark.parametrize("layout", ["entries", "direct"])
@pytest.mark.parametrize("surface", ["api", "cli"])
@pytest.mark.parametrize("field", ["value", "verify"])
@pytest.mark.parametrize("reviewed", [False, True])
def test_detached_unrelated_edit_preserves_projected_fills(tmp_path, monkeypatch, capsys, layout, surface, *, field, reviewed):
    """ogy-5x56: inherited option holes remain hypothetical across an unrelated detached edit."""
    root = tmp_path / layout
    root.mkdir()
    any_yaml.replace(base_path(root), {"format": "ogy-v3", "constitution": "area/constitution"})
    any_yaml.replace(root / "area/work.yml", {"id": "work", "kind": "area", "area": "work", "says": "Working requirements."})
    any_yaml.replace(root / "parameter/p.yml", {"id": "p", "kind": "parameter", "area": "work", "value": 5, "unit": "days"})
    if reviewed:
        known: Value = 5 if field == "value" else [{"runner": "adapter"}]
        any_yaml.replace(
            root / "decision/policy.yml",
            {
                "id": "policy",
                "kind": "decision",
                "area": "work",
                "because": ["unknown"],
                "options": [{"id": "approved", "sets": {"parameter/p": {field: known}}}],
            },
        )
        write_answer(root, "decision/policy", "approved")
    source = load(root)
    effect: Value = {"value": FillValue("amount")} if field == "value" else {"verify": [{"runner": FillValue("adapter")}]}
    option = Record(parse_fields({"id": "specify", "sets": {"parameter/p": effect}}, "Option"))
    source = option_snapshot(source, option)
    answers = deepcopy(effective_answers(source))
    assert bool(answers) is reviewed
    assert not [f for f in check(source) if f.check == "R1"]
    before = deepcopy(source)
    members: list[Value] = [{"address": "parameter/p", "patch": {"says": "Duration of a hold."}}]
    if surface == "cli":
        observed = []

        def capture(snapshot, batch):
            result = preview_batch(snapshot, batch)
            observed.append(result)
            return result

        monkeypatch.setattr("ogy.v3.cli_put.preview_batch", capture)
        monkeypatch.setattr("ogy.v3.storage.load", lambda *args, **kwargs: deepcopy(source))
        batch_file = tmp_path / "batch.yml"
        any_yaml.replace(batch_file, members)
        assert run(["put", str(root), "--preview", "--file", str(batch_file)]) == 0
        assert "R1 " not in capsys.readouterr().out
        result = observed[0]
    else:
        result = preview_batch(source, members)
    assert result.snapshot is not None and not result.can_save, result.findings
    assert result.snapshot.hypothetical
    assert effective_answers(result.snapshot) == answers
    assert record_data(result.snapshot.entries["parameter/p"])[field] == record_data(source.entries["parameter/p"])[field]
    assert not [f for f in check(result.snapshot) if f.check == "R1"]
    assert source == before


@pytest.mark.parametrize("layout", ["entries", "direct"])
@pytest.mark.parametrize("surface", ["api", "cli"])
@pytest.mark.parametrize("replacement", [FillValue("new"), {"fill": "new"}, FillValue("amount")])
def test_detached_projection_refuses_new_direct_fills(tmp_path, monkeypatch, capsys, layout, surface, *, replacement):
    """ogy-5x56: retaining an inherited hole never authorizes a new direct hole."""
    source = option_snapshot(shop(), Record({"id": "hole", "sets": {"parameter/hold": {"value": FillValue("amount")}}}))
    members: list[Value] = [{"address": "parameter/hold", "patch": {"unit": replacement}}]
    if surface == "api":
        result = preview_batch(source, members)
        assert result.snapshot is None and any(f.check == "R1" for f in result.findings)
        result = preview_batch(source, description_batch(source))
        assert result.snapshot is None and any(f.check == "R2" for f in result.findings)
    else:
        root = tmp_path / layout
        root.mkdir()
        monkeypatch.setattr("ogy.v3.storage.load", lambda *args, **kwargs: deepcopy(source))
        batch_file = tmp_path / "batch.yml"
        any_yaml.replace(batch_file, literal_data(members))
        assert run(["put", str(root), "--preview", "--file", str(batch_file)]) == 3
        assert "R1 " in capsys.readouterr().out
        any_yaml.replace(batch_file, description_batch(source))
        assert run(["put", str(root), "--preview", "--file", str(batch_file)]) == 3
        assert "R2 " in capsys.readouterr().out
