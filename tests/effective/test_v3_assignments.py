"""Effective prescription conflicts and bounded supersession (ogy-vsf9)."""

from dataclasses import replace
from itertools import permutations
from pathlib import Path
from typing import cast

import pytest
from tests.v3_records import edit_options, load_fixture, patch_record, record_answer

from ogy.adapters.cli import run
from ogy.check.approvals import check_approvals
from ogy.check.checks import check, plain_check
from ogy.check.data import active_links
from ogy.check.graph import dependency_paths
from ogy.effective import assignments
from ogy.effective.assignments import prescriptions
from ogy.effective.candidates import option_snapshot
from ogy.entries.model import ApprovalClaim, EffectiveAnswer, Record, Supersession, Unresolved, Value
from ogy.entries.records import record_data
from ogy.storage.snapshot import Snapshot


def test_typed_decision_views_cannot_change_cached_approval():
    """ogy-kq1l: Given a cached answer, edits through typed readers cannot change its meaning."""
    snapshot = load_fixture(Path("tests/fixtures/v3/pet-shop/entries"))
    decision = snapshot.entries["decision/hold-policy"]
    snapshot.answers = (EffectiveAnswer("a", "decision/hold-policy", decision.options()[0]),)
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)),)
    before = prescriptions(snapshot)
    approvals = check_approvals(snapshot)
    for option in (decision.options()[0], snapshot.answers[0].option, *[option for _, option in assignments.prescribed_options(snapshot)]):
        with pytest.raises(TypeError):
            effects = cast("dict[str, dict[str, Value]]", option.sets())
            effects["parameter/hold"]["value"] = 5
        with pytest.raises(TypeError):
            option.write("sets", {"parameter/hold": {"value": 5}})
    assert prescriptions(snapshot) == before
    assert check_approvals(snapshot) == approvals
    changed = option_snapshot(snapshot, Record({"sets": {"parameter/hold": {"value": 5}}}))
    assert assignments.projection(changed) is not assignments.projection(snapshot)
    assert check_approvals(changed) != approvals
    assert prescriptions(snapshot) == before


@pytest.mark.parametrize("history,expected", [("empty", set()), ("replacement", {"new"}), ("partial", {"new", "keep"})])
def test_assignments_grant_use_and_edges_share_one_projection(history, expected, monkeypatch):
    """ogy-kq1l: Given reviewed history, all effective readers agree and build it once."""
    snapshot = Snapshot()
    for name in ("old", "new", "keep", "candidate"):
        snapshot.add(Record({"kind": "parameter", "id": name, "area": "shop", "value": 5, "unit": "days"}))
    candidate: dict[str, Value] = {"id": "live", "sets": {"decision/host": {"uses": ["parameter/candidate"]}}}
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "host",
                "area": "shop",
                "options": [candidate, {"id": "old"}, {"id": "new"}],
            }
        )
    )
    old = EffectiveAnswer(
        "old",
        "decision/host",
        Record(
            {
                "id": "old",
                "sets": {"decision/host": {"uses": ["parameter/old"], "applies_to": ["parameter/keep"]}},
                "delegates": {"targets": ["decision/host"], "when": {"uses": ["parameter/keep"] if history == "partial" else []}},
            }
        ),
    )
    new = EffectiveAnswer(
        "new",
        "decision/host",
        Record(
            {
                "id": "new",
                "sets": {"decision/host": {"uses": ["parameter/new"]}},
                "delegates": {"targets": ["decision/host"], "when": {"uses": ["parameter/new"]}},
            }
        ),
        (Supersession("old", "decision/host", (("uses",),) if history == "partial" else ((),)),),
    )
    snapshot.answers = () if history == "empty" else (old, new)
    builds = []
    original = assignments.build_effective_view

    def counted(current):
        builds.append(current)
        return original(current)

    monkeypatch.setattr(assignments, "build_effective_view", counted)
    prescribed = {
        target.removeprefix("parameter/")
        for item in assignments.prescriptions(snapshot)
        if isinstance(item.value, list)
        for target in item.value
        if isinstance(target, str)
    }
    granted = {link.target.removeprefix("parameter/") for _, link in active_links(snapshot) if link.target.startswith("parameter/")}
    reached = {
        target.removeprefix("parameter/") for target in dependency_paths(snapshot, "decision/host") if target.startswith("parameter/")
    }
    assert prescribed == expected
    assert granted == expected
    assert reached == ({"candidate"} if history == "empty" else expected)
    assert not assignments.check_assignments(snapshot)
    assert list(assignments.prescribed_options(snapshot)) == list(assignments.prescribed_options(snapshot))
    assert len(builds) == 1 and builds[0] is snapshot
    projected = option_snapshot(snapshot, Record(candidate))
    assert assignments.projection(projected) is not assignments.projection(snapshot)
    assert len(builds) == 2


def test_reviewed_projection_does_not_hide_candidate_only_defects():
    """ogy-kq1l: Given an approved choice, a broken candidate with that id still fails its projection."""
    snapshot = shop({"value": 5}, {"value": 5})
    reviewed(snapshot)
    snapshot.entries["decision/first"].write("options", [{"id": "keep", "sets": {"parameter/hold": {"value": Unresolved.UNKNOWN}}}])
    findings = check(snapshot)
    assert any(f.check == "C6a" and f.subject == "decision/first#options/keep/parameter/hold" for f in findings)
    assert {item.value for item in prescriptions(snapshot) if item.path == ("value",)} == {5}


def test_history_projection_cache_ignores_edited_choices_and_respects_explicit_empty_history():
    """A candidate edit cannot invalidate the frozen effective source."""
    snapshot = shop({"value": 5}, {"value": 3})
    before = assignments.projection(snapshot)
    assert assignments.projection(snapshot) is before
    patch_record(edit_options(snapshot.entries["decision/second"])[0]).child("parameter/hold").write("value", 5)
    after = assignments.projection(snapshot)
    assert after is before
    assert {item.value for item in after.prescriptions if item.path == ("value",)} == {3, 5}
    assert assignments.projection(snapshot) is after
    snapshot.answers = ()
    assert not assignments.projection(snapshot).prescriptions
    assert not assignments.effective_answers(snapshot)
    assert assignments.projection(replace(snapshot)) is not assignments.projection(snapshot)


def test_prescription_collections_cannot_mutate_the_cached_view():
    """ogy-kq1l: Exported prescription values are detached, including inside the cached projection."""
    snapshot = shop({"value": [1, 2]}, {"value": [1, 2]})
    reviewed(snapshot)
    view = assignments.projection(snapshot)
    before = prescriptions(snapshot)
    for item in view.prescriptions:
        value = item.value
        if isinstance(value, list):
            value.append(3)
        elif isinstance(value, dict):
            value["extra"] = True
    assert assignments.projection(snapshot) is view
    assert prescriptions(snapshot) == before
    other = replace(snapshot)
    assert assignments.projection(other) is not view


def test_cached_projection_matches_fresh_across_nested_reorderings():
    """ogy-kq1l: Every ordering of a nested prescription agrees with a fresh projection."""
    snapshot = shop({"value": 3, "unit": "days"}, {"value": 3, "unit": "days"})
    assignments.projection(snapshot)
    detail: dict[str, Value] = {"first": 1, "second": 2}
    fields: dict[str, Value] = {"value": 3, "unit": "days", "detail": detail}
    for order in permutations(fields):
        for nested_order in permutations(("first", "second")):
            patch: dict[str, Value] = {key: fields[key] for key in order}
            patch["detail"] = {key: detail[key] for key in nested_order}
            patch_record(edit_options(snapshot.entries["decision/first"])[0]).write("parameter/hold", patch)
            assert assignments.projection(snapshot) == assignments.build_effective_view(snapshot)
            assert assignments.projection(snapshot) == assignments.projection(replace(snapshot))


def policy(identity, patch, *, answered=True, target="parameter/hold"):
    return Record(
        {
            "id": identity,
            "kind": "decision",
            "area": "shop",
            "options": [{"id": "keep", "sets": {target: patch}}],
            "proposal": {"chose": "keep"},
        }
    )


def shop(left, right, *, answered=True, target="parameter/hold"):
    snapshot = Snapshot()
    kind, identity = target.split("/")
    snapshot.add(Record({"kind": kind, "id": identity, "area": "shop", **({"value": 5, "unit": "days"} if kind == "parameter" else {})}))
    snapshot.add(policy("first", left, target=target))
    snapshot.add(policy("second", right, answered=answered, target=target))
    record_answer(snapshot, "decision/first", "keep", identity="first")
    if answered:
        record_answer(snapshot, "decision/second", "keep", identity="second", synthetic=True)
    return snapshot


@pytest.mark.parametrize(
    "left,right,conflict",
    [
        ({"value": 5}, {"value": 5}, False),
        ({"value": 5}, {"value": 3}, True),
        ({"value": 5}, {"unit": "days"}, False),
        ({"value": [1, 2]}, {"value": [1, 2]}, False),
        ({"value": [1, 2]}, {"value": [2, 1]}, True),
        ({"value": True}, {"value": 1}, True),
        ({"value": None}, {"value": 3}, True),
        ({"value": None}, {"value": None}, False),
        (None, {"value": 3}, True),
        (None, None, False),
    ],
)
def test_effective_overlaps_compare_only_prescribed_fields(left, right, conflict):
    """Given two effective choices, equal assignments pass and incompatible overlap fails."""
    snapshot = shop(left, right)
    findings = [finding for finding in plain_check(snapshot) if finding.check == "C9d"]
    assert bool(findings) == conflict
    for finding in findings:
        assert finding.subject == "parameter/hold"
        assert {"decision/first", "decision/second", "parameter/hold"} <= set(finding.addresses)
        assert finding.category == "approval" and finding.responsible_party == "owner"
        assert finding.next_action.startswith("ask:")
        assert replace(finding, text="Opaque wording").identity == finding.identity


def test_pending_three_days_does_not_conflict_with_effective_five():
    """Given five agreed days and a pending three, no projection prescribes three."""
    snapshot = shop({"value": 5}, {"value": 3}, answered=False)
    assert not any(finding.check == "C9d" for finding in check(snapshot))
    assert record_data(snapshot.entries["parameter/hold"])["value"] == 5


def test_option_cannot_introduce_an_inline_answer():
    """An option's sparse effects cannot establish assent."""
    snapshot = shop({"value": 5}, {"value": 3}, answered=False)
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "activate",
                "area": "shop",
                "options": [{"id": "apply", "sets": {"decision/second": {"answer": {"chose": "keep"}}}}],
            }
        )
    )
    findings = [finding for finding in check(snapshot) if finding.check == "R1"]
    assert findings and any(finding.subject == "decision/activate" for finding in findings)


def reviewed(snapshot, *, supersedes=(), effective=True):
    snapshot.answers = (
        EffectiveAnswer("old", "decision/first", snapshot.entries["decision/first"].options()[0]),
        EffectiveAnswer("new", "decision/second", snapshot.entries["decision/second"].options()[0], supersedes, effective),
    )


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("fields,remaining", [(("value",), {"unit"}), (("unit",), {"value"}), (("value", "unit"), set())])
def test_partial_supersession_replaces_only_named_fields(reverse, fields, remaining):
    """Given two differing fields, explicitly displacing one leaves the other conflict."""
    snapshot = shop({"value": 5, "unit": "days"}, {"value": 3, "unit": "hours"})
    reviewed(snapshot, supersedes=(Supersession("old", "parameter/hold", tuple((field,) for field in fields)),))
    assert snapshot.answers is not None
    if reverse:
        snapshot.answers = tuple(reversed(snapshot.answers))
        snapshot.entries = dict(reversed(snapshot.entries.items()))
    assert {finding.field_path for finding in plain_check(snapshot) if finding.check == "C9d"} == remaining


@pytest.mark.parametrize("reference,target", [("absent", "parameter/hold"), ("old", "parameter/other"), ("new", "parameter/hold")])
def test_supersession_requires_the_named_answer_and_target(reference, target):
    """Given an unrelated supersession, the old field prescription remains effective."""
    snapshot = shop({"value": 5}, {"value": 3})
    reviewed(snapshot, supersedes=(Supersession(reference, target, (("value",),)),))
    assert any(finding.check == "C9d" for finding in plain_check(snapshot))


def test_pending_answer_neither_prescribes_nor_supersedes():
    snapshot = shop({"value": 5}, {"value": 3})
    reviewed(snapshot, supersedes=(Supersession("old", "parameter/hold", (("value",),)),), effective=False)
    assert snapshot.answers is not None
    assert not any(finding.check == "C9d" for finding in check(snapshot))
    snapshot.answers = (*snapshot.answers, EffectiveAnswer("third", "decision/third", Record({"sets": {"parameter/hold": {"value": 2}}})))
    assert any(finding.check == "C9d" for finding in plain_check(snapshot))


def test_supplied_reviewed_options_survive_candidate_projections():
    """Given reviewed snapshots, editing candidate options cannot rewrite their prescriptions."""
    snapshot = shop({"value": 5}, {"value": 3})
    reviewed(snapshot)
    patch = Record({"sets": {"decision/second": {"options": [{"id": "keep", "sets": {"parameter/hold": {"value": 5}}}]}}})
    projected = option_snapshot(snapshot, patch)
    before = {finding.identity for finding in plain_check(snapshot) if finding.check == "C9d"}
    assert before
    assert {finding.identity for finding in plain_check(projected) if finding.check == "C9d"} == before
    snapshot.add(policy("edit", {"value": 5}, answered=False).patched(Record({"options": [{"id": "change", **record_data(patch)}]})))
    assert len([finding for finding in check(snapshot) if finding.check == "C9d"]) == 1


@pytest.mark.parametrize(
    "right,paths",
    [
        ({"facts": {"a": {"says": "Old"}}}, set()),
        ({"facts": {"b": {"says": "Other"}}}, set()),
        ({"facts": {"a": {"says": "New"}}}, {"facts.a.says"}),
        ({"facts": None}, {"facts"}),
    ],
)
def test_nested_mapping_prescriptions_have_sparse_overlap(right, paths):
    snapshot = shop({"facts": {"a": {"says": "Old"}}}, right, target="term/item")
    assert {finding.field_path for finding in plain_check(snapshot) if finding.check == "C9d"} == paths


@pytest.mark.parametrize("fields", [((),), (("facts",),)])
def test_explicit_parent_supersession_covers_only_its_subtree(fields):
    snapshot = shop({"facts": {"a": {"says": "Old"}}, "says": "Item"}, {"facts": None, "says": "Animal"}, target="term/item")
    reviewed(snapshot, supersedes=(Supersession("old", "term/item", fields),))
    assert {finding.field_path for finding in plain_check(snapshot) if finding.check == "C9d"} == ({"says"} if fields != ((),) else set())


def test_reviewed_content_is_detached_from_input_option():
    snapshot = shop({"value": 5}, {"value": 3})
    reviewed(snapshot)
    patch_record(edit_options(snapshot.entries["decision/second"])[0]).child("parameter/hold").write("value", 5)
    assert any(finding.check == "C9d" for finding in plain_check(snapshot))


def test_reviewed_target_joins_fixpoint_closure_without_candidate_reference():
    snapshot = shop({"value": 5}, {"value": 3})
    reviewed(snapshot)
    snapshot.entries["decision/first"].write("options", [])
    snapshot.entries["decision/second"].write("options", [])
    paths = dependency_paths(snapshot, "parameter/hold")
    assert {"decision/first", "decision/second"} <= paths.keys()


def test_explicit_empty_effective_history_prescribes_nothing():
    snapshot = shop({"value": 5}, {"value": 3})
    snapshot.answers = ()
    assert not any(finding.check == "C9d" for finding in check(snapshot))


def ready_shop_snapshot():
    snapshot = Snapshot()
    records: list[tuple[str, str, dict[str, Value]]] = [
        ("area", "shop", {}),
        ("pain", "delay", {}),
        ("actor", "service", {"nature": "program"}),
        ("decision", "policy", {"because": ["pain/delay"], "options": [{"id": "old"}, {"id": "new"}]}),
        ("parameter", "hold", {"value": 5, "unit": "days", "because": ["decision/policy"]}),
        (
            "flow",
            "launch",
            {
                "because": ["decision/policy"],
                "entries": [{"id": "start", "kind": "start", "source": "actor/service"}],
                "steps": [
                    {
                        "id": "work",
                        "who": "actor/service",
                        "does": "Work.",
                        "uses": ["parameter/hold"],
                        "outcomes": [{"id": "done", "label": "Done", "to": {"complete": "Delivered."}}],
                    }
                ],
            },
        ),
    ]
    for kind, identity, fields in records:
        snapshot.add(Record({"kind": kind, "id": identity, "area": "shop", "says": "Shop work.", **fields}))
    snapshot.add(Record({"kind": "parameter", "id": "obsolete", "area": "shop", "value": Unresolved.UNKNOWN, "unit": "days"}))
    snapshot.answers = (
        EffectiveAnswer("old", "decision/policy", Record({"id": "old", "sets": {"decision/policy": {"uses": ["parameter/obsolete"]}}})),
        EffectiveAnswer(
            "new",
            "decision/policy",
            Record({"id": "new", "sets": {"decision/policy": {"uses": ["parameter/hold"]}}}),
            (Supersession("old", "decision/policy", (("uses",),)),),
        ),
    )
    return snapshot


def test_superseded_reviewed_reference_cannot_block_ready_shop():
    """Given replaced uses, an obsolete parameter's C6a stays outside readiness (ogy-vsf9)."""
    snapshot = ready_shop_snapshot()
    findings = check(snapshot)
    assert any(f.check == "C6a" and f.subject == "parameter/obsolete" for f in findings)
    paths = dependency_paths(snapshot, "flow/launch")
    assert "parameter/hold" in paths
    assert "parameter/obsolete" not in paths
    assert not any(f.category in {"structure", "integrity"} and any(address in paths for address in f.addresses) for f in findings)


@pytest.mark.parametrize("answered", [True, False])
def test_ready_shop_follows_only_live_decision_options(answered, monkeypatch, capsys):
    """Given candidate references, only unanswered choices can import obsolete C6a (ogy-vsf9)."""
    snapshot = ready_shop_snapshot()
    options: list[Value] = [
        {"id": identity, "sets": {"decision/policy": {"uses": [f"parameter/{parameter}"]}}}
        for identity, parameter in (("old", "obsolete"), ("new", "hold"))
    ]
    patch: dict[str, Value] = {"options": options}
    snapshot.entries["decision/policy"] = snapshot.entries["decision/policy"].patched(Record(patch))
    if not answered:
        snapshot.answers = None
        snapshot.history = type(snapshot.history)()
    paths = dependency_paths(snapshot, "flow/launch")
    assert ("parameter/obsolete" in paths) == (not answered)
    assert "parameter/hold" in paths
    monkeypatch.setattr("ogy.adapters.verb_run.load", lambda *args, **kwargs: snapshot)
    assert run(["check", ".", "--ready", "flow/launch"]) == int(not answered)
    output = capsys.readouterr().out
    assert any(line.startswith("C6a parameter/obsolete") for line in output.splitlines()) == (not answered)
    assert ("outside: C6a parameter/obsolete" in output) == answered
    if not answered:
        assert "decision/policy#options/old" in output


@pytest.mark.parametrize("size", [2, 3])
@pytest.mark.parametrize("reverse", [False, True])
def test_supersession_cycles_report_owner_finding_and_keep_conflicts(size, reverse):
    """Given circular replacements, no member loses its conflicting value (ogy-vsf9)."""
    snapshot = shop({"value": 5}, {"value": 3})
    snapshot.answers = tuple(
        EffectiveAnswer(
            f"answer-{index}",
            f"decision/member-{index}",
            Record({"sets": {"parameter/hold": {"value": index}}}),
            (Supersession(f"answer-{(index + 1) % size}", "parameter/hold", (("value",),)),),
        )
        for index in range(size)
    )
    if reverse:
        snapshot.answers = tuple(reversed(snapshot.answers))
    findings = [f for f in plain_check(snapshot) if f.check == "C9d"]
    cycles = [f for f in findings if f.field_path == "supersedes"]
    assert len(cycles) == 1
    assert cycles[0].responsible_party == "owner" and cycles[0].category == "approval"
    assert {f"decision/member-{index}" for index in range(size)} <= set(cycles[0].addresses)
    assert len([f for f in findings if f.field_path == "value"]) == size * (size - 1) // 2
