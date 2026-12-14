"""Option-produced snapshots obey plain entry checks (ogy-w4pr)."""

import shutil
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import any_yaml
import pytest
from tests.v3_records import edit_options, load_fixture, patch_record

from ogy.v3 import cli
from ogy.v3.assignments import prescribed_options, projection_sources
from ogy.v3.candidates import OptionProjection, option_snapshot
from ogy.v3.cli import check, run
from ogy.v3.links import check_links
from ogy.v3.model import EffectiveAnswer, Record, Supersession, Value
from ogy.v3.records import record_data
from ogy.v3.snapshot import load

FIXTURES = Path(__file__).parent / "fixtures/v3"


def patch_fixture(root, patches):
    shutil.copytree(FIXTURES / "delegate-missing", root, dirs_exist_ok=True)
    path = root / "decision/no-follow-up.yml"
    path.parent.mkdir(exist_ok=True)
    shutil.copyfile(FIXTURES / "gap-decisions/accepted.yml", path)
    decision = load(root).entries["decision/no-follow-up"]
    edit_options(decision)[1].write("sets", patches)
    any_yaml.replace(path, record_data(decision))


def test_readiness_checks_owning_area_references_without_other_members(tmp_path, capsys):
    patch_fixture(tmp_path, {})
    any_yaml.replace((tmp_path / "flow/unrelated.yml"), {"id": "unrelated", "kind": "flow", "area": "shop"})
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 0
    capsys.readouterr()
    area = load(tmp_path).entries["area/shop"]
    area.write("area", "missing")
    any_yaml.replace((tmp_path / "area/shop.yml"), record_data(area))
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(tmp_path), *claim]) == int(bool(claim))
        output = capsys.readouterr().out
        assert "C1 area/shop target area/missing" in output
        if claim:
            assert "outside: C5a flow/unrelated" in output
            assert "scope: flow/unrelated |" not in output


def test_option_snapshot_recurses_into_replacement_with_same_id(tmp_path, capsys):
    patch_fixture(
        tmp_path,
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
    any_yaml.replace((tmp_path / "decision/policy.yml"), policy)
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(tmp_path), *claim]) == int(bool(claim))
        output = capsys.readouterr().out
        assert "C1 decision/no-follow-up#options/handle/decision/policy#options/create/term/new#facts/x target actor/missing" in output


@pytest.mark.parametrize(
    ("patches", "diagnostic"),
    [
        (
            {
                "decision/new": {
                    "area": "shop",
                    "options": [{"id": "drop", "sets": {"parameter/deadline": None}, "defers": ["parameter/deadline"]}],
                }
            },
            "parameter/deadline",
        ),
        ({"decision/new": {"area": "shop", "options": [{"id": "a"}], "proposal": {"chose": "missing"}}}, "missing option missing"),
        ({"flow/bad/id": {}}, "flow/bad/id"),
    ],
)
@pytest.mark.parametrize("with_area", [False, True])
def test_option_snapshot_rejects_nested_removals_picks_and_addresses(tmp_path, capsys, patches, diagnostic, with_area):
    patches = deepcopy(patches)
    if not with_area and "decision/new" in patches:
        patches["decision/new"].pop("area")
        diagnostic = "missing required field"
    patch_fixture(tmp_path, patches)
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(tmp_path), *claim]) == (3 if not with_area or "flow/bad/id" in patches else int(bool(claim)))
        output = capsys.readouterr().out
        assert diagnostic in output


def test_option_snapshot_resolves_its_own_creations(tmp_path, capsys):
    patch_fixture(
        tmp_path,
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
        assert run(["check", str(tmp_path), *claim]) == 0
        output = capsys.readouterr().out
        assert "C1 " not in output and "R1 " not in output


def test_projected_findings_keep_option_and_entry_addresses(tmp_path):
    patch_fixture(tmp_path, {"decision/new": {"area": "shop", "proposal": {"chose": "missing"}}})
    findings = check(load(tmp_path))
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
def test_option_patch_obeys_entry_shape_and_identity(tmp_path, capsys, patch):
    patch_fixture(tmp_path, {"flow/worker": patch})
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(tmp_path), *claim]) == 3
        assert "R1 " in capsys.readouterr().out


def test_option_snapshot_recurses_with_sibling_creations(tmp_path, capsys):
    patch_fixture(
        tmp_path,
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
                        "defers": ["parameter/new"],
                    }
                ],
            },
        },
    )
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.endswith("ready\n")


def test_self_patching_option_terminates(tmp_path, capsys):
    patch_fixture(tmp_path, {"decision/no-follow-up": {"says": "Updated purpose."}})
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.endswith("ready\n")


def test_option_removing_unused_entry_is_clean(tmp_path, capsys):
    patch_fixture(tmp_path, {"parameter/deadline": None})
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(tmp_path), *claim]) == 0
        lines = capsys.readouterr().out.splitlines()
        projected = [line for line in lines if " | category: " in line and "#options/handle" in line]
        assert all(line.startswith("C7a ") and "pain/timeout-needed" in line for line in projected)


def test_unrelated_option_findings_do_not_leak_into_projection_readiness(tmp_path, capsys):
    patch_fixture(tmp_path, {"parameter/deadline": {"value": 4}})
    policy = {
        "id": "policy",
        "kind": "decision",
        "area": "shop",
        "options": [{"id": "keep", "defers": ["parameter/missing"]}],
        "answer": {"chose": "keep"},
    }
    any_yaml.replace((tmp_path / "decision/policy.yml"), policy)
    assert run(["check", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert output.count("target parameter/missing") == 1
    assert "#options/handle" not in output
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.endswith("ready\n")


def test_created_nested_option_is_diffed_against_parent_projection(tmp_path):
    patch_fixture(
        tmp_path,
        {
            "decision/policy": {
                "area": "shop",
                "options": [{"id": "adjust", "defers": ["parameter/missing"], "sets": {"parameter/deadline": {"value": 4}}}],
            }
        },
    )
    findings = [finding for finding in check(load(tmp_path)) if "target parameter/missing" in finding.text]
    assert len(findings) == 1
    assert findings[0].subject == "decision/no-follow-up#options/handle/decision/policy#options/adjust"


def test_option_does_not_inherit_unrelated_base_findings(tmp_path, capsys):
    patch_fixture(tmp_path, {"parameter/deadline": {"value": 4}})
    path = tmp_path / "decision/unrelated.yml"
    any_yaml.replace(path, {"id": "unrelated", "kind": "decision", "area": "shop", "uses": ["parameter/missing"]})
    assert run(["check", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert output.count("target parameter/missing") == 1
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.endswith("ready\n")


def test_unknown_sources_do_not_connect_unrelated_projection_findings(tmp_path, capsys):
    patch_fixture(tmp_path, {"term/one": {"area": "shop", "because": ["pain/work-needed"], "facts": {"x": {"source": "unknown"}}}})
    unrelated = {
        "id": "two",
        "kind": "term",
        "area": "shop",
        "facts": {"x": {"source": "unknown", "reads": ["term/missing#facts/x"]}},
    }
    (tmp_path / "term").mkdir(exist_ok=True)
    any_yaml.replace((tmp_path / "term/two.yml"), unrelated)
    assert run(["check", str(tmp_path)]) == 0
    assert "target term/missing#facts/x" in capsys.readouterr().out
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.endswith("ready\n")


@pytest.mark.parametrize("case", ["duplicate", "coverage"])
@pytest.mark.parametrize("nested", [False, True])
def test_option_runs_identity_and_call_checks(tmp_path, capsys, case, nested):
    if case == "duplicate":
        patches = {"parameter/worker": {"area": "shop", "value": 4}}
        diagnostic = "identity worker"
    else:
        launch = load_fixture(FIXTURES / "delegate-missing").entries["flow/launch"]
        launch.records("steps")[0].records("outcomes")[0].write("covers", ["flow/launch#outcomes/spawn/ack"])
        patches = {"flow/launch": {"steps": record_data(launch)["steps"]}}
        diagnostic = "not this call's completion"
    if nested:
        patches = {"decision/policy": {"area": "shop", "options": [{"id": "apply", "sets": patches}]}}
    patch_fixture(tmp_path, patches)
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(tmp_path), *claim]) == (3 if case == "duplicate" else int(bool(claim)))
        assert diagnostic in capsys.readouterr().out


def test_nested_option_does_not_inherit_its_parent_findings(tmp_path, capsys):
    patch_fixture(
        tmp_path,
        {
            "decision/policy": {
                "area": "shop",
                "uses": ["parameter/missing"],
                "options": [{"id": "adjust", "sets": {"parameter/deadline": {"value": 4}}}],
            }
        },
    )
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(tmp_path), *claim]) == int(bool(claim))
        output = capsys.readouterr().out
        assert output.count("target parameter/missing") == 1
        assert "#options/adjust/decision/policy target parameter/missing" not in output


def test_removal_checks_unchanged_decision_options(tmp_path, capsys):
    patch_fixture(tmp_path, {"parameter/deadline": None})
    policy = {
        "id": "policy",
        "kind": "decision",
        "area": "shop",
        "options": [{"id": "keep", "defers": ["parameter/deadline"]}],
        "answer": {"chose": "keep"},
    }
    any_yaml.replace((tmp_path / "decision/policy.yml"), policy)
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(tmp_path), *claim]) == int(bool(claim))
        assert "target parameter/deadline" in capsys.readouterr().out


def test_projected_answer_error_is_distinct_from_existing_proposal_error(tmp_path, capsys):
    patch_fixture(tmp_path, {"decision/policy": {"answer": {"chose": "bad"}}})
    policy = {
        "id": "policy",
        "kind": "decision",
        "area": "shop",
        "options": [{"id": "keep"}],
        "proposal": {"chose": "absent"},
    }
    any_yaml.replace((tmp_path / "decision/policy.yml"), policy)
    for claim in ([], ["--ready", "flow/launch"]):
        assert run(["check", str(tmp_path), *claim]) == int(bool(claim))
        assert "answer picks missing option bad" in capsys.readouterr().out


@pytest.mark.parametrize("field", ["proposal", "answer"])
@pytest.mark.parametrize("pick", ["missing", "flow/launch"])
def test_local_option_pick_never_connects_unrelated_readiness(tmp_path, capsys, field, pick):
    patch_fixture(tmp_path, {"parameter/deadline": {"value": 4}})
    policy = {
        "id": "policy",
        "kind": "decision",
        "area": "shop",
        "options": [{"id": "keep"}],
        field: {"chose": pick},
    }
    any_yaml.replace((tmp_path / "decision/policy.yml"), policy)
    assert run(["check", str(tmp_path)]) == 0
    assert f"{field} picks missing option {pick}" in capsys.readouterr().out
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 0
    assert capsys.readouterr().out.endswith("ready\n")


@pytest.mark.parametrize(
    ("patch", "path"),
    [
        ({"verify": [{"runner": "fixture", "inputs": ["parameter/missing"]}]}, "verify[0].inputs[0]"),
        ({"uses": ["parameter/missing", "parameter/missing"]}, "uses[1]"),
    ],
)
def test_projected_reference_errors_keep_distinct_field_paths(tmp_path, patch, path):
    patch_fixture(tmp_path, {"decision/policy": patch})
    policy = {
        "id": "policy",
        "kind": "decision",
        "area": "shop",
        "uses": ["parameter/missing"],
    }
    any_yaml.replace((tmp_path / "decision/policy.yml"), policy)
    findings = check(load(tmp_path))
    assert any(finding.field_path == path and finding.subject.startswith("decision/no-follow-up#options/handle/") for finding in findings)
    assert {finding.identity for finding in findings} == {replace(finding, text="Reworded diagnostic").identity for finding in findings}


def partially_superseded_shop(*, reverse=False, variant="same", identity="extra", owner="hold-policy"):
    """Reviewed long retains only its term creation; short introduces a changed long."""
    snapshot = load_fixture(FIXTURES / "pet-shop")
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
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    for flags in ([], ["--ready", "flow/launch"]):
        assert cli.run(["check", ".", *flags]) == 3
        output = capsys.readouterr().out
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
@pytest.mark.parametrize("answers", ["history", "inline"])
def test_independent_edits_keep_siblings_at_root_with_linear_steps(count, answers):
    """ogy-sr4b: Given independent edited choices, only their own changed children are nested."""
    snapshot = load_fixture(FIXTURES / "pet-shop")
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
        else:
            entry.write("answer", {"chose": "short"})
            patch_record(edit_options(entry)[1]).child(f"decision/{owner}").write("answer", {"chose": "long"})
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


def nested_answer_shop(depth, answers, *, self_select=False, create=False):
    snapshot = load_fixture(FIXTURES / "pet-shop")
    owner = "decision/hold-policy"
    effects: Value = {owner: {"answer": {"chose": "short"}}} if self_select else {"parameter/hold": {"value": 5}}
    if create:
        effects = {owner: {"answer": {"chose": "short"}}, "term/extra": {"area": "shop", "says": "Extra."}}
    choice: dict[str, Value] = {"id": "short", "sets": effects}
    for _ in range(depth - 1):
        choice = {"id": "short", "sets": {owner: {"options": [choice, {"id": "long"}]}}}
    entry = snapshot.entries[owner]
    entry.write("options", [choice, {"id": "long"}])
    if answers == "inline":
        entry.write("answer", {"chose": "short"})
    elif answers == "history":
        snapshot.answers = (EffectiveAnswer("reviewed", owner, Record(choice)),)
    return snapshot


@pytest.mark.parametrize("depth", [2, 4, 8, 10])
@pytest.mark.parametrize("answers", ["inline", "history"])
def test_selected_nested_choices_use_one_projection_per_effect(depth, answers):
    """ogy-sr4b: Astra A1: an inline or historical answer cannot duplicate a changed candidate's subtree."""
    snapshot = nested_answer_shop(depth, answers)
    observed = []

    def observe(current):
        observed.append(current)
        return []

    check_links(snapshot, observe, projection_options=projection_sources)
    assert len(observed) == 1 + 2 * depth
    assert sum(current.entries["parameter/hold"].value("value") == 5 for current in observed) == 2


@pytest.mark.parametrize("depth,self_select,exit_code", [(1, True, 0), (31, True, 0), (32, True, 0), (32, False, 0), (33, False, 3)])
def test_self_selecting_choice_keeps_the_projection_depth_boundary(monkeypatch, capsys, depth, self_select, exit_code):
    """ogy-sr4b: Astra B1: selecting an already applied choice consumes no additional depth."""
    snapshot = nested_answer_shop(depth, "none", self_select=self_select)
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    for flags in ([], ["--ready", "flow/launch"]):
        assert cli.run(["check", ".", *flags]) == exit_code
        assert ("option snapshot recursion limit exceeded" in capsys.readouterr().out) == (exit_code == 3)
    observed = []

    def observe(current):
        observed.append(current)
        return []

    check_links(snapshot, observe, projection_options=projection_sources)
    assert len(observed) == 1 + 2 * min(depth, 32)


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("label", [False, True])
def test_label_edit_does_not_replay_a_superseded_creation(monkeypatch, capsys, reverse, label):
    """ogy-sr4b: Sonnet C: a label edit cannot restore a superseded identity prescription."""
    snapshot = load_fixture(FIXTURES / "pet-shop")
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
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    for flags in ([], ["--ready", "flow/launch"]):
        assert cli.run(["check", ".", *flags]) == 0
        assert "R1 " not in capsys.readouterr().out


def test_restored_ancestor_choice_checks_intervening_identity_reservations(tmp_path, capsys):
    """ogy-sr4b: Round-2 A1: restoring old effects after undo must detect a reserved identity."""
    shutil.copytree(FIXTURES / "pet-shop", tmp_path, dirs_exist_ok=True)
    snapshot = load(tmp_path)
    owner = "decision/hold-policy"
    original: dict[str, Value] = {
        "id": "short",
        "sets": {
            "term/extra": {"area": "shop", "says": "Extra."},
            owner: {"options": [{"id": "short", "sets": {"parameter/hold": {"value": 4}}}, {"id": "long"}]},
            "decision/revert": {"answer": {"chose": "undo"}},
        },
    }
    restored = {**deepcopy(original), "label": "Restore the original choice."}
    snapshot.entries[owner].write("options", [original, {"id": "long"}])
    any_yaml.replace(tmp_path / "decision/hold-policy.yml", record_data(snapshot.entries[owner]))
    any_yaml.replace(
        tmp_path / "decision/revert.yml",
        {
            "kind": "decision",
            "id": "revert",
            "area": "shop",
            "says": "Undo the creation.",
            "because": ["pain/abandoned-reservations"],
            "options": [{"id": "undo", "sets": {"term/extra": None, owner: {"options": [restored, {"id": "long"}]}}}],
        },
    )
    for flags in ([], ["--ready", "flow/launch"]):
        assert cli.run(["check", str(tmp_path), *flags]) == 3
        output = capsys.readouterr().out
        assert "identity extra is already used or reserved" in output


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf")], ids=["nan", "positive-infinity", "negative-infinity"])
def test_nonfinite_inline_choice_is_projected_once(tmp_path, capsys, value):
    """ogy-sr4b: Round-2 A2: nonfinite effects are structurally reflexive and cannot branch forever."""
    shutil.copytree(FIXTURES / "pet-shop", tmp_path, dirs_exist_ok=True)
    entry = load(tmp_path).entries["decision/hold-policy"]
    entry.write("answer", {"chose": "short"})
    entry.write("options", [{"id": "short", "sets": {"parameter/hold": {"value": value}}}, {"id": "long"}])
    any_yaml.replace(tmp_path / "decision/hold-policy.yml", record_data(entry))
    snapshot = load(tmp_path)
    observed = []

    def observe(current):
        observed.append(current)
        return []

    path = tuple(OptionProjection(f"decision/prefix-{i}", Record({"id": "prefix"})) for i in range(24))
    findings = check_links(snapshot, observe, path, projection_options=projection_sources)
    assert not findings and len(observed) == 3
    assert cli.run(["check", str(tmp_path), "--ready", "flow/launch"]) == 1
    assert "C6a " in capsys.readouterr().out


@pytest.mark.parametrize("depth", [1, 32])
@pytest.mark.parametrize("answers", ["none", "inline", "history"])
def test_self_selecting_creation_is_not_replayed_as_its_own_prescription(monkeypatch, capsys, depth, answers):
    """ogy-sr4b: A newly selected creation is already projected, not a second write to an existing identity."""
    snapshot = nested_answer_shop(depth, answers, self_select=True, create=True)
    monkeypatch.setattr(cli, "load", lambda *a, **kw: snapshot)
    for flags in ([], ["--ready", "flow/launch"]):
        assert cli.run(["check", ".", *flags]) == 0
        assert "R1 " not in capsys.readouterr().out
