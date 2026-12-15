"""History-backed replacements for removed prototype protection scenarios."""

from copy import deepcopy
from typing import cast

import any_yaml
import pytest
from tests.test_v3_effective_history import reviewed_shop
from tests.test_v3_writer import contents, creates
from tests.v3_protection import DECISION, shop
from tests.v3_records import record_answer

from ogy.v3.assignments import effective_answers, prescriptions, projection_sources
from ogy.v3.candidates import OptionProjection, option_snapshot, reviewed_history
from ogy.v3.checks import check
from ogy.v3.cli import run
from ogy.v3.history import History
from ogy.v3.history_events import read_event, seal_answer
from ogy.v3.inspections import binding_value, fingerprint
from ogy.v3.links import check_links
from ogy.v3.model import ApprovalClaim, Record, Value, record_data
from ogy.v3.readiness import Readiness
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.transactions import preview_batch
from ogy.v3.writer import save_batch


def review(snapshot, decision, option, *, identity, pending=False):
    previous = dict(snapshot.history.events)
    event = record_answer(snapshot, decision, option, identity=identity, pending=pending, synthetic=True)
    data = record_data(event)
    data["supersedes"] = [
        {"event": key, "target": decision, "fields": [["says"]]}
        for key, prior in previous.items()
        if decision in prior.child("before").data
    ]
    snapshot.history = History(
        {**snapshot.history.events, identity: read_event(identity, seal_answer(identity, data))}, snapshot.history.content
    )
    snapshot.effective_view = None


def trial(snapshot, effects, surface):
    options: list[Value] = [*[record_data(item) for item in snapshot.entries[DECISION].options()], {"id": "candidate", "sets": effects}]
    before = deepcopy(reviewed_history(snapshot))
    if surface == "direct":
        snapshot.entries[DECISION].write("options", options)
        result, findings = snapshot, tuple(check(snapshot))
    else:
        preview = preview_batch(snapshot, [{"address": DECISION, "patch": {"options": options}}])
        assert preview.snapshot is not None, preview.findings
        result, findings = preview.snapshot, preview.findings
    assert reviewed_history(result) == before
    return result, findings


@pytest.mark.parametrize("surface", ["direct", "preview"])
@pytest.mark.parametrize("depth", [0, 1, 2])
def test_nested_candidate_rewrite_preserves_exact_approval_and_inspection(surface, depth):
    snapshot = shop()
    long = record_data(snapshot.entries[DECISION].options()[1])
    snapshot.entries[DECISION].write("options", [long])
    snapshot.entries[DECISION].write("proposal", {"chose": "long"})
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)),)
    assert not [f for f in check(snapshot) if f.check == "C10a"]
    effects: dict[str, Value] = {
        "parameter/hold": {"value": 3},
        DECISION: {"options": [{"id": "long", "sets": {"parameter/hold": {"value": 3}}}]},
    }
    for index in range(depth):
        effects = {DECISION: {"options": [long, {"id": f"nested-{index}", "sets": effects}]}}
    before = prescriptions(snapshot)
    current, findings = trial(snapshot, effects, surface)
    assert prescriptions(current) == before
    failures = [f for f in findings if f.check == "C10a"]
    assert len(failures) == 1 and failures[0].field_path == "value"
    assert failures[0].variant.value == "C10a.meaning-preservation"
    assert any(f.subject.startswith(f"{DECISION}#options/candidate/") for f in failures)
    claim = Readiness(current, "flow/launch", findings)
    assert claim.exit_code == 1 and claim.result("approval") == "blocked"
    assert fingerprint(binding_value(current, DECISION)) == fingerprint(binding_value(snapshot, DECISION))


@pytest.mark.parametrize("surface", ["direct", "preview"])
@pytest.mark.parametrize("edit", ["remove", "rename", "rewrite", "echo"])
def test_independent_reviewed_answers_survive_candidate_edits(surface, edit):
    snapshot = shop()
    entry = snapshot.entries[DECISION]
    long = record_data(entry.options()[1])
    units: dict[str, Value] = {"id": "units", "sets": {"parameter/hold": {"unit": "calendar days"}}}
    entry.write("options", [long, units])
    review(snapshot, DECISION, "units", identity="units")
    original = deepcopy(effective_answers(snapshot))
    before = prescriptions(snapshot)
    options: list[Value] = (
        []
        if edit == "remove"
        else [{"id": "renamed"}]
        if edit == "rename"
        else [{"id": "long", "sets": {"parameter/hold": {"value": 3}}}, units]
    )
    effects: dict[str, Value] = {DECISION: {"options": options}}
    if edit == "echo":
        effects[DECISION] = {"options": [long, units], "proposal": {"chose": "units"}}
    current, _ = trial(snapshot, effects, surface)
    assert effective_answers(current) == original
    assert prescriptions(current) == before
    assert {p.answer for p in prescriptions(current)} == {"five", "units"}


@pytest.mark.parametrize("surface", ["direct", "preview"])
@pytest.mark.parametrize("field", ["value", "unit"])
@pytest.mark.parametrize("echo", [False, True])
def test_each_reviewed_answer_rewrite_is_compared_against_other_policies(surface, field, echo):
    snapshot = shop()
    long = record_data(snapshot.entries[DECISION].options()[1])
    units: dict[str, Value] = {"id": "units", "sets": {"parameter/hold": {"unit": "calendar days"}}}
    snapshot.entries[DECISION].write("options", [long, units])
    review(snapshot, DECISION, "units", identity="units")
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "other",
                "area": "shop",
                "because": ["pain/abandoned-reservations"],
                "options": [{"id": "keep", "sets": {"parameter/hold": {"value": 5, "unit": "calendar days"}}}],
            }
        )
    )
    review(snapshot, "decision/other", "keep", identity="other")
    before = prescriptions(snapshot)
    options: list[Value] = [
        {"id": "long", "sets": {"parameter/hold": {"value": 3}}} if field == "value" else long,
        {"id": "units", "sets": {"parameter/hold": {"unit": "hours"}}} if field == "unit" else units,
    ]
    patch: dict[str, Value] = {"options": options}
    if echo:
        patch["proposal"] = {"chose": "units"}
    current, findings = trial(snapshot, {DECISION: patch}, surface)
    assert prescriptions(current) == before
    assert any(f.check == "C9d" and f.field_path == field and "#options/candidate/" in f.subject for f in findings)


@pytest.mark.parametrize("surface", ["direct", "preview"])
@pytest.mark.parametrize("depth", [0, 1, 2])
@pytest.mark.parametrize("pending", [False, True])
def test_inline_selection_cannot_be_introduced_at_any_candidate_depth(surface, depth, pending):
    snapshot = shop()
    review(snapshot, DECISION, "short", identity="pending", pending=pending)
    effects: dict[str, Value] = {DECISION: {"answer": {"chose": "short"}}}
    for index in range(depth):
        effects = {DECISION: {"options": [{"id": f"nested-{index}", "sets": effects}]}}
    if surface == "direct":
        snapshot.entries[DECISION].write("options", [{"id": "candidate", "sets": effects}])
        findings = check(snapshot)
    else:
        preview = preview_batch(snapshot, [{"address": DECISION, "patch": {"options": [{"id": "candidate", "sets": effects}]}}])
        assert preview.snapshot is None
        findings = preview.findings
    assert any(f.check == "R1" and "answer: unknown field" in f.text for f in findings), findings


@pytest.mark.parametrize("pick", ["missing", "flow/launch"])
def test_local_proposal_pick_never_connects_unrelated_readiness(pick):
    snapshot = shop()
    snapshot.add(Record({"kind": "decision", "id": "unrelated", "area": "shop", "options": [{"id": "keep"}], "proposal": {"chose": pick}}))
    findings = tuple(check(snapshot))
    assert any(f.check == "C1" and f.subject == "decision/unrelated" and f"missing option {pick}" in f.text for f in findings)
    claim = Readiness(snapshot, "flow/launch", findings)
    assert claim.exit_code == 0
    assert "decision/unrelated" not in claim.paths


def test_invalid_projected_answer_does_not_hide_existing_proposal_error():
    snapshot = shop()
    snapshot.add(
        Record({"kind": "decision", "id": "unrelated", "area": "shop", "options": [{"id": "keep"}], "proposal": {"chose": "absent"}})
    )
    snapshot.entries[DECISION].write("options", [{"id": "invalid", "sets": {"decision/unrelated": {"answer": {"chose": "bad"}}}}])
    findings = check(snapshot)
    assert any(f.check == "R1" and "answer: unknown field" in f.text for f in findings), findings
    assert any(f.check == "C1" and f.subject == "decision/unrelated" and "absent" in f.text for f in findings)


@pytest.mark.parametrize("surface", ["direct", "preview"])
def test_existing_candidate_difference_stays_outside_unrelated_projection(surface):
    snapshot = shop()
    snapshot.entries[DECISION].write("options", [{"id": "long", "sets": {"parameter/hold": {"value": 3}}}])
    snapshot.entries[DECISION].write("proposal", {"chose": "long"})
    before = prescriptions(snapshot)
    current, findings = trial(snapshot, {DECISION: {"says": "Hold duration policy."}}, surface)
    assert prescriptions(current) == before
    assert not [f for f in findings if f.check in {"C9d", "C10a", "R1"}]
    assert Readiness(current, "flow/launch", findings).exit_code == 0


@pytest.mark.parametrize("pending", [False, True])
def test_unrelated_edit_preserves_full_history_including_pending_metadata(pending):
    snapshot = shop()
    review(snapshot, DECISION, "short" if pending else "long", identity="later", pending=pending)
    before = deepcopy(reviewed_history(snapshot))
    preview = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"says": "Duration."}}])
    assert preview.snapshot is not None
    assert reviewed_history(preview.snapshot) == before
    assert preview.snapshot.history.data() == snapshot.history.data()
    assert not any(entry.has("answer") for entry in preview.snapshot.entries.values())


@pytest.mark.parametrize("value,replacement", [(0.0, -0.0), (-0.0, 0.0)])
def test_signed_zero_candidate_edit_preserves_binding_but_target_edit_is_refused(value, replacement):
    snapshot = shop()
    snapshot.entries["parameter/hold"].write("value", value)
    snapshot.entries[DECISION].write("options", [{"id": "long", "sets": {"parameter/hold": {"value": value}}}])
    record_answer(snapshot, DECISION, "long", identity="five", synthetic=True)
    before = fingerprint(binding_value(snapshot, DECISION))
    preview = preview_batch(
        snapshot, [{"address": DECISION, "patch": {"options": [{"id": "long", "sets": {"parameter/hold": {"value": replacement}}}]}}]
    )
    assert preview.snapshot is not None
    assert fingerprint(binding_value(preview.snapshot, DECISION)) == before
    denied = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"value": replacement}}])
    assert denied.snapshot is None and any(f.check == "R3" and "direct replacement of approved meaning" in f.text for f in denied.findings)


@pytest.mark.parametrize("field,literal", [("says", '"\\uD800"'), ("value", "0x1" + "0" * 3572)], ids=["surrogate", "integer"])
def test_unfingerprintable_history_content_is_refused_before_publication(tmp_path, field, literal):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    before = contents(root)
    invalid: dict[str, Value] = {"kind": "parameter", "id": "bad", "area": "work", field: cast("Value", any_yaml.load_plain(literal))}
    result = save_batch(root, read_baseline(root), {"members": [], "inspection": {}}, content={"a" * 64: invalid})
    assert not result.can_save and all(f.check == "R1" for f in result.findings)
    assert contents(root) == before


def test_later_candidate_option_cannot_legitimize_a_dangling_historical_choice(tmp_path):
    root = tmp_path / "facts"
    policy, _ = reviewed_shop(root)
    before = deepcopy(policy)
    event = cast("dict[str, Value]", any_yaml.load_plain((root / "history/events/approved.yml").read_text()))
    event["choice"] = {"decision": "decision/policy", "option": "later"}
    any_yaml.replace(root / "history/events/approved.yml", seal_answer("approved", event))
    any_yaml.replace(root / "history/content" / f"{fingerprint(before)}.yml", before)
    policy["options"] = [{"id": "later", "sets": {"parameter/hold": {"value": 2}}}]
    any_yaml.replace(root / "decision/policy.yml", policy)
    snapshot = load(root)
    assert any("dangling answer choice option" in error.text for error in snapshot.errors)
    assert any(f.check == "R1" and "dangling answer choice option" in f.text for f in check(snapshot))
    assert run(["check", str(root)]) == 3


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")], ids=["nan", "positive-infinity", "negative-infinity"])
def test_nonfinite_reviewed_choice_projects_once(value):
    snapshot = shop()
    snapshot.entries["parameter/hold"].write("value", value)
    snapshot.entries[DECISION].write("options", [{"id": "short", "sets": {"parameter/hold": {"value": value}}}])
    record_answer(snapshot, DECISION, "short", identity="five", synthetic=True)
    observed = []

    def observe(current):
        observed.append(current)
        return []

    path = tuple(OptionProjection(f"decision/prefix-{i}", Record({"id": "prefix"})) for i in range(24))
    assert not check_links(snapshot, observe, projection_options=projection_sources, path=path)
    assert len(observed) == 1


@pytest.mark.parametrize("depth", [1, 31, 32, 33])
@pytest.mark.parametrize("create", [False, True])
def test_history_backed_trials_keep_recursion_boundary_and_do_not_replay_creations(depth, create):
    snapshot = shop()
    effects: dict[str, Value] = {"term/extra": {"area": "shop", "says": "Extra."}} if create else {"parameter/hold": {"value": 4}}
    option: dict[str, Value] = {"id": "short", "sets": effects}
    for _ in range(depth - 1):
        option = {"id": "short", "sets": {DECISION: {"options": [option, {"id": "long"}]}}}
    snapshot.entries[DECISION].write("options", [option, {"id": "long"}])
    findings = check(snapshot)
    failures = [f for f in findings if f.check == "R1"]
    assert bool(failures) is (depth == 33), failures
    assert all("recursion limit exceeded" in f.text for f in failures)
    observed = []

    def observe(current):
        observed.append(current)
        return []

    check_links(snapshot, observe, projection_options=projection_sources)
    assert len(observed) == 1 + 2 * min(depth, 32)


@pytest.mark.parametrize("labelled", [False, True])
@pytest.mark.parametrize("surface", ["check", "preview"])
def test_restoring_ancestor_effect_cannot_reuse_retired_identity(labelled, surface):
    snapshot = shop()
    snapshot.history = History()
    original: dict[str, Value] = {
        "id": "short",
        "sets": {
            "term/extra": {"area": "shop", "says": "Extra."},
            DECISION: {"options": [{"id": "short", "sets": {"parameter/hold": {"value": 4}}}, {"id": "long"}]},
        },
    }
    restored = {**deepcopy(original), **({"label": "Restore the original."} if labelled else {})}
    original_sets = original["sets"]
    assert isinstance(original_sets, dict)
    original_sets["decision/revert"] = {
        "options": [{"id": "undo", "sets": {"term/extra": None, DECISION: {"options": [restored, {"id": "long"}]}}}]
    }
    snapshot.add(
        Record(
            {"kind": "decision", "id": "revert", "area": "shop", "because": ["pain/abandoned-reservations"], "options": [{"id": "wait"}]}
        )
    )
    if surface == "check":
        snapshot.entries[DECISION].write("options", [original, {"id": "long"}])
        findings = check(snapshot)
    else:
        preview = preview_batch(snapshot, [{"address": DECISION, "patch": {"options": [original, {"id": "long"}]}}])
        assert preview.snapshot is None
        findings = preview.findings
    assert any(f.check == "R1" and "extra" in f.text and "reserved" in f.text for f in findings)


@pytest.mark.parametrize("surface", ["direct", "preview"])
def test_outer_approval_failure_does_not_hide_scoped_inner_failure(surface):
    snapshot = shop()
    long = record_data(snapshot.entries[DECISION].options()[1])
    snapshot.entries[DECISION].write("options", [long])
    snapshot.entries[DECISION].write("proposal", {"chose": "long"})
    remote, policy = "parameter/remote", "decision/remote-policy"
    snapshot.add(Record({"id": "remote", "kind": "parameter", "area": "shop", "because": [policy], "value": 5, "unit": "days"}))
    snapshot.add(Record({"id": "remote-problem", "kind": "pain", "area": "shop", "says": "Remote duration needed."}))
    approved: dict[str, Value] = {"id": "long", "sets": {remote: {"value": 5}}}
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
    review(snapshot, policy, "long", identity="remote")
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)), ApprovalClaim(remote, (("value",),)))
    initial = Readiness(snapshot, "flow/launch", tuple(check(snapshot)))
    assert initial.exit_code == 0 and remote not in initial.paths and policy not in initial.paths
    outer: dict[str, Value] = {
        "id": "outer",
        "sets": {
            remote: {"value": 3},
            policy: {"options": [{"id": "long", "sets": {remote: {"value": 3}}}]},
            DECISION: {"options": [long, {"id": "inner", "sets": {remote: {"value": 4}}}]},
        },
    }
    if surface == "direct":
        snapshot.entries[policy].write("options", [approved, outer])
        current, findings = snapshot, tuple(check(snapshot))
    else:
        preview = preview_batch(snapshot, [{"address": policy, "patch": {"options": [approved, outer]}}])
        assert preview.snapshot is not None
        current, findings = preview.snapshot, preview.findings
    readiness = Readiness(current, "flow/launch", findings)
    outer_subject = f"{policy}#options/outer/{remote}"
    inner_subject = f"{policy}#options/outer/{DECISION}#options/inner/{remote}"
    assert readiness.exit_code == 1 and readiness.result("approval") == "blocked"
    assert {(f.subject, f.field_path) for f in findings if f.check == "C10a"} == {(outer_subject, "value"), (inner_subject, "value")}
    assert inner_subject in {f.subject for f in readiness.scoped}
    assert outer_subject not in {f.subject for f in readiness.scoped}


@pytest.mark.parametrize("mode", ["effective", "pending", "empty"])
@pytest.mark.parametrize("change", ["rewrite", "remove", "rename"])
@pytest.mark.parametrize("warm", [False, True])
def test_readiness_displays_reviewed_evidence_apart_from_hypothetical_meaning(mode, change, warm):
    snapshot = shop()
    if mode != "effective":
        snapshot.history = History()
        if mode == "pending":
            record_answer(snapshot, DECISION, "long", identity="five", pending=True)
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)),)
    if warm:
        Readiness(snapshot, "parameter/hold", tuple(check(snapshot))).render()
    options: list[Value] = (
        []
        if change == "remove"
        else [{"id": "renamed"}]
        if change == "rename"
        else [{"id": "long", "sets": {"parameter/hold": {"value": 3}}}]
    )
    projected = option_snapshot(snapshot, Record({"sets": {"parameter/hold": {"value": 3}, DECISION: {"options": options}}}))
    claim = Readiness(projected, "parameter/hold", tuple(check(projected)))
    meaning = "\n".join(claim.meaning("parameter/hold"))
    assert '"value": 3' in meaning
    assert "receipt-verified" in meaning or "no effective prescription" in meaning
    assert "answer five -> parameter/hold value: 3" not in meaning
    assert claim.result("approval") == "blocked"
    if mode == "effective":
        assert "answer five -> parameter/hold value: 5" in meaning
    else:
        assert "approval: no effective prescription recorded" in meaning
        assert not effective_answers(projected)
    assert prescriptions(projected) == prescriptions(snapshot)
