"""Option-produced snapshots obey plain entry checks (ogy-w4pr)."""

import shutil
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import any_yaml
import pytest
from tests.v3_records import edit_options

from ogy.v3.cli import check, run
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
    path.write_text(any_yaml.dump(record_data(decision)))


def test_readiness_checks_owning_area_references_without_other_members(tmp_path, capsys):
    patch_fixture(tmp_path, {})
    (tmp_path / "flow/unrelated.yml").write_text(any_yaml.dump({"id": "unrelated", "kind": "flow", "area": "shop"}))
    assert run(["check", str(tmp_path), "--ready", "flow/launch"]) == 0
    capsys.readouterr()
    area = load(tmp_path).entries["area/shop"]
    area.write("area", "missing")
    (tmp_path / "area/shop.yml").write_text(any_yaml.dump(record_data(area)))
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
    (tmp_path / "decision/policy.yml").write_text(any_yaml.dump(policy))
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
    (tmp_path / "decision/policy.yml").write_text(any_yaml.dump(policy))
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
    path.write_text(any_yaml.dump({"id": "unrelated", "kind": "decision", "area": "shop", "uses": ["parameter/missing"]}))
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
    (tmp_path / "term/two.yml").write_text(any_yaml.dump(unrelated))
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
        launch = load(FIXTURES / "delegate-missing").entries["flow/launch"]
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
    (tmp_path / "decision/policy.yml").write_text(any_yaml.dump(policy))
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
    (tmp_path / "decision/policy.yml").write_text(any_yaml.dump(policy))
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
    (tmp_path / "decision/policy.yml").write_text(any_yaml.dump(policy))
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
    (tmp_path / "decision/policy.yml").write_text(any_yaml.dump(policy))
    findings = check(load(tmp_path))
    assert any(finding.field_path == path and finding.subject.startswith("decision/no-follow-up#options/handle/") for finding in findings)
    assert {finding.identity for finding in findings} == {replace(finding, text="Reworded diagnostic").identity for finding in findings}
