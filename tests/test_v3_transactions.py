"""Atomic candidate previews and schema-typed fills (ogy-xjmg)."""

from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from shutil import copytree
from typing import cast
lazy from collections.abc import Iterator

import any_yaml
import pytest
from tests.v3_records import load_fixture

from ogy.v3.candidates import option_snapshot
from ogy.v3.cli import check, run
from ogy.v3.inspections import fingerprint
from ogy.v3.links import Finding
from ogy.v3.model import (
    COMMON,
    KINDS,
    REQUIRED,
    SHAPES,
    ApprovalClaim,
    EffectiveAnswer,
    Record,
    Supersession,
    Value,
    literal_data,
    parse_fields,
)
from ogy.v3.records import record_data
from ogy.v3.rules import Rule
from ogy.v3.snapshot import Context, Snapshot, base_path, load, read_entry
from ogy.v3.transactions import preview_batch
from ogy.v3.values import FillValue, Unresolved


@pytest.mark.parametrize("contract", [{}, {"runner": ""}, {"runner": " \t\n"}])
@pytest.mark.parametrize("surface", ["load", "projection", "preview"])
def test_blank_or_missing_contract_runner_is_r1(tmp_path, contract, surface):
    """ogy-ss29 D1: Runner declarations retain shape validation on every entry surface."""
    snapshot = load_fixture(Path("tests/fixtures/v3/pet-shop"))
    patch: dict[str, Value] = {"verify": [contract]}
    if surface == "load":
        path = tmp_path / "parameter/hold.yml"
        path.parent.mkdir()
        any_yaml.replace(path, {"kind": "parameter", "id": "hold", "area": "shop", **patch})
        snapshot = load(tmp_path)
        assert snapshot.errors and "verify[0].runner" in snapshot.errors[0].text
        findings = check(snapshot)
    elif surface == "projection":
        snapshot = option_snapshot(snapshot, Record({"sets": {"parameter/hold": patch}}))
        findings = check(snapshot)
    else:
        result = preview_batch(snapshot, [{"address": "parameter/hold", "patch": patch}])
        assert result.snapshot is None
        findings = result.findings
    assert any(f.check == "R1" and "verify[0].runner" in (f.field_path + f.text) for f in findings)


SHOP = Path("tests/fixtures/v3/pet-shop")
T1 = Path("evals/T1-capture/sol/entries")


def test_bad_shop_member_rejects_whole_preview_without_changing_store(tmp_path, capsys):
    """Given a shop, when a middle member is invalid, no candidate or file changes."""
    copytree(SHOP, tmp_path / "entries")
    root = tmp_path / "entries"
    before = {path: path.read_bytes() for path in root.rglob("*.yml")}
    snapshot = load(root)
    original = deepcopy(snapshot)
    batch: list[Value] = [
        {"address": "parameter/hold", "patch": {"value": 3}},
        {"address": "flow/launch", "patch": {"steps": False}},
        {"address": "pain/new", "create": {"area": "shop"}},
    ]
    original_batch = deepcopy(batch)
    result = preview_batch(snapshot, batch)
    assert result.snapshot is None
    assert snapshot == original
    assert batch == original_batch
    assert result.findings and all(f.check == "R1" and f.responsible_party == "agent" for f in result.findings)
    assert result.findings[0].field_path == "steps"
    batch_file = tmp_path / "batch.yml"
    any_yaml.replace(batch_file, batch)
    assert run(["put", str(root), "--preview", "--file", str(batch_file)]) == 3
    assert "responsible: agent" in capsys.readouterr().out
    assert {path: path.read_bytes() for path in root.rglob("*.yml")} == before


def test_incomplete_t1_is_saveable_and_keeps_its_obligations():
    """Given T1's partial launch, preview accepts holes and preserves the full check."""
    snapshot = load_fixture(T1)
    result = preview_batch(snapshot, [{"address": "flow/launch", "patch": {"because": "unknown"}}])
    assert result.snapshot is not None
    assert not [f for f in result.findings if f.check == "R1"]
    assert sum(f.check in {"C5d", "C5f"} for f in result.findings) == 14
    assert any(f.check == "C4a" and f.subject == "flow/launch" for f in result.findings)
    assert sum(f.check.startswith(("C4", "C6")) for f in check(snapshot)) == 32


@pytest.mark.parametrize(
    "batch",
    [
        [{"address": "pain/new", "create": {"area": "shop"}}] * 2,
        [{"address": "parameter/hold", "create": {"area": "shop"}}],
        [{"address": "pain/HOLD", "create": {"area": "shop"}}],
        [{"address": "pain/Straße", "create": {"area": "shop"}}, {"address": "term/STRASSE", "create": {"area": "shop"}}],
        [{"address": "pain/café", "create": {"area": "shop"}}, {"address": "term/cafe\u0301", "create": {"area": "shop"}}],
        [{"address": "flow/launch", "patch": {"id": "other"}}],
        [{"address": "flow/launch", "patch": {"id": {"fill": "name"}}}],
        [{"address": "flow/launch", "patch": {"kind": {"fill": "name"}}}],
        [{"address": "flow/launch", "patch": {"area": {"fill": "name"}}}],
        [{"address": "flow/launch", "patch": {"steps": [{"id": "x", "waits": 1}]}}],
        [{"address": "pain/new", "create": {"area": "shop"}, "patch": {}}],
        [{"address": "flow/absent", "patch": {"says": "Missing"}}],
        [{"address": "decision/hold-policy", "patch": {"options": [{"id": "bad", "sets": {"nonsense/id": {}}}]}}],
        [True],
        {"address": "flow/launch", "patch": {}},
    ],
)
def test_reserved_identity_and_malformed_batch_are_agent_repairs(batch):
    snapshot = load_fixture(SHOP)
    before = deepcopy(snapshot)
    result = preview_batch(snapshot, batch)
    assert result.snapshot is None
    assert result.findings and all(f.check == "R1" and f.responsible_party == "agent" for f in result.findings)
    assert snapshot == before


def test_creates_resolve_against_whole_batch_and_are_detached():
    snapshot = Snapshot()
    batch: list[Value] = [
        {"address": "flow/start", "create": {"area": "shop", "because": ["pain/late"]}},
        {"address": "pain/late", "create": {"area": "shop"}},
        {"address": "area/shop", "create": {"area": "shop"}},
    ]
    before = deepcopy(batch)
    result = preview_batch(snapshot, batch)
    assert result.snapshot is not None
    assert not [f for f in result.findings if f.check in {"R1", "C1"}]
    result.snapshot.entries["flow/start"].write("because", [])
    assert batch == before
    assert not snapshot.entries


@pytest.mark.parametrize("value", [3, "unknown", {"fill": "duration"}])
def test_patch_fill_values_inherit_schema_and_remain_holes(value: Value):
    snapshot = load_fixture(SHOP)
    patch: dict[str, Value] = {"options": [{"id": "specify", "sets": {"parameter/hold": {"value": value}}}]}
    result = preview_batch(snapshot, [{"address": "decision/hold-policy", "patch": patch}])
    assert result.snapshot is not None
    assert [literal_data(record_data(option)) for option in result.snapshot.entries["decision/hold-policy"].options()] == patch["options"]
    if value != 3:
        assert any(f.check == "C6a" for f in result.findings)


@pytest.mark.parametrize("supplied,accepted", [(False, True), (1, False), ("yes", False), (None, False), ({"fill": "later"}, True)])
def test_bound_fill_uses_schema_instead_of_current_value(supplied: Value, accepted):
    patch: dict[str, Value] = {
        "options": [{"id": "specify", "sets": {"term/animal": {"states": {"available": {"initial": {"fill": "flag"}}}}}}]
    }
    batch: list[Value] = [{"address": "decision/hold-policy", "patch": patch, "fills": {"flag": supplied}}]
    result = preview_batch(load_fixture(SHOP), batch)
    assert (result.snapshot is not None) is accepted
    if not accepted:
        assert result.findings[0].check == "R1"
        assert "initial" in result.findings[0].field_path


def test_unresolved_reference_is_saveable_and_reported():
    result = preview_batch(load_fixture(SHOP), [{"address": "flow/launch", "patch": {"because": ["pain/not-found"]}}])
    assert result.snapshot is not None
    assert any(f.check == "C1" and "pain/not-found" in f.addresses for f in result.findings)


def test_reserved_removed_identity_cannot_be_recreated_under_another_kind():
    snapshot = load_fixture(SHOP)
    snapshot.reserved_ids = frozenset({"Former"})
    result = preview_batch(snapshot, [{"address": "pain/former", "create": {"area": "shop"}}])
    assert result.snapshot is None
    assert result.findings[0].field_path == "id"


def test_imported_whole_sets_fill_remains_saveable(tmp_path):
    copytree(SHOP, tmp_path, dirs_exist_ok=True)
    path = tmp_path / "decision/hold-policy.yml"
    entry = load(tmp_path).entries["decision/hold-policy"]
    entry.write("options", [{"id": "specify", "sets": {"fill": "changes"}}])
    any_yaml.replace(path, literal_data(record_data(entry)))
    snapshot = load(tmp_path)
    assert not snapshot.errors
    result = preview_batch(snapshot, [])
    assert result.snapshot is not None
    assert not [f for f in result.findings if f.check == "C8a" and f.subject == "decision/hold-policy"]


@pytest.mark.parametrize("anonymous", [False, True])
@pytest.mark.parametrize("effect", ["value", "nested", "whole"])
def test_unbound_option_effect_previews_and_reloads_through_cli(tmp_path, capsys, anonymous, effect):
    """Approved fill boundary: unresolved option effects remain holes in complete, reloadable candidate output."""
    marker: Value = {"fill": "days"}
    effects: Value = {"parameter/hold": {"value": marker}}
    if effect == "nested":
        effects = {"parameter/hold": {"verify": [{"runner": marker}]}}
    elif effect == "whole":
        effects = marker
    option: dict[str, Value] = {"label": "Specify the value", "sets": effects}
    if not anonymous:
        option["id"] = "specify"
    batch: list[Value] = [
        {"address": "area/work", "create": {"area": "work"}},
        {"address": "parameter/hold", "create": {"area": "work", "value": 5, "unit": "days", "because": "unknown"}},
        {"address": "decision/policy", "create": {"area": "work", "because": "unknown", "options": [option]}},
    ]
    result = preview_batch(Snapshot(), batch)
    assert result.snapshot is not None
    assert not [f for f in result.findings if f.check == "R1"]
    if effect == "value":
        assert any(f.check == "C6a" and "#options/" in f.subject for f in result.findings)
    path = tmp_path / "batch.yml"
    any_yaml.replace(path, batch)
    assert run(["put", str(tmp_path / "entries"), "--preview", "--file", str(path)]) == 0
    rendered = any_yaml.load_plain(capsys.readouterr().out.split("# candidate\n")[1])
    assert isinstance(rendered, dict) and isinstance(rendered["entries"], dict)
    for address, data in rendered["entries"].items():
        emitted = read_entry(cast("Value", data), Path(address + ".yml"), Path())
        assert emitted == result.snapshot.entries[address]
    saved = literal_data(record_data(result.snapshot.entries["decision/policy"].options()[0]))
    assert isinstance(saved, dict) and saved["sets"] == effects


def test_schema_allows_parameter_type_change_and_typed_values_stay_distinct():
    snapshot = load_fixture(SHOP)
    snapshot.entries["parameter/hold"].write_fields(value=True)
    result = preview_batch(snapshot, [{"address": "parameter/hold", "patch": {"value": 1}}])
    assert result.snapshot is not None
    assert type(result.snapshot.entries["parameter/hold"].value("value")) is int
    assert snapshot.entries["parameter/hold"].value("value") is True


@pytest.mark.parametrize("value", [{"fill": ""}, {"fill": 3}, {"fill": "flag", "extra": True}])
def test_malformed_fill_marker_is_refused(value: Value):
    patch: dict[str, Value] = {"options": [{"id": "specify", "sets": {"parameter/hold": {"value": value}}}]}
    result = preview_batch(load_fixture(SHOP), [{"address": "decision/hold-policy", "patch": patch}])
    assert result.snapshot is None
    assert result.findings[0].check == "R1"


def test_put_success_preserves_incomplete_flow_and_writes_nothing(tmp_path, capsys):
    root = tmp_path / "entries"
    copytree(T1, root)
    before = {path: path.read_bytes() for path in root.rglob("*.yml")}
    path = tmp_path / "batch.yml"
    any_yaml.replace(path, [{"address": "flow/launch", "patch": {}}])
    assert run(["put", str(root), "--preview", "--file", str(path)]) == 0
    output = capsys.readouterr().out
    assert "preview valid; no files saved" in output
    assert "C5d flow/launch#steps/spawn" in output
    assert {file: file.read_bytes() for file in root.rglob("*.yml")} == before


def test_rejected_option_effect_rejects_entire_batch():
    batch: list[Value] = [
        {"address": "parameter/hold", "patch": {"value": 3}},
        {"address": "decision/hold-policy", "patch": {"options": [{"id": "bad", "sets": {"parameter/hold": {"area": None}}}]}},
    ]
    snapshot = load_fixture(SHOP)
    before = deepcopy(snapshot)
    result = preview_batch(snapshot, batch)
    assert result.snapshot is None
    assert any(f.check == "R1" and "#options/bad/" in f.subject for f in result.findings)
    assert snapshot == before


def test_all_r1_findings_are_agent_repairs_even_in_answer_fields():
    finding = Finding(Rule.ENTRY_SHAPE, "decision/policy", "Invalid pick type", field_path="answer.chose", snapshot=Context())
    assert finding.responsible_party == "agent"
    assert not finding.next_action.startswith("ask:")


def test_put_help_and_exact_flags_change_nothing(tmp_path, capsys):
    for flags, code in [(["--help"], 0), (["--preview", "--fil", "missing"], 2), ([], 2)]:
        with pytest.raises(SystemExit) as error:
            run(["put", str(tmp_path), *flags])
        assert error.value.code == code
        capsys.readouterr()
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("target", ["pain/former", "pain/HOLD", "pain/STRASSE", "pain/café"])
def test_projected_creates_obey_direct_identity_reservations(target):
    snapshot = load_fixture(SHOP)
    snapshot.reserved_ids = frozenset({"Former", "Straße", "cafe\u0301"})
    direct = preview_batch(snapshot, [{"address": target, "create": {"area": "shop"}}])
    projected = preview_batch(
        snapshot,
        [{"address": "decision/hold-policy", "patch": {"options": [{"id": "new", "sets": {target: {"area": "shop"}}}]}}],
    )
    for result in (direct, projected):
        assert result.snapshot is None
        assert any(f.check == "R1" and f.field_path == "id" for f in result.findings)


@pytest.mark.parametrize("restriction", ["reservation", "collision"])
@pytest.mark.parametrize("state", ["superseded", "effective", "unanswered"])
def test_projected_identity_checks_follow_effective_prescriptions(restriction, state):
    """ogy-xjmg: Superseded creates pass; effective and unanswered reserved/colliding creates fail R1."""
    snapshot = load_fixture(SHOP)
    if restriction == "reservation":
        snapshot.reserved_ids = frozenset({"former"})
    else:
        snapshot.add(Record({"kind": "term", "id": "FORMER", "area": "shop"}))
    options = [
        Record({"id": "a", "sets": {"pain/former": {"area": "shop"}}}),
        Record({"id": "b", "sets": {"pain/former": None}}),
    ]
    snapshot.add(Record({"kind": "decision", "id": "reuse", "area": "shop", "options": [record_data(option) for option in options]}))
    if state != "unanswered":
        snapshot.answers = (
            EffectiveAnswer("a", "decision/reuse", options[0]),
            EffectiveAnswer(
                "b",
                "decision/reuse",
                options[1],
                (Supersession("a", "pain/former", ((),)),) if state == "superseded" else (),
            ),
        )
    result = preview_batch(snapshot, [])
    assert (result.snapshot is not None) == (state == "superseded")
    repairs = [f for f in result.findings if f.check == "R1"]
    if state == "superseded":
        assert not repairs
    else:
        assert any(f.field_path == "id" and "#options/a/" in f.subject for f in repairs)


@pytest.mark.parametrize(
    "area,accepted",
    [("shop", True), ("unknown", False), ({"fill": "place"}, False), (False, False), ("", False), (None, False), ("two/areas", False)],
)
def test_loader_and_preview_share_area_schema(tmp_path, area: Value, accepted):
    data: dict[str, Value] = {"kind": "pain", "id": "new", "area": area}
    (tmp_path / "pain").mkdir()
    any_yaml.replace((tmp_path / "pain/new.yml"), data)
    loaded = load(tmp_path)
    preview = preview_batch(Snapshot(), [{"address": "pain/new", "create": {"area": area}}])
    assert (not loaded.errors) is accepted
    assert (preview.snapshot is not None) is accepted
    if accepted:
        assert preview.snapshot is not None
        assert loaded.entries["pain/new"] == preview.snapshot.entries["pain/new"]


@pytest.mark.parametrize(
    "address,patch",
    [
        ("decision/hold-policy", {"proposal": {"fill": "x"}}),
        ("flow/launch", {"steps": [{"id": "start", "outcomes": [{"id": "done", "to": {"fill": "x"}}]}]}),
    ],
)
@pytest.mark.parametrize("surface", ["preview", "check"])
def test_unbound_record_fills_are_r1(address, patch, surface):
    """ogy-ul5v: Direct markers outside option effects refuse in preview and check."""
    snapshot = load_fixture(SHOP)
    if surface == "preview":
        result = preview_batch(snapshot, [{"address": address, "patch": patch}])
        assert result.snapshot is None and not result.can_save
        findings = result.findings
    else:
        parsed = Record(parse_fields(patch, address.partition("/")[0], patch=True))
        snapshot.entries[address] = snapshot.entries[address].patched(parsed)
        findings = check(snapshot)
    assert any(f.check == "R1" for f in findings)


@pytest.mark.parametrize("labelled", [False, True])
@pytest.mark.parametrize("projected", [False, True])
def test_inspected_restored_ancestor_refuses_the_reload_identity_error(tmp_path, labelled, projected):
    """ogy-ul5v: Given an undo restoring short, preview must retain the check's retired identity."""
    snapshot = load_fixture(SHOP)
    owner = "decision/hold-policy"
    baseline = snapshot.entries.pop(owner)
    original: dict[str, Value] = {
        "id": "short",
        "sets": {
            "term/extra": {"area": "shop", "says": "Extra."},
            owner: {"options": [{"id": "short", "sets": {"parameter/hold": {"value": 4}}}, {"id": "long"}]},
            "decision/revert": {"answer": {"chose": "undo"}},
        },
    }
    restored = {**deepcopy(original), **({"label": "Restore the original choice."} if labelled else {})}
    patch: dict[str, Value] = {**record_data(baseline), "options": [original, {"id": "long"}]}
    patch.pop("kind")
    patch.pop("id")
    revert: dict[str, Value] = {
        "area": "shop",
        "says": "Undo the creation.",
        "because": ["pain/abandoned-reservations"],
        "options": [{"id": "undo", "sets": {"term/extra": None, owner: {"options": [restored, {"id": "long"}]}}}],
    }
    batch: Value = {
        "members": [{"address": "decision/revert", "create": revert}, {"address": owner, "create": patch}],
        "inspection": {
            "absent": [owner, "decision/revert"],
        },
    }
    if projected:
        pending = Record({"kind": "decision", "id": "revert", **revert, "answer": {"chose": "undo"}})
        snapshot = replace(snapshot, entries={**snapshot.entries, "decision/revert": pending}, answers=())
        snapshot = option_snapshot(snapshot, Record({"sets": {"decision/revert": {"answer": None}}}))
        batch = {
            "members": [{"address": "decision/revert", "patch": revert}, {"address": owner, "create": patch}],
            "inspection": {
                "targets": [{"address": "decision/revert", "seen": fingerprint(record_data(snapshot.entries["decision/revert"]))}],
                "absent": [owner],
            },
        }
    entries = {
        **snapshot.entries,
        owner: baseline.patched(Record(patch)),
        "decision/revert": Record({"kind": "decision", "id": "revert", **revert}),
    }
    for address, entry in entries.items():
        any_yaml.replace(tmp_path / f"{address}.yml", literal_data(record_data(entry)))
    reloaded = check(load(tmp_path))
    assert any(f.check == "R1" and "identity extra" in f.text for f in reloaded)
    result = preview_batch(snapshot, batch)
    assert not result.can_save and result.snapshot is None
    assert any(f.check == "R1" and "identity extra" in f.text for f in result.findings)


def field_patches(shape: str, marker: Value) -> Iterator[dict[str, Value]]:
    fields = {**COMMON, **SHAPES[shape]} if shape in KINDS else SHAPES[shape]
    defaults: dict[str, Value] = {
        "id": "probe",
        "kind": "start" if shape == "Entry" else "handling",
        "runner": "adapter",
        "chose": "one",
        "call": "flow/probe#steps/probe",
        "reviewed": {"id": "probe"},
        "obligations": [],
        "result": "failure",
        "targets": ["decision/probe"],
    }
    base = {name: defaults[name] for name in REQUIRED.get(shape, ())}
    for key, form in fields.items():
        yield {**base, key: marker}
        nested = form.split(":", 1)[1] if form.startswith(("list:", "map:")) else form
        if nested not in SHAPES:
            continue
        for patch in field_patches(nested, marker):
            if form.startswith("list:"):
                yield {**base, key: [patch]}
            elif form.startswith("map:"):
                yield {**base, key: {"probe": patch}}
            else:
                yield {**base, key: patch}


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("marker", [{"fill": "x"}, "unknown"])
def test_every_patch_field_with_a_hole_returns_preview_or_r1(kind, marker: Value):
    for patch in field_patches(kind, marker):
        snapshot = preview_batch(Snapshot(), [{"address": f"{kind}/probe", "create": {"area": "shop"}}]).snapshot
        assert snapshot is not None
        result = preview_batch(snapshot, [{"address": f"{kind}/probe", "patch": patch}])
        # ogy-ul5v: Refusing R1 must not suppress other applicable diagnostics.
        assert result.snapshot is not None or any(f.check == "R1" for f in result.findings), patch


@pytest.mark.parametrize("layout", ["entries", "direct"])
def test_inspected_save_checks_reconstructible_history_but_detached_preview_keeps_supersession(tmp_path, capsys, layout):
    """ogy-ul5v A1: Supplied supersession cannot conceal a collision from the storage reader."""
    options = [Record({"id": "a", "sets": {"pain/former": {"area": "work"}}}), Record({"id": "b", "sets": {"pain/former": None}})]
    source = Snapshot(
        entries={
            "decision/reuse": Record(
                {"kind": "decision", "id": "reuse", "area": "work", "options": [record_data(option) for option in options]}
            )
        },
        answers=(
            EffectiveAnswer("a", "decision/reuse", options[0]),
            EffectiveAnswer("b", "decision/reuse", options[1], (Supersession("a", "pain/former", ((),)),)),
        ),
    )
    assert not [f for f in check(source) if f.check == "R1"]
    members: list[Value] = [{"address": "term/FORMER", "create": {"area": "work"}}]
    detached = preview_batch(source, members)
    assert detached.snapshot is not None and not detached.can_save
    assert not [f for f in detached.findings if f.check == "R1"]
    root = tmp_path / layout
    for address, entry in detached.snapshot.entries.items():
        any_yaml.replace(root / f"{address}.yml", literal_data(record_data(entry)))
    assert any(f.check == "R1" and "identity former" in f.text for f in check(load(root)))
    assert run(["check", str(root)]) == 3
    assert "identity former" in capsys.readouterr().out
    inspected = preview_batch(source, {"members": members, "inspection": {"absent": ["term/FORMER"]}})
    assert not inspected.can_save and inspected.snapshot is None
    assert any(f.check == "R1" and "identity former" in f.text for f in inspected.findings)
    assert source.answers is not None and len(source.answers) == 2


@pytest.mark.parametrize("surface", ["api", "cli"])
def test_direct_fill_retains_independent_reference_finding_on_same_entry(tmp_path, capsys, surface):
    """ogy-ul5v B1: A direct does fill and dangling who require both R1 and C1."""
    batch: Value = {
        "members": [
            {"address": "flow/f", "create": {"area": "work", "steps": [{"id": "start", "who": "actor/missing", "does": {"fill": "job"}}]}}
        ],
        "inspection": {"absent": ["flow/f"]},
    }
    if surface == "api":
        result = preview_batch(Snapshot(), batch)
        assert result.snapshot is None
        assert any(f.check == "R1" and "does" in f.field_path for f in result.findings)
        assert any(f.check == "C1" and "actor/missing" in f.addresses for f in result.findings)
    else:
        root = tmp_path / "entries"
        root.mkdir()
        path = tmp_path / "batch.yml"
        any_yaml.replace(path, batch)
        assert run(["put", str(root), "--preview", "--file", str(path)]) == 3
        output = capsys.readouterr().out
        assert "R1 " in output and "C1 " in output and "target actor/missing" in output


@pytest.mark.parametrize("field", ["value", "label", "answer"])
def test_history_refusal_includes_direct_fill_integrity_repair(field):
    """ogy-ul5v B2: Approved values, reviewed labels and chosen options require R3 plus R1."""
    option: dict[str, Value] = {"id": "five", "label": "Use five.", "sets": {"parameter/p": {"value": 5}}}
    source = Snapshot(
        entries={
            "parameter/p": Record({"kind": "parameter", "id": "p", "area": "work", "value": 5, "unit": "days"}),
            "decision/policy": Record(
                {"kind": "decision", "id": "policy", "area": "work", "options": [option], "answer": {"chose": "five"}}
            ),
        }
    )
    address = "parameter/p" if field == "value" else "decision/policy"
    marker: Value = {"fill": "amount"}
    patch: Value = {"value": marker}
    if field == "label":
        patch = {"options": [{**option, "label": marker}]}
    elif field == "answer":
        patch = {"answer": {"chose": marker}}
    result = preview_batch(
        source,
        {
            "members": [{"address": address, "patch": patch}],
            "inspection": {"targets": [{"address": address, "seen": fingerprint(record_data(source.entries[address]))}]},
        },
    )
    assert result.snapshot is None and any(f.check == "R3" for f in result.findings)
    assert any(f.check == "R1" and f.responsible_party == "agent" for f in result.findings)


@pytest.mark.parametrize("field", ["value", "verify"])
def test_standalone_option_projection_keeps_permitted_fill_holes(field):
    """ogy-ul5v B3: Checking a hypothetical root admits the same fills as recursive checking."""
    effect: Value = {"value": {"fill": "amount"}} if field == "value" else {"verify": [{"runner": {"fill": "adapter"}}]}
    option = Record(parse_fields({"id": "specify", "sets": {"parameter/p": effect}}, "Option"))
    source = Snapshot(
        entries={
            "parameter/p": Record({"kind": "parameter", "id": "p", "area": "work", "value": 5, "unit": "days"}),
            "decision/policy": Record({"kind": "decision", "id": "policy", "area": "work", "options": [record_data(option)]}),
        }
    )
    traversed = check(source)
    hypothetical = option_snapshot(source, option)
    projected = check(hypothetical)
    assert not [f for f in traversed if f.check == "R1"]
    assert not [f for f in projected if f.check == "R1"]
    if field == "value":
        assert any(f.check == "C6a" for f in traversed) and any(f.check == "C6a" for f in projected)
    storing = preview_batch(hypothetical, {"members": [], "inspection": {}})
    assert storing.snapshot is None and any(f.check == "R1" for f in storing.findings)


@pytest.mark.parametrize("surface", ["check", "detached", "inspected"])
def test_unknown_typed_prose_is_not_erased_by_stored_validation(surface):
    """ogy-ul5v C1: An invalid typed sentinel stays invalid, even beside an unrelated creation."""
    source = Snapshot(entries={"term/t": Record({"kind": "term", "id": "t", "area": "work", "says": Unresolved.UNKNOWN})})
    if surface == "check":
        findings = check(source)
    else:
        members: list[Value] = [{"address": "term/other", "create": {"area": "work", "says": "Other."}}]
        batch: Value = {"members": members, "inspection": {"absent": ["term/other"]}} if surface == "inspected" else members
        result = preview_batch(source, batch)
        assert result.snapshot is None and not result.can_save
        findings = result.findings
    assert any(f.check == "R1" and f.subject == "term/t" and "says" in f.field_path for f in findings)
    assert source.entries["term/t"].value("says") is Unresolved.UNKNOWN


@pytest.mark.parametrize("missing", [True, False])
@pytest.mark.parametrize("surface", ["api", "cli"])
def test_storage_gate_preserves_candidate_approval_diagnostics(tmp_path, monkeypatch, capsys, missing, surface):
    """ogy-ul5v round 3 A1: Storage must neither grant missing approval nor revoke supplied approval."""
    option = Record({"id": "five", "sets": {"parameter/p": {"value": 5}}})
    source = Snapshot(
        entries={
            "parameter/p": Record({"kind": "parameter", "id": "p", "area": "work", "value": 5, "unit": "days"}),
            "decision/policy": Record(
                {
                    "kind": "decision",
                    "id": "policy",
                    "area": "work",
                    "options": [record_data(option)],
                    **({"answer": {"chose": "five"}} if missing else {}),
                }
            ),
        },
        answers=() if missing else (EffectiveAnswer("reviewed", "decision/policy", option),),
        approval_claims=(ApprovalClaim("parameter/p", (("value",),)),),
    )
    assert any(f.check == "C10a" for f in check(source)) is missing
    members: list[Value] = [{"address": "term/new", "create": {"area": "work"}}]
    detached = preview_batch(source, members)
    assert detached.snapshot is not None
    assert any(f.check == "C10a" for f in detached.findings) is missing
    batch: Value = {"members": members, "inspection": {"absent": ["term/new"]}}
    if surface == "api":
        result = preview_batch(source, batch)
        assert result.can_save and result.snapshot is not None
        assert result.snapshot.answers == source.answers
        assert any(f.check == "C10a" for f in result.findings) is missing
        assert {f.identity for f in result.findings if f.check != "R1"} == {f.identity for f in check(result.snapshot) if f.check != "R1"}
    else:
        monkeypatch.setattr("ogy.v3.storage.load", lambda *args, **kwargs: source)
        path = tmp_path / "batch.yml"
        any_yaml.replace(path, batch)
        assert run(["put", str(tmp_path / "entries"), "--preview", "--file", str(path)]) == 0
        assert ("C10a " in capsys.readouterr().out) is missing


@pytest.mark.parametrize("layout", ["entries", "direct"])
def test_storage_gate_retains_candidate_integrity_findings(tmp_path, layout):
    """ogy-ul5v round 3 B1: A clean reload cannot conceal the supplied history's invalid replay."""
    option = Record({"id": "opt", "sets": {"term/extra": {"area": "work"}}})
    source = Snapshot(
        entries={"decision/d": Record({"kind": "decision", "id": "d", "area": "work", "options": [{"id": "opt"}]})},
        answers=(EffectiveAnswer("reviewed", "decision/d", option),),
    )
    assert not [f for f in check(source) if f.check == "R1"]
    members: list[Value] = [{"address": "term/new", "create": {"area": "work"}}]
    detached = preview_batch(source, members)
    assert detached.snapshot is None and any(f.check == "R1" for f in detached.findings)
    result = preview_batch(source, {"members": members, "inspection": {"absent": ["term/new"]}})
    if result.snapshot is not None:
        root = tmp_path / layout
        for address, entry in result.snapshot.entries.items():
            any_yaml.replace(root / f"{address}.yml", literal_data(record_data(entry)))
        assert not [f for f in check(load(root)) if f.check == "R1"]
        assert any(f.check == "R1" for f in check(result.snapshot))
    assert not result.can_save and result.snapshot is None
    assert any(f.check == "R1" and "area cannot be written through sets" in f.text for f in result.findings)


@pytest.mark.parametrize(
    "context,message",
    [(Context(format="other"), "unsupported format"), (Context(constitution="work"), "constitution must name an area/id")],
)
@pytest.mark.parametrize("layout", ["entries", "direct"])
def test_preview_uses_reader_context_validation(tmp_path, capsys, context, message, layout):
    """ogy-ul5v round 3 C1: An API context refused by the reader must refuse preview with that same rule."""
    source = Snapshot(context=context)
    root = tmp_path / layout
    any_yaml.replace(base_path(root), {"format": context.format, "constitution": context.constitution})
    any_yaml.replace(root / "term/new.yml", {"kind": "term", "id": "new", "area": "work"})
    reloaded = load(root)
    assert reloaded.errors and message in reloaded.errors[0].text
    assert run(["check", str(root)]) == 3
    assert message in capsys.readouterr().out
    result = preview_batch(
        source, {"members": [{"address": "term/new", "create": {"area": "work"}}], "inspection": {"absent": ["term/new"]}}
    )
    assert not result.can_save and result.snapshot is None
    assert any(f.check == "R1" and message in f.text for f in result.findings)
    assert source.context == context and not source.errors


@pytest.mark.parametrize("operation", ["create", "patch"])
@pytest.mark.parametrize("nested", [False, True])
def test_batch_members_preserve_typed_unknown_prose_until_validation(operation, nested):
    """ogy-ul5v round 3 C2: Neither entry prose nor nested prose may turn a typed unknown into text."""
    address = "flow/f" if nested else "term/t"
    content: dict[str, Value] = {"steps": [{"id": "start", "does": "Known."}]} if nested else {"says": "Known."}
    before = Record({"kind": "flow" if nested else "term", "id": "f" if nested else "t", "area": "work", **content})
    source = Snapshot(entries={address: before} if operation == "patch" else {})
    for value in ("unknown", Unresolved.UNKNOWN):
        patch: dict[str, Value] = {"steps": [{"id": "start", "does": value}]} if nested else {"says": value}
        if operation == "create":
            patch["area"] = "work"
        inspection: dict[str, Value] = (
            {"absent": [address]}
            if operation == "create"
            else {"targets": [{"address": address, "seen": fingerprint(record_data(before))}]}
        )
        result = preview_batch(source, {"members": [{"address": address, operation: patch}], "inspection": inspection})
        if value == "unknown":
            assert result.can_save and result.snapshot is not None
            entry = result.snapshot.entries[address]
            assert (entry.records("steps")[0].value("does") if nested else entry.value("says")) == "unknown"
        else:
            assert not result.can_save and result.snapshot is None
            assert any(f.check == "R1" and "expected text" in f.text for f in result.findings)


@pytest.mark.parametrize("supplied", [False, True])
def test_typed_and_literal_fill_markers_keep_the_same_binding_and_anonymous_identity(supplied):
    """ogy-ul5v round 3: Preserving typed unknowns must keep existing marker normalization."""
    source = Snapshot(entries={"parameter/p": Record({"kind": "parameter", "id": "p", "area": "work", "value": 5, "unit": "days"})})
    markers: tuple[Value, ...] = ({"fill": "amount"}, FillValue("amount"))
    results = [
        preview_batch(
            source,
            [
                {
                    "address": "decision/d",
                    "create": {"area": "work", "options": [{"sets": {"parameter/p": {"value": marker}}}]},
                    **({"fills": {"amount": 9}} if supplied else {}),
                }
            ],
        )
        for marker in markers
    ]
    for result in results:
        assert result.snapshot is not None and not [f for f in result.findings if f.check == "R1"]
    assert results[0].members == results[1].members
    assert results[0].snapshot == results[1].snapshot


def test_batch_typed_unknown_semantic_field_remains_a_hole():
    """ogy-ul5v round 3: Typed unknowns remain valid where the schema admits them."""
    result = preview_batch(Snapshot(), [{"address": "term/t", "create": {"area": "work", "because": Unresolved.UNKNOWN}}])
    assert result.snapshot is not None and result.snapshot.entries["term/t"].value("because") is Unresolved.UNKNOWN
    assert not [f for f in result.findings if f.check == "R1"]


@pytest.mark.parametrize("name", ["", "bad name"])
def test_typed_and_literal_binding_markers_share_name_validation(name):
    """ogy-ul5v round 3: Typed markers must not bypass the existing authored-name grammar."""
    markers: tuple[Value, ...] = ({"fill": name}, FillValue(name))
    for marker in markers:
        result = preview_batch(Snapshot(), [{"address": "term/t", "create": {"area": "work", "says": marker}, "fills": {name: "Known."}}])
        assert result.snapshot is None and any(f.check == "R1" for f in result.findings)
