"""Three barriers and scoped readiness at the public CLI (ogy-f1eo, ogy-ldge)."""

from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from shutil import copytree

import any_yaml
import pytest
from tests.v3_records import load_fixture

from ogy.v3 import cli, readiness
from ogy.v3.assignments import effective_content
from ogy.v3.candidates import option_snapshot
from ogy.v3.graph import dependency_paths
from ogy.v3.inspections import binding_value, fingerprint
from ogy.v3.model import ApprovalClaim, EffectiveAnswer, Record, Supersession, Value, record_data
from ogy.v3.readiness import Readiness
from ogy.v3.snapshot import Snapshot, load
from ogy.v3.transactions import preview_batch

T1 = Path("evals/T1-capture/sol/entries")
SHOP = Path("tests/fixtures/v3/pet-shop")


@pytest.mark.parametrize("projection", ["inspected-edit", "empty", "unchanged-decision", "reverted-selection"])
def test_unrelated_projection_preserves_preexisting_selection_mismatch(projection):
    """ogy-ukkg: Given inline short beside reviewed five, unrelated projections preserve meaning without a hypothetical label."""
    decision = "decision/hold-policy"
    pain = "pain/abandoned-reservations"
    snapshot = load_fixture(SHOP)
    snapshot.entries["parameter/hold"].write("value", 5)
    snapshot.entries[decision].write("answer", {"chose": "short"})
    snapshot.answers = (
        EffectiveAnswer("five", decision, snapshot.entries[decision].options()[1]),
        EffectiveAnswer("pending", decision, snapshot.entries[decision].options()[0], effective=False),
    )
    assert cli.check(snapshot) == []
    original = Readiness(snapshot, decision, ()).meaning(decision)
    assert '"value": 5' in original[0]
    assert not any(line.startswith("hypothetical selection") for line in original)
    before = deepcopy(snapshot)
    binding = binding_value(snapshot, decision)
    if projection == "inspected-edit":
        result = preview_batch(
            snapshot,
            {
                "members": [{"address": pain, "patch": {"says": "Unclaimed animals occupy the shop."}}],
                "inspection": {"targets": [{"address": pain, "seen": fingerprint(record_data(snapshot.entries[pain]))}]},
            },
        )
        assert result.can_save and result.snapshot is not None, result.findings
        assert result.findings == ()
        projected = result.snapshot
    elif projection == "empty":
        projected = option_snapshot(snapshot, Record({"sets": {}}))
        assert projected.entries == snapshot.entries
    elif projection == "unchanged-decision":
        projected = option_snapshot(snapshot, Record({"sets": {decision: {"answer": {"chose": "short"}}}}))
        assert projected.entries == snapshot.entries
    else:
        projected = option_snapshot(snapshot, Record({"sets": {decision: {"answer": {"chose": "long"}}}}))
        assert any(line.startswith("hypothetical selection") for line in Readiness(projected, decision, ()).meaning(decision))
        projected = option_snapshot(projected, Record({"sets": {decision: {"answer": {"chose": "short"}}}}))
    assert projected.answers == snapshot.answers
    assert projected.entries[decision] == snapshot.entries[decision]
    assert binding_value(projected, decision) == binding
    findings = tuple(cli.check(projected))
    assert not findings
    readiness_after = Readiness(projected, decision, findings)
    assert readiness_after.exit_code == 0
    assert readiness_after.meaning(decision) == original
    assert snapshot == before


@pytest.mark.parametrize("explicit", [False, True])
def test_nested_same_id_rewrite_keeps_original_readiness_evidence(explicit):
    """ogy-ukkg: Given reviewed long at five, rewriting it before selecting short never rewrites evidence."""
    decision = "decision/hold-policy"
    snapshot = load_fixture(SHOP)
    snapshot.entries[decision].write("answer", {"chose": "long"})
    original = snapshot.entries[decision].options()[1]
    if explicit:
        snapshot.answers = (EffectiveAnswer("five", decision, original),)
    rewritten = option_snapshot(
        snapshot,
        Record(
            {
                "sets": {
                    decision: {
                        "options": [
                            record_data(snapshot.entries[decision].options()[0]),
                            {"id": "long", "sets": {"parameter/hold": {"value": 3, "unit": "calendar days"}}},
                        ]
                    }
                }
            }
        ),
    )
    selected = option_snapshot(rewritten, Record({"sets": {decision: {"answer": {"chose": "short"}}}}))
    for projected in (rewritten, selected):
        lines = Readiness(projected, decision, ()).meaning(decision)
        answer_id = "five" if explicit else decision
        assert f"  {decision} answer {answer_id} -> parameter/hold value: 5" in lines
        assert f"  {decision} answer {answer_id} -> parameter/hold value: 3" not in lines
        recorded = next(line for line in lines if line.startswith("recorded choice"))
        assert readiness.exact(record_data(original)) in recorded
        assert '"value": 3' in lines[0]


@pytest.mark.parametrize("mirrored", [False, True])
def test_multiple_effective_answers_keep_surviving_readiness_meaning(mirrored):
    """ogy-ukkg: Given independent value and unit answers, ambiguous selections preserve both and show the option separately."""
    decision = "decision/hold-policy"
    snapshot = load_fixture(SHOP)
    snapshot.entries["parameter/hold"].write("value", 5)
    snapshot.entries["parameter/hold"].write("unit", "hours")
    entry = snapshot.entries[decision]
    if mirrored:
        entry.write("answer", {"chose": "long"})
    units = Record({"id": "units", "sets": {"parameter/hold": {"unit": "hours"}}})
    entry.write("options", [*[record_data(option) for option in entry.options()], record_data(units)])
    snapshot.answers = (
        EffectiveAnswer("five", decision, entry.options()[1]),
        EffectiveAnswer("units", decision, units, (Supersession("five", "parameter/hold", (("unit",),)),)),
    )
    before = deepcopy(snapshot)
    projected = option_snapshot(snapshot, Record({"sets": {decision: {"answer": {"chose": "short"}}}}))
    lines = Readiness(projected, decision, ()).meaning(decision)
    assert lines[0] == f"meaning: {decision} {readiness.exact(effective_content(snapshot, decision))}"
    hypothetical = next(line for line in lines if line.startswith("hypothetical selection (not approval):"))
    assert readiness.exact(record_data(entry.options()[0])) in hypothetical
    assert f'  {decision} answer units -> parameter/hold unit: "hours"' in lines
    assert projected.answers == snapshot.answers
    assert snapshot == before


@pytest.mark.parametrize("explicit", [False, True])
def test_selection_revert_drops_hypothetical_readiness(explicit):
    """ogy-ukkg: Given a projected short selection, returning to long restores baseline meaning without a hypothetical label."""
    decision = "decision/hold-policy"
    snapshot = load_fixture(SHOP)
    snapshot.entries[decision].write("answer", {"chose": "long"})
    if explicit:
        snapshot.answers = (EffectiveAnswer("five", decision, snapshot.entries[decision].options()[1]),)
    projected = snapshot
    for choice in ("short", "long"):
        projected = option_snapshot(projected, Record({"sets": {decision: {"answer": {"chose": choice}}}}))
    lines = Readiness(projected, decision, ()).meaning(decision)
    assert lines[0] == f"meaning: {decision} {readiness.exact(effective_content(snapshot, decision))}"
    assert not any(line.startswith("hypothetical selection") for line in lines)


@pytest.mark.parametrize("reverse", [False, True])
def test_duplicate_option_ids_cannot_choose_hypothetical_readiness(reverse):
    """ogy-ukkg: Given duplicate short ids, readiness follows the canonical refusal to select either occurrence."""
    decision = "decision/hold-policy"
    snapshot = load_fixture(SHOP)
    snapshot.entries[decision].write("answer", {"chose": "long"})
    snapshot.answers = (EffectiveAnswer("five", decision, snapshot.entries[decision].options()[1]),)
    duplicates: list[Value] = [{"id": "short", "sets": {"parameter/hold": {"value": value}}} for value in (3, 9)]
    projected = option_snapshot(
        snapshot,
        Record(
            {
                "sets": {
                    decision: {
                        "answer": {"chose": "short"},
                        "options": [
                            *(reversed(duplicates) if reverse else duplicates),
                            record_data(snapshot.entries[decision].options()[1]),
                        ],
                    }
                }
            }
        ),
    )
    assert projected.entries[decision].selected() == []
    lines = Readiness(projected, decision, ()).meaning(decision)
    assert lines[0] == f"meaning: {decision} {readiness.exact(effective_content(snapshot, decision))}"
    assert not any(line.startswith("hypothetical selection") for line in lines)


@pytest.mark.parametrize("field", ["value", "unit"])
@pytest.mark.parametrize("select", [False, True])
def test_readiness_preserves_cross_decision_supersession(field, select):
    """ogy-ukkg: Given a partly superseded five-day answer, mirrors and projections retain its surviving fields."""
    decision = "decision/hold-policy"
    snapshot = load_fixture(SHOP)
    snapshot.entries[decision].write("answer", {"chose": "long"})
    snapshot.entries["parameter/hold"].write("value", 5)
    snapshot.entries["parameter/hold"].write(field, 7 if field == "value" else "hours")
    override = Record({"id": "override", "sets": {"parameter/hold": {field: 7 if field == "value" else "hours"}}})
    snapshot.add(
        Record(
            {
                "kind": "decision",
                "id": "override",
                "area": "shop",
                "says": "Override the hold field.",
                "because": ["pain/abandoned-reservations"],
                "options": [override.data],
            }
        )
    )
    surviving = "unit" if field == "value" else "value"
    snapshot.answers = (
        EffectiveAnswer("five", decision, snapshot.entries[decision].options()[1]),
        EffectiveAnswer(
            "later",
            "decision/override",
            override,
            (Supersession("five", "parameter/hold", ((field,),)),),
        ),
        EffectiveAnswer(
            "pending",
            decision,
            snapshot.entries[decision].options()[0],
            (Supersession("five", "parameter/hold", ((surviving,),)),),
            effective=False,
        ),
    )
    before = deepcopy(snapshot)
    snapshot = option_snapshot(snapshot, Record({"sets": {decision: {"answer": {"chose": "short" if select else "long"}}}}))
    lines = Readiness(snapshot, decision, ()).meaning(decision)
    assert f'"path": ["{field}"]' not in lines[0]
    assert f'"path": ["{surviving}"]' in lines[0]
    assert '"answer": "five"' in lines[0]
    if select and field == "unit":
        assert '"value": 3' in lines[0]
    if not select:
        assert lines[0] == f"meaning: {decision} {readiness.exact(effective_content(snapshot, decision))}"
        assert not any(line.startswith("hypothetical selection") for line in lines)
        result = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"says": "Shop hold duration."}}])
        assert result.snapshot is not None
        assert Readiness(result.snapshot, decision, ()).meaning(decision)[0] == lines[0]
    else:
        assert any(line.startswith("hypothetical selection (not approval):") for line in lines)
        assert snapshot.answers == before.answers


@pytest.mark.parametrize("project", [False, True])
def test_readiness_keeps_explicit_empty_history_without_inline_approval(project):
    """ogy-ukkg: Given empty reviewed history, inline assent and hypothetical choices confer no approval."""
    decision = "decision/hold-policy"
    snapshot = load_fixture(SHOP)
    snapshot.answers = ()
    snapshot.entries[decision].write("answer", {"chose": "long"})
    if project:
        snapshot = option_snapshot(snapshot, Record({"sets": {decision: {"answer": {"chose": "short"}}}}))
    lines = Readiness(snapshot, decision, ()).meaning(decision)
    assert '"effective": []' in lines[0]
    assert "approval: no effective prescription recorded" in lines
    assert not any(line.startswith("recorded choice") for line in lines)
    assert any(line.startswith("hypothetical selection (not approval):") for line in lines) == project
    assert snapshot.answers == ()


@pytest.mark.parametrize("nested", [False, True])
def test_projected_inline_history_remains_original_approval(nested):
    """ogy-ukkg: Given inline five-day evidence, projecting three never records three as approval."""
    decision = "decision/hold-policy"
    snapshot = load_fixture(SHOP)
    snapshot.entries[decision].write("answer", {"chose": "long"})
    before = deepcopy(snapshot)
    projected = option_snapshot(snapshot, Record({"sets": {decision: {"answer": {"chose": "short"}}}}))
    if nested:
        projected = option_snapshot(projected, Record({"sets": {"parameter/hold": {"says": "Shop hold duration."}}}))
    lines = Readiness(projected, decision, ()).meaning(decision)
    assert '"value": 3' in lines[0]
    assert any(line.startswith("hypothetical selection (not approval):") for line in lines)
    assert f"  {decision} answer {decision} -> parameter/hold value: 5" in lines
    recorded = next(line for line in lines if line.startswith("recorded choice"))
    assert '"id": "long"' in recorded and '"value": 5' in recorded
    assert '"value": 3' not in recorded
    assert snapshot == before
    assert projected.answers is None


@pytest.mark.parametrize("warm", [False, True])
def test_projected_selection_displays_meaning_apart_from_reviewed_approval(warm):
    """ogy-ukkg: Given reviewed five and inline assent, selecting three changes meaning, never approval."""
    decision = "decision/hold-policy"
    snapshot = load_fixture(SHOP)
    snapshot.entries["parameter/hold"].write("value", 5)
    snapshot.entries[decision].write("answer", {"chose": "long"})
    snapshot.answers = (EffectiveAnswer("five", decision, snapshot.entries[decision].options()[1]),)
    if warm:
        assert '"value": 5' in Readiness(snapshot, decision, ()).meaning(decision)[0]
    before = deepcopy(snapshot)
    projected = option_snapshot(snapshot, Record({"sets": {decision: {"answer": {"chose": "short"}}}}))
    projected_before = deepcopy(projected)
    lines = Readiness(projected, decision, ()).meaning(decision)
    meaning = next(line for line in lines if line.startswith("meaning:"))
    assert '"value": 3' in meaning
    assert '"value": 5' not in meaning
    assert "approval: recorded in the base, not receipt-verified" in lines
    assert f"  {decision} answer five -> parameter/hold value: 5" in lines
    assert f"  {decision} answer five -> parameter/hold value: 3" not in lines
    recorded = next(line for line in lines if line.startswith("recorded choice"))
    assert '"id": "long"' in recorded and '"value": 5' in recorded
    assert '"value": 3' not in recorded
    assert projected == projected_before
    assert snapshot == before


@pytest.mark.parametrize("depth,same_id", [(0, False), (1, False), (2, False), (1, True), (2, True)])
@pytest.mark.parametrize("field,value", [("id", "renamed"), ("kind", "term"), ("area", "elsewhere")])
@pytest.mark.parametrize("assignment", ["rewrite", "repeat", "remove", "fill"])
def test_nested_identity_prescriptions_refuse_all_barriers(monkeypatch, capsys, *, depth, same_id, field, value, assignment):
    """ogy-f1eo: Nested identity rewrites fail save, handoff and readiness, even with ancestor ids."""
    snapshot = load_fixture(SHOP)
    if assignment == "repeat":
        value = snapshot.entries["parameter/hold"].value(field)
    elif assignment == "remove":
        value = None
    elif assignment == "fill":
        value = {"fill": "identity"}
    effects: Value = {"parameter/hold": {field: value}}
    for index in range(depth):
        effects = {"decision/hold-policy": {"options": [{"id": "short" if same_id else f"inner-{index}", "sets": effects}]}}
    snapshot.entries["decision/hold-policy"].write("options", [{"id": "short", "sets": effects}])
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    for flags in ([], ["--ready", "flow/launch"]):
        assert cli.run(["check", ".", *flags]) == 3
        assert "R1 " in capsys.readouterr().out
    candidate = preview_batch(snapshot, {"members": [], "inspection": {}})
    assert not candidate.can_save and candidate.snapshot is None
    assert any(f.check == "R1" for f in candidate.findings)


def test_projected_verification_names_unbuilt_checks(monkeypatch, capsys):
    """ogy-ss29: Given a projected policy with verify, readiness names the unbuilt checks."""
    snapshot = load_fixture(SHOP)
    snapshot.entries["parameter/hold"].write("verify", [{"runner": "expiry-boundary"}])
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 0
    assert_unbuilt_checks(capsys.readouterr().out)


def test_reordered_inline_patch_names_unbuilt_checks():
    """ogy-ss29: Given reordered policy fields, cached and uncached claims disclose unbuilt verification."""
    snapshot = load_fixture(SHOP)
    decision = snapshot.entries["decision/hold-policy"]
    decision.write("answer", {"chose": "short"})
    decision.write("options", [{"id": i, "sets": {"parameter/hold": {"value": 3, "unit": "calendar days"}}} for i in ("short", "long")])
    decision.child("proposal").write("chose", "long")
    Readiness(snapshot, "flow/launch", tuple(cli.check(snapshot))).render()
    decision.write(
        "options",
        [
            {"id": "short", "sets": {"parameter/hold": {"unit": "calendar days", "value": 3}}},
            {"id": "long", "sets": {"parameter/hold": {"value": 3, "unit": "calendar days"}}},
        ],
    )
    cached = Readiness(snapshot, "flow/launch", tuple(cli.check(snapshot)))
    fresh = replace(snapshot)
    uncached = Readiness(fresh, "flow/launch", tuple(cli.check(fresh)))
    assert cached.render() == uncached.render()
    assert cached.exit_code == uncached.exit_code == 0
    assert_unbuilt_checks(cached.render())


def test_partial_capture_can_save_and_hand_over_but_cannot_claim_ready(capsys):
    """Given T1's holes, preview and handoff succeed; readiness retains the blockers."""
    candidate = preview_batch(load_fixture(T1), {"members": [], "inspection": {}})
    assert candidate.can_save
    assert cli.run(["check", str(T1)]) == 0
    output = capsys.readouterr().out
    assert sum(line.startswith(("C5d ", "C5f ")) for line in output.splitlines()) == 14
    assert sum(line.startswith(("C4", "C6")) for line in output.splitlines()) == 32
    assert cli.run(["check", str(T1), "--ready", "flow/launch"]) == 1
    output = capsys.readouterr().out
    assert "claim: flow/launch" in output
    assert "structural completeness: blocked" in output
    assert "not universal correctness" in output
    assert "obligation:" in output and "status: hole" in output


def test_save_refusal_keeps_other_applicable_diagnostics():
    """Given an identity fault in a projected option, refuse while retaining T1's holes."""
    batch: Value = [
        {
            "address": "decision/result-timing",
            "patch": {"options": [{"id": "collide", "sets": {"term/worker": {"area": "delegation"}}}]},
        }
    ]
    result = preview_batch(load_fixture(T1), batch)
    assert result.snapshot is None and not result.can_save
    assert any(f.check == "R1" for f in result.findings)
    assert sum(f.check in {"C5d", "C5f"} for f in result.findings) == 14


def test_shop_separates_approval_from_unbuilt_verification(monkeypatch, capsys):
    """ogy-ss29: Given unapproved meaning and declared verification, C10a still blocks."""
    snapshot = load_fixture(SHOP)
    snapshot.entries["parameter/hold"].write("value", 5)
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)),)
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 1
    output = capsys.readouterr().out
    assert "current approval: blocked" in output and "C10a " in output
    assert '"value": 5' in output
    assert "ready" not in output.splitlines()
    assert_unbuilt_checks(output)


def test_source_declaration_names_unbuilt_observation(monkeypatch, capsys):
    """ogy-ss29: Given an unknown source revision, readiness discloses the missing inspection."""
    snapshot = load_fixture(SHOP)
    snapshot.entries["flow/launch"].write("src", [{"location": "missing.py", "revision": "unknown"}])
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 0
    output = capsys.readouterr().out
    assert "not checked: C1c source inspection (not built)" in output
    assert_unbuilt_checks(output)


def test_loaded_choice_is_never_presented_as_receipt_verified(monkeypatch, capsys):
    """Given a plain YAML choice, readiness names its actual trust boundary."""
    snapshot = load_fixture(SHOP)
    snapshot.entries["parameter/hold"].write("value", 5)
    snapshot.entries["decision/hold-policy"].write("answer", {"chose": "long"})
    snapshot.approval_claims = (ApprovalClaim("parameter/hold", (("value",),)),)
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    # The full check also compares the proposed three-day projection to the recorded five.
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 1
    output = capsys.readouterr().out
    assert "recorded in the base, not receipt-verified" in output
    assert "five calendar days" in output
    assert '"value": 3' in output and "candidate choices (not approval)" in output
    assert "C10a decision/hold-policy#options/short/parameter/hold" in output


def test_integrity_outside_closure_still_refuses_claim(tmp_path, capsys):
    """Given corrupt unrelated input, no scoped readiness claim promises a trustworthy base."""
    (tmp_path / "bad.yml").write_text("kind: invalid\n")
    assert cli.run(["check", str(tmp_path), "--ready", "flow/launch"]) == 3
    assert "trustworthy base" in capsys.readouterr().out


def test_outside_work_is_visible_without_vetoing_shop(monkeypatch, capsys):
    """Given unrelated unfinished work, readiness explains its exclusion and still passes."""
    snapshot = load_fixture(SHOP)
    snapshot.add(Record({"kind": "flow", "id": "outside", "area": "shop"}))
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 0
    output = capsys.readouterr().out
    assert "outside: C5a flow/outside" in output
    assert "scope: flow/outside |" not in output
    assert "scope: parameter/hold | via: flow/launch" in output


def test_outside_parameter_finding_displays_registered_context(capsys):
    """ogy-q8iz: Given an unused parameter, scoped readiness shows its registered diagnostic context."""
    assert cli.run(["check", "tests/fixtures/v3/delegate-missing", "--ready", "flow/launch"]) == 1
    outside = next(line for line in capsys.readouterr().out.splitlines() if line.startswith("outside: C6b "))
    assert outside == (
        "outside: C6b parameter/deadline declare a consumer"
        " | category: hint | snapshot: . | responsible: owner"
        " | next: ask: What choice should govern parameter/deadline (C6b)?"
        " | affected: parameter/deadline"
    )


@pytest.mark.parametrize("flags", [["--observations"], ["--ready", "flow/launch", "--observ"], ["--run", "decision/hold-policy#verify/0"]])
def test_removed_claim_flags_are_refused(flags):
    with pytest.raises(SystemExit) as result:
        cli.run(["check", str(SHOP), *flags])
    assert result.value.code == 2


def test_declared_execution_names_unbuilt_checks(monkeypatch, capsys):
    """ogy-ss29: Given a declared runner, readiness cannot claim it was executed."""
    snapshot = load_fixture(SHOP)
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 0
    output = capsys.readouterr().out
    assert_unbuilt_checks(output)
    assert "selected verification: pass" not in output


def test_verification_declaration_cannot_certify_success(monkeypatch, capsys):
    """ogy-ss29: With result claims removed, even a fixed policy discloses unbuilt success checking."""
    snapshot = load_fixture(SHOP)
    snapshot.entries["decision/hold-policy"].write("options", [])
    snapshot.entries["decision/hold-policy"].drop("proposal")
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    assert cli.run(["check", ".", "--ready", "flow/launch"]) == 0
    output = capsys.readouterr().out
    assert_unbuilt_checks(output)
    assert "selected verification: pass" not in output


def generated_entries(depth, variant, defect):
    """Small schema subset: private actors/reasons, cross-area grants and a detached faulty island."""
    entries = {}

    def add(kind, identity, area, **fields):
        entries[f"{kind}/{identity}"] = {"kind": kind, "id": identity, "area": area, "says": identity, **fields}

    for area in ("west", "east"):
        add("area", area, area)
    for index in range(depth + 2):
        name = f"node-{index}"
        area = "west" if index % 2 else "east"
        add("actor", f"actor-{index}", area, nature="program")
        add("pain", f"pain-{index}", area)
        reason = [f"pain/pain-{index}"]
        add("parameter", f"limit-{index}", area, value=3, unit="days", because=reason)
        add(
            "flow",
            name,
            area,
            because=reason,
            entries=[{"id": "start", "kind": "start", "source": f"actor/actor-{index}", "to": f"flow/{name}#steps/work"}],
            steps=[
                {
                    "id": "work",
                    "who": f"actor/actor-{index}",
                    "does": "Work.",
                    "uses": [f"parameter/limit-{index}"],
                    "outcomes": [{"id": "done", "label": "Done", "to": {"complete": "Finished."}}],
                }
            ],
        )
        if index <= depth:
            grant: dict[str, Value] = {"id": "grant", "defers": [f"flow/{name}"]}
            if index < depth:
                grant["delegates"] = {"targets": [f"decision/grant-{index + 1}"]}
            choice = {} if variant == "unanswered" else {"answer": {"chose": "skip" if variant == "rejected" else "grant"}}
            add("decision", f"grant-{index}", area, because=reason, applies_to=[f"flow/{name}"], options=[grant, {"id": "skip"}], **choice)
    # Every snapshot has outside defects, even when the subject is ready. Same area never joins it.
    entries[f"flow/node-{depth + 1}"]["says"] = ""
    entries[f"parameter/limit-{depth + 1}"]["area"] = "outside-absent"
    target = entries[f"parameter/limit-{depth}"]
    if defect == "value":
        target["value"] = ""
    elif defect == "area":
        target["area"] = "absent"
    elif defect == "description":
        entries[f"flow/node-{depth}"]["says"] = ""
    return entries


def oracle_relations(owner, value, relations, areas):
    if isinstance(value, dict):
        for field, content in value.items():
            if field == "area":
                areas.add((owner, f"area/{content}"))
            elif field in {"because", "who", "source", "to", "uses", "defers", "targets", "applies_to"}:
                targets = content if isinstance(content, list) else [content]
                relations.update((owner, target.split("#")[0]) for target in targets if isinstance(target, str) and "/" in target)
                oracle_relations(owner, content, relations, areas)
            elif field not in {"options", "answer"}:
                oracle_relations(owner, content, relations, areas)
    elif isinstance(value, list):
        for item in value:
            oracle_relations(owner, item, relations, areas)


def entry_closure(entries, subject):
    """Relational fixed point over this generator's vocabulary; no production graph/link helpers."""
    relations = set()
    areas = set()

    for address, entry in entries.items():
        oracle_relations(address, entry, relations, areas)
        if entry["kind"] == "decision":
            chosen = entry.get("answer", {}).get("chose")
            for option in entry["options"]:
                if chosen is None or option["id"] == chosen:
                    oracle_relations(address, option, relations, areas)
    closure = {subject}
    while True:
        expanded = closure | {right for left, right in areas | relations if left in closure}
        expanded |= {left for left, right in relations if right in closure}
        if expanded == closure:
            return closure
        closure = expanded


def expected_identities(entries, subject):
    """Enumerate all possible faults of the generated subset, independently of plain check too."""
    closure = entry_closure(entries, subject)
    identities: set[tuple[str, str, str, tuple[tuple[str, str], ...], tuple[str, ...]]] = set()
    for address, entry in entries.items():
        if address not in closure:
            continue
        if f"area/{entry['area']}" not in entries:
            identities.add(("C1", "C1.entry-link", address, (("str", "area"),), tuple(sorted((address, f"area/{entry['area']}")))))
        if entry["kind"] == "parameter" and entry["value"] == "":
            identities.add(("C6a", "C6a.parameter-value", address, (), (address,)))
        if entry["kind"] == "flow" and not entry["says"]:
            identities.add(("C5a", "C5a.flow-description", address, (), (address,)))
    return identities


def assert_generated_readiness(entries, claim):
    expected = expected_identities(entries, "flow/node-0")
    assert {finding.identity for finding in claim.scoped} == expected
    assert claim.exit_code == int(bool(expected))


@pytest.mark.parametrize("depth", [1, 2, 4])
@pytest.mark.parametrize("variant", ["accepted", "unanswered", "rejected"])
@pytest.mark.parametrize("defect", ["none", "value", "area", "description"])
def test_generated_readiness_matches_independent_entry_oracle(tmp_path, capsys, depth, variant, defect):
    """ogy-3cqi: exact identities/status for nested grants, cross-area links and unrelated defects."""
    entries = generated_entries(depth, variant, defect)
    for address, data in entries.items():
        path = tmp_path / f"{address}.yml"
        path.parent.mkdir(exist_ok=True)
        any_yaml.replace(path, data)
    snapshot = load(tmp_path)
    claim = Readiness(snapshot, "flow/node-0", tuple(cli.check(snapshot)))
    assert_generated_readiness(entries, claim)
    assert any(f.subject == f"flow/node-{depth + 1}" for f in claim.findings)
    assert cli.run(["check", str(tmp_path), "--ready", "flow/node-0"]) == int(bool(expected_identities(entries, "flow/node-0")))
    output = capsys.readouterr().out
    actual_scope = {line.split()[1].split("#")[0] for line in output.splitlines() if line.startswith("scope:")}
    assert actual_scope == entry_closure(entries, "flow/node-0")
    assert ("ready" in output.splitlines()) == (claim.exit_code == 0)


@pytest.mark.parametrize("mutation", ["drop-edge", "no-findings"])
def test_independent_oracle_detects_broken_readiness(monkeypatch, mutation):
    """ogy-3cqi: the same assertion fails for a lost grant edge and for an empty finding result."""
    entries = generated_entries(2, "accepted", "value")
    snapshot = Snapshot()
    for data in entries.values():
        snapshot.add(Record(data))
    claim = Readiness(snapshot, "flow/node-0", tuple(cli.check(snapshot)))
    assert_generated_readiness(entries, claim)
    if mutation == "drop-edge":
        # Only remove the grant-1 -> grant-2 edge; the independent expectation retains it.
        broken_entries = deepcopy(entries)
        broken_entries["decision/grant-1"]["options"][0].pop("delegates")
        broken = Snapshot()
        for data in broken_entries.values():
            broken.add(Record(data))
        monkeypatch.setattr(readiness, "dependency_paths", lambda base, subject: dependency_paths(broken, subject))
    else:
        claim = replace(claim, findings=())
    with pytest.raises(AssertionError):
        assert_generated_readiness(entries, claim)


def assert_unbuilt_checks(output):
    assert [line for line in output.splitlines() if line.startswith("not checked:")] == [
        "not checked: C1c source inspection (not built)",
        "not checked: V1a evidence freshness (not built)",
        "not checked: V1b selected execution (not built)",
        "not checked: C2b definition hints (not built)",
        "not checked: C3a avoided words (not built)",
        "not checked: C5h route hints (not built)",
    ]
    assert "built checks only" in output


@pytest.mark.parametrize("subject", ["flow/launch", "actor/clerk"])
@pytest.mark.parametrize("corrupt", [False, True])
def test_every_readiness_claim_names_the_same_unbuilt_checks(subject, corrupt):
    """ogy-ss29: The six disclosures are unconditional, including claims with no source or contract and corrupt bases."""
    snapshot = load_fixture(SHOP)
    for entry in snapshot.entries.values():
        entry.drop("src")
        entry.drop("verify")
        entry.drop("avoid")
    if corrupt:
        snapshot.entries["actor/clerk"].write("id", "wrong")
    claim = Readiness(snapshot, subject, tuple(cli.check(snapshot)))
    assert claim.exit_code == (3 if corrupt else 0)
    assert_unbuilt_checks(claim.render())


@pytest.mark.parametrize(
    ("target", "malformed", "exit_code"),
    [("flow/launch", True, 3), ("flow/missing", False, 1), ("actor/clerk", False, 1)],
)
def test_cli_early_readiness_refusals_disclose_all_unbuilt_checks(tmp_path, capsys, target, malformed, exit_code):
    """ogy-ss29: Loader integrity and invalid readiness targets still disclose the fixed six checks exactly once."""
    directory = tmp_path / "shop"
    copytree(SHOP, directory)
    if malformed:
        (directory / "actor/broken.yml").write_text("kind: actor\nid: broken\narea: shop\nsays: []\n")
    assert cli.run(["check", str(directory), "--ready", target]) == exit_code
    output = capsys.readouterr().out
    assert ("R1 " if malformed else "readiness claim must name a live flow") in output
    assert [line for line in output.splitlines() if line.startswith("not checked:")] == [
        "not checked: C1c source inspection (not built)",
        "not checked: V1a evidence freshness (not built)",
        "not checked: V1b selected execution (not built)",
        "not checked: C2b definition hints (not built)",
        "not checked: C3a avoided words (not built)",
        "not checked: C5h route hints (not built)",
    ]
