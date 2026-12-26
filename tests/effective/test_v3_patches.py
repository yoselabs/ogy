"""Option-produced snapshots obey plain entry checks (ogy-w4pr)."""

from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import any_yaml
import pytest
from tests.v3_records import copy_frozen_fixture, edit_options, load_fixture, record_answer, write_answer

from ogy.adapters import cli
from ogy.adapters.cli import run
from ogy.check.checks import check
from ogy.effective.assignments import prescribed_options, projection_sources
from ogy.effective.candidates import option_snapshot
from ogy.effective.links import check_links
from ogy.entries.model import EffectiveAnswer, Record, Supersession, Value
from ogy.entries.records import record_data
from ogy.storage.snapshot import load

FIXTURES = Path(__file__).parents[1] / "fixtures/v3"


def patch_fixture(root, patches):
    copy_frozen_fixture(FIXTURES / "gap-decisions/accepted.yml", root, reviewed=False, dirs_exist_ok=True)
    path = root / "decision/no-follow-up.yml"
    decision = load(root).entries["decision/no-follow-up"]
    write_answer(root, "decision/no-follow-up", "accept")
    edit_options(decision)[1].write("sets", patches)
    any_yaml.replace(path, record_data(decision))


def test_readiness_checks_owning_area_references_without_other_members(v3_root, capsys):
    patch_fixture(v3_root, {})
    any_yaml.replace((v3_root / "flow/unrelated.yml"), {"id": "unrelated", "kind": "flow", "area": "shop"})
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 0
    capsys.readouterr()
    area = load(v3_root).entries["area/shop"]
    area.write("area", "missing")
    any_yaml.replace((v3_root / "area/shop.yml"), record_data(area))
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(v3_root), *claim]) == int(bool(claim))
        output = capsys.readouterr().out
        assert "C1 area/shop target area/missing" in output
        if claim:
            assert "outside: C5a flow/unrelated" in output
            assert "scope: flow/unrelated |" not in output


def test_option_snapshot_recurses_into_replacement_with_same_id(v3_root, capsys):
    patch_fixture(
        v3_root,
        {
            "decision/policy": {
                "options": [{"id": "create", "sets": {"term/new": {"area": "shop", "facts": {"x": {"source": "actor/missing"}}}}}],
            }
        },
    )
    policy = {
        "id": "policy",
        "kind": "decision",
        "area": "shop",
        "options": [{"id": "create", "sets": {"term/new": {"area": "shop", "facts": {"x": {"source": "actor/service"}}}}}],
    }
    any_yaml.replace((v3_root / "decision/policy.yml"), policy)
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(v3_root), *claim]) == int(bool(claim))
        output = capsys.readouterr().out
        assert "C1 decision/no-follow-up#options/handle/decision/policy#options/create/term/new#facts/x target actor/missing" in output


@pytest.mark.parametrize(
    ("patches", "diagnostic"),
    [
        (
            {
                "decision/new": {
                    "area": "shop",
                    "uses": ["parameter/deadline"],
                    "options": [{"id": "drop", "sets": {"parameter/deadline": None}}],
                }
            },
            "parameter/deadline",
        ),
        ({"decision/new": {"area": "shop", "options": [{"id": "a"}], "proposal": {"chose": "missing"}}}, "missing option missing"),
        ({"flow/bad/id": {}}, "flow/bad/id"),
    ],
)
@pytest.mark.parametrize("with_area", [False, True])
def test_option_snapshot_rejects_nested_removals_picks_and_addresses(v3_root, capsys, patches, diagnostic, with_area):
    patches = deepcopy(patches)
    if not with_area and "decision/new" in patches:
        patches["decision/new"].pop("area")
        diagnostic = "missing required field"
    patch_fixture(v3_root, patches)
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(v3_root), *claim]) == (3 if not with_area or "flow/bad/id" in patches else int(bool(claim)))
        captured = capsys.readouterr()
        output = captured.err if not with_area or "flow/bad/id" in patches else captured.out
        assert diagnostic in output


def test_option_snapshot_resolves_its_own_creations(v3_root, capsys):
    patch_fixture(
        v3_root,
        {
            "decision/policy": {
                "area": "shop",
                "because": ["pain/work-needed"],
                "uses": ["parameter/new"],
                "options": [{"id": "keep"}],
                "proposal": {"chose": "keep"},
            },
            "parameter/new": {"area": "shop", "because": ["pain/work-needed"], "value": 5, "unit": "days"},
        },
    )
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(v3_root), *claim]) == 0
        output = capsys.readouterr().out
        assert "C1 " not in output and "R1 " not in output


def test_projected_findings_keep_option_and_entry_addresses(v3_root):
    patch_fixture(v3_root, {"decision/new": {"area": "shop", "proposal": {"chose": "missing"}}})
    findings = check(load(v3_root))
    assert any(
        finding.check == "C1" and "decision/no-follow-up#options/handle" in finding.addresses and "decision/new" in finding.addresses
        for finding in findings
    )


@pytest.mark.parametrize(
    "patch",
    [
        {"area": None},
        {"steps": [{"id": "same"}, {"id": "same"}]},
        {"steps": "wrong"},
        {"id": "renamed"},
    ],
)
def test_option_patch_obeys_entry_shape_and_identity(v3_root, capsys, patch):
    patch_fixture(v3_root, {"flow/worker": patch})
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(v3_root), *claim]) == 3
        assert "R1 " in capsys.readouterr().err


def test_option_snapshot_recurses_with_sibling_creations(v3_root, capsys):
    patch_fixture(
        v3_root,
        {
            "decision/policy": {
                "area": "shop",
                "because": ["pain/work-needed"],
                "options": [
                    {
                        "id": "create",
                        "sets": {
                            "parameter/new": {"area": "shop", "because": ["pain/work-needed"], "value": 5, "unit": "days"},
                        },
                    }
                ],
            },
        },
    )
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.endswith("ready\n")


def test_self_patching_option_terminates(v3_root, capsys):
    patch_fixture(v3_root, {"decision/no-follow-up": {"says": "Updated purpose."}})
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.endswith("ready\n")


def test_option_removing_unused_entry_is_clean(v3_root, capsys):
    patch_fixture(v3_root, {"parameter/deadline": None})
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(v3_root), *claim]) == 0
        lines = capsys.readouterr().out.splitlines()
        projected = [line for line in lines if " | category: " in line and "#options/handle" in line]
        assert all(line.startswith("C7a ") and "pain/timeout-needed" in line for line in projected)


def test_unrelated_option_findings_do_not_leak_into_projection_readiness(v3_root, capsys):
    patch_fixture(v3_root, {"parameter/deadline": {"value": 4}})
    policy = {
        "id": "policy",
        "kind": "decision",
        "area": "shop",
        "options": [{"id": "keep", "delegates": {"targets": ["decision/missing"], "when": {"text": "Small."}}}],
    }
    any_yaml.replace((v3_root / "decision/policy.yml"), policy)
    write_answer(v3_root, "decision/policy", "keep", identity="policy")
    assert run(["check", str(v3_root)]) == 0
    output = capsys.readouterr().out
    assert output.count("target decision/missing") == 1
    assert "#options/handle" not in output
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.endswith("ready\n")


def test_created_nested_option_is_diffed_against_parent_projection(v3_root):
    patch_fixture(
        v3_root,
        {
            "decision/policy": {
                "area": "shop",
                "options": [
                    {
                        "id": "adjust",
                        "delegates": {"targets": ["decision/missing"], "when": {"text": "Small."}},
                        "sets": {"parameter/deadline": {"value": 4}},
                    }
                ],
            }
        },
    )
    findings = [finding for finding in check(load(v3_root)) if "target decision/missing" in finding.text]
    assert len(findings) == 1
    assert findings[0].subject == "decision/no-follow-up#options/handle/decision/policy#options/adjust"


def test_option_does_not_inherit_unrelated_base_findings(v3_root, capsys):
    patch_fixture(v3_root, {"parameter/deadline": {"value": 4}})
    path = v3_root / "decision/unrelated.yml"
    any_yaml.replace(path, {"id": "unrelated", "kind": "decision", "area": "shop", "uses": ["parameter/missing"]})
    assert run(["check", str(v3_root)]) == 0
    output = capsys.readouterr().out
    assert output.count("target parameter/missing") == 1
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.endswith("ready\n")


def test_unknown_sources_do_not_connect_unrelated_projection_findings(v3_root, capsys):
    patch_fixture(v3_root, {"term/one": {"area": "shop", "because": ["pain/work-needed"], "facts": {"x": {"source": "unknown"}}}})
    unrelated = {
        "id": "two",
        "kind": "term",
        "area": "shop",
        "facts": {"x": {"source": "unknown", "reads": ["term/missing#facts/x"]}},
    }
    (v3_root / "term").mkdir(exist_ok=True)
    any_yaml.replace((v3_root / "term/two.yml"), unrelated)
    assert run(["check", str(v3_root)]) == 0
    assert "target term/missing#facts/x" in capsys.readouterr().out
    assert run(["check", str(v3_root), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.endswith("ready\n")


@pytest.mark.parametrize("case", ["duplicate", "coverage"])
@pytest.mark.parametrize("nested", [False, True])
def test_option_runs_identity_and_call_checks(v3_root, capsys, case, nested):
    if case == "duplicate":
        patches = {"parameter/worker": {"area": "shop", "value": 4}}
        diagnostic = "identity worker"
    else:
        launch = load_fixture(FIXTURES / "delegate-missing" / "entries").entries["flow/launch"]
        launch.records("steps")[0].records("outcomes")[0].write("covers", ["flow/launch#outcomes/spawn/ack"])
        patches = {"flow/launch": {"steps": record_data(launch)["steps"]}}
        diagnostic = "not this call's completion"
    if nested:
        patches = {"decision/policy": {"area": "shop", "options": [{"id": "apply", "sets": patches}]}}
    patch_fixture(v3_root, patches)
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(v3_root), *claim]) == (3 if case == "duplicate" else int(bool(claim)))
        captured = capsys.readouterr()
        assert diagnostic in (captured.err if case == "duplicate" else captured.out)


def test_nested_option_does_not_inherit_its_parent_findings(v3_root, capsys):
    patch_fixture(
        v3_root,
        {
            "decision/policy": {
                "area": "shop",
                "uses": ["parameter/missing"],
                "options": [{"id": "adjust", "sets": {"parameter/deadline": {"value": 4}}}],
            }
        },
    )
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(v3_root), *claim]) == int(bool(claim))
        output = capsys.readouterr().out
        assert output.count("target parameter/missing") == 1
        assert "#options/adjust/decision/policy target parameter/missing" not in output


def test_removal_by_an_unpicked_option_is_not_checked_against_unchanged_decision_options(v3_root, capsys):
    """The removing option is not the chosen one, so its world is skipped (ogy-5soj8)."""
    patch_fixture(v3_root, {"parameter/deadline": None})
    policy = {
        "id": "policy",
        "kind": "decision",
        "area": "shop",
        "options": [{"id": "keep", "sets": {"parameter/deadline": {"value": 4}}}],
    }
    any_yaml.replace((v3_root / "decision/policy.yml"), policy)
    write_answer(v3_root, "decision/policy", "keep", identity="policy")
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(v3_root), *claim]) == 0
        assert "target parameter/deadline" not in capsys.readouterr().out


@pytest.mark.parametrize(
    ("patch", "path"),
    [
        ({"verify": [{"runner": "fixture", "inputs": ["parameter/missing"]}]}, "verify[0].inputs[0]"),
        ({"uses": ["parameter/missing", "parameter/missing"]}, "uses[1]"),
    ],
)
def test_projected_reference_errors_keep_distinct_field_paths(v3_root, patch, path):
    patch_fixture(v3_root, {"decision/policy": patch})
    policy = {
        "id": "policy",
        "kind": "decision",
        "area": "shop",
        "uses": ["parameter/missing"],
    }
    any_yaml.replace((v3_root / "decision/policy.yml"), policy)
    findings = check(load(v3_root))
    assert any(finding.field_path == path and finding.subject.startswith("decision/no-follow-up#options/handle/") for finding in findings)
    assert {finding.identity for finding in findings} == {replace(finding, text="Reworded diagnostic").identity for finding in findings}


def partially_superseded_shop(*, reverse=False, variant="same", identity="extra", owner="hold-policy"):
    """Reviewed long retains only its term creation; short introduces a changed long."""
    snapshot = load_fixture(FIXTURES / "pet-shop" / "entries")
    creation: dict[str, Value] = {f"term/{identity}": {"area": "shop", "says": "Extra."}}
    reviewed = Record({"id": "long", "sets": {**creation, "flow/launch": {"src": [{"location": "old.py"}]}}})
    inner: dict[str, Value] = {"id": "fresh" if variant == "fresh" else "long", "sets": creation}
    if variant == "label":
        inner["label"] = "Create the term."
    waiting: dict[str, Value] = {
        "id": "short",
        "sets": {
            f"actor/{identity}": {"area": "shop", "says": "Extra actor.", "nature": "human"},
            f"decision/{owner}": {"options": [inner, {"id": "empty"}], "proposal": {"chose": inner["id"]}},
        },
    }
    snapshot.entries["decision/hold-policy"].write("options", [record_data(reviewed), waiting])
    entry = snapshot.entries.pop("decision/hold-policy")
    entry.write("id", owner)
    snapshot.entries[f"decision/{owner}"] = entry
    snapshot.answers = (
        EffectiveAnswer(f"old-{owner}", f"decision/{owner}", reviewed),
        EffectiveAnswer(
            f"new-{owner}",
            f"decision/{owner}",
            Record({"id": "source", "sets": {"flow/launch": {"src": [{"location": "new.py"}]}}}),
            (Supersession(f"old-{owner}", "flow/launch", ((),)),),
        ),
    )
    if reverse:
        snapshot.answers = tuple(reversed(snapshot.answers))
    return snapshot


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("variant", ["same", "label", "fresh"])
def test_partial_supersession_nested_collision_refuses_cli(monkeypatch, capsys, reverse, variant):
    """ogy-sr4b: Given partial supersession, a changed nested choice still exposes R1 in either order."""
    snapshot = partially_superseded_shop(reverse=reverse, variant=variant)
    monkeypatch.setattr("ogy.adapters.verb_run.load", lambda *a, **kw: snapshot)
    for flags in ([], ["--ready", "flow/launch"]):
        assert cli.run(["check", ".", *flags]) == 3
        output = capsys.readouterr().err
        assert "R1 " in output and "identity extra" in output


@pytest.mark.parametrize("reverse", [False, True])
def test_changed_candidate_matching_survivor_is_projected(reverse):
    """ogy-sr4b: When a changed candidate equals a survivor, its own nested snapshot is still checked."""
    snapshot = partially_superseded_shop(reverse=reverse)
    survivor = next(option for _, option in prescribed_options(snapshot) if option.text("id") == "long")
    waiting = snapshot.entries["decision/hold-policy"].options()[1]
    nested = option_snapshot(snapshot, waiting).entries["decision/hold-policy"].options()[0]
    assert nested == survivor
    visited = []

    def observe(current):
        if "actor/extra" in current.entries and "term/extra" in current.entries:
            visited.append(current)
        return []

    check_links(snapshot, observe, projection_options=projection_sources)
    assert visited


@pytest.mark.parametrize("count", [1, 2, 4])
@pytest.mark.parametrize("answers", ["history"])
def test_independent_edits_keep_siblings_at_root_with_linear_steps(count, answers):
    """ogy-sr4b: Given independent edited choices, only their own changed children are nested."""
    snapshot = load_fixture(FIXTURES / "pet-shop" / "entries")
    snapshot.entries.pop("decision/hold-policy")
    snapshot.answers = () if answers == "history" else None
    for index in range(count):
        owner = f"policy-{index}"
        independent = partially_superseded_shop(identity=f"extra-{index}", owner=owner)
        entry = independent.entries[f"decision/{owner}"]
        snapshot.entries[f"decision/{owner}"] = entry
        if answers == "history":
            assert independent.answers is not None and snapshot.answers is not None
            snapshot.answers += independent.answers
    steps = []

    def observe(current):
        steps.append(current)
        return []

    check_links(snapshot, observe, projection_options=projection_sources)
    for index in range(count):
        combined = [current for current in steps if f"actor/extra-{index}" in current.entries and f"term/extra-{index}" in current.entries]
        assert combined
        for current in combined:
            assert not any(
                f"{kind}/extra-{other}" in current.entries for other in range(count) if other != index for kind in ("actor", "term")
            )
            changed = [
                entry
                for owner, entry in current.entries.items()
                if owner.startswith("decision/policy-") and entry.options()[1].text("id") == "empty"
            ]
            assert len(changed) == 1
    # Each projection is observed twice (diff and recursive baseline), plus the root.
    assert len(steps) <= 1 + (8 if answers == "history" else 6) * count


def nested_answer_shop(depth, answers):
    snapshot = load_fixture(FIXTURES / "pet-shop" / "entries")
    owner = "decision/hold-policy"
    effects: Value = {"parameter/hold": {"value": 5}}
    choice: dict[str, Value] = {"id": "short", "sets": effects}
    for _ in range(depth - 1):
        choice = {"id": "short", "sets": {owner: {"options": [choice, {"id": "long"}]}}}
    entry = snapshot.entries[owner]
    entry.write("options", [choice, {"id": "long"}])
    if answers == "events":
        record_answer(snapshot, owner, "short")
    elif answers == "history":
        snapshot.answers = (EffectiveAnswer("reviewed", owner, Record(choice)),)
    return snapshot


@pytest.mark.parametrize("depth", [2, 4, 8, 10])
@pytest.mark.parametrize("answers", ["events", "history"])
def test_selected_nested_choices_use_one_projection_per_effect(depth, answers):
    """ogy-sr4b: A reviewed event or checking input cannot duplicate a changed candidate's subtree."""
    snapshot = nested_answer_shop(depth, answers)
    observed = []

    def observe(current):
        observed.append(current)
        return []

    check_links(snapshot, observe, projection_options=projection_sources)
    assert len(observed) == 1 + 2 * depth
    assert sum(current.entries["parameter/hold"].value("value") == 5 for current in observed) == 2


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("label", [False, True])
def test_label_edit_does_not_replay_a_superseded_creation(monkeypatch, capsys, reverse, label):
    """ogy-sr4b: Sonnet C: a label edit cannot restore a superseded identity prescription."""
    snapshot = load_fixture(FIXTURES / "pet-shop" / "entries")
    owner = "decision/hold-policy"
    original = Record({"id": "short", "sets": {"actor/extra": {"area": "shop", "nature": "human"}, "parameter/hold": {"value": 3}}})
    candidate = record_data(original)
    if label:
        candidate["label"] = "Keep the same policy."
    snapshot.entries[owner].write("options", [candidate, {"id": "long"}, {"id": "remove", "sets": {"actor/extra": None}}])
    snapshot.add(Record({"kind": "term", "id": "extra", "area": "shop", "says": "Extra."}))
    snapshot.answers = (
        EffectiveAnswer("old", owner, original),
        EffectiveAnswer(
            "new", owner, Record({"id": "remove", "sets": {"actor/extra": None}}), (Supersession("old", "actor/extra", ((),)),)
        ),
    )
    if reverse:
        snapshot.answers = tuple(reversed(snapshot.answers))
    monkeypatch.setattr("ogy.adapters.verb_run.load", lambda *a, **kw: snapshot)
    for flags in ([], ["--ready", "flow/launch"]):
        assert cli.run(["check", ".", *flags]) == 0
        assert "R1 " not in capsys.readouterr().out
