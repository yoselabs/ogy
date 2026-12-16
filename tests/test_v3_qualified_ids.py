"""Qualified inheritance includes positional containers and embedded identified records."""

from copy import deepcopy
from shutil import copytree
from typing import cast

import any_yaml
import pytest
from tests.v3_protection import DECISION

from ogy.v3 import qualified_ids
from ogy.v3.candidates import option_snapshot
from ogy.v3.checks import check
from ogy.v3.cli import run
from ogy.v3.inspections import fingerprint
from ogy.v3.model import Record, literal_data, parse_fields
from ogy.v3.records import record_data
from ogy.v3.snapshot import Snapshot, load
from ogy.v3.storage import read_baseline
from ogy.v3.transactions import preview_batch
from ogy.v3.values import FillValue, Value
from ogy.v3.writer import save_batch


def acceptance_edit(root, case):
    source = load(root)
    options = [record_data(option) for option in source.entries[DECISION].options()]
    records: list[dict[str, Value]] = []
    for identity in ("reserve", "wait"):
        outcomes: list[Value] = [
            {"id": "ok", "label": "Known", "to": {"complete": "Done"}},
            {"id": "other", "label": "Other", "to": {"complete": "Other"}},
        ]
        records.append(
            {
                "call": f"flow/launch#steps/{identity}",
                "reviewed": {
                    "id": identity,
                    "who": "actor/clerk",
                    "does": "Work",
                    "outcomes": outcomes,
                },
                "obligations": [],
            }
        )
    reviewed = [cast("dict[str, Value]", record["reviewed"]) for record in records]
    reviewed_outcomes = [cast("list[dict[str, Value]]", step["outcomes"]) for step in reviewed]
    filled = 0 if case in {"unrelated", "reorder"} else 1
    reviewed_outcomes[filled][0]["label"] = FillValue("result")
    if case == "distinct-transfer":
        reviewed_outcomes[1][0]["id"] = "remote"
    options[0]["accepts"] = cast("Value", records)
    source = option_snapshot(
        source, Record(parse_fields({"id": "project", "sets": {DECISION: {"options": cast("Value", options)}}}, "Option"))
    )
    patch = deepcopy(options)
    changed = cast("list[dict[str, Value]]", patch[0]["accepts"])
    steps = [cast("dict[str, Value]", record["reviewed"]) for record in changed]
    results = [cast("list[dict[str, Value]]", step["outcomes"]) for step in steps]
    if case in {"transfer", "copy", "distinct-transfer"}:
        results[0][0] = deepcopy(results[1][0])
        if case != "copy":
            results[1][0]["label"] = "Known"
    elif case == "reviewed-id":
        steps[1]["id"] = "replacement"
    elif case == "acceptance-position":
        changed.reverse()
    elif case == "reorder":
        results[0].reverse()
    elif case == "duplicate":
        results[1].append(deepcopy(results[1][0]))
    return source, [{"address": DECISION, "patch": {"options": patch}}]


@pytest.mark.parametrize("layout", ["entries", "direct"])
@pytest.mark.parametrize("surface", ["api", "cli"])
@pytest.mark.parametrize(
    "case",
    [
        "transfer",
        "copy",
        "unrelated",
        "distinct-transfer",
        "reviewed-id",
        "acceptance-position",
        "reorder",
        "local-ids",
        "duplicate",
    ],
)
def test_acceptance_fill_inheritance_keeps_its_full_ancestry(tmp_path, monkeypatch, capsys, layout, surface, *, case):
    """ogy-5x56 round 3: acceptance positions, reviewed ids and local outcome ids all own the hole."""
    root = tmp_path / layout
    copytree("tests/fixtures/v3/pet-shop/entries", root)
    source, members = acceptance_edit(root, case)
    assert not [finding for finding in check(source) if finding.check == "R1"]
    before = deepcopy(source)
    accepted = case in {"unrelated", "reorder", "local-ids"}
    if surface == "api":
        result = preview_batch(source, cast("Value", members))
        assert (result.snapshot is not None) is accepted, result.findings
        assert any(f.check == "R1" for f in result.findings) is not accepted
        if result.snapshot is not None:
            assert result.snapshot.hypothetical and not result.can_save
    else:
        monkeypatch.setattr("ogy.v3.storage.load", lambda *args, **kwargs: deepcopy(source))
        batch_file = tmp_path / "batch.yml"
        any_yaml.replace(batch_file, literal_data(cast("Value", members)))
        assert run(["put", str(root), "--preview", "--file", str(batch_file)]) == (0 if accepted else 3)
        assert ("R1 " in capsys.readouterr().out) is not accepted
    assert source == before


@pytest.mark.parametrize("side", ["candidate", "inherited"])
def test_duplicate_qualified_inheritance_keys_are_refused(side):
    """ogy-5x56 round 3: repeated qualified keys cannot silently choose the last record."""
    data: dict[str, Value] = {"steps": [{"id": "same", "does": FillValue("action")}]}
    duplicate = deepcopy(data)
    cast("list[Value]", duplicate["steps"]).append({"id": "same", "does": "Known"})
    with pytest.raises(ValueError, match="duplicate"):
        qualified_ids.aligned_inheritance(
            duplicate if side == "candidate" else data, duplicate if side == "inherited" else data, "flow", "flow/f"
        )


def concrete_acceptances(root):
    source, _ = acceptance_edit(root, "local-ids")
    data = record_data(source.entries[DECISION])
    option = cast("list[dict[str, Value]]", data["options"])[0]
    for acceptance in cast("list[dict[str, Value]]", option["accepts"]):
        reviewed = cast("dict[str, Value]", acceptance["reviewed"])
        for outcome in cast("list[dict[str, Value]]", reviewed["outcomes"]):
            outcome["label"] = "Concrete result"
        acceptance["obligations"] = [
            {"kind": "handling", "result": "flow/launch#outcomes/reserve/held", "reviewed": {"id": "held", "label": "Held"}},
            {"kind": "handling", "result": "flow/launch#outcomes/wait/collect", "reviewed": {"id": "collect", "label": "Collected"}},
        ]
    any_yaml.replace(root / "decision/hold-policy.yml", literal_data(data))
    return read_baseline(root)


@pytest.mark.parametrize("layout", ["entries", "direct"])
@pytest.mark.parametrize("surface", ["api", "cli"])
@pytest.mark.parametrize("collection", ["accepts", "obligations"])
def test_concrete_ancestry_reorders_save_without_identity_losses(tmp_path, capsys, layout, surface, *, collection):
    """ogy-5x56 rebuild: matching ancestry never enters allocation, reservations or durable losses."""
    root = tmp_path / layout
    copytree("tests/fixtures/v3/pet-shop/entries", root)
    baseline = concrete_acceptances(root)
    source = baseline.snapshot
    options = cast("list[dict[str, Value]]", record_data(source.entries[DECISION])["options"])
    accepts = cast("list[dict[str, Value]]", options[0]["accepts"])
    if collection == "accepts":
        accepts.reverse()
    else:
        for acceptance in accepts:
            cast("list[Value]", acceptance["obligations"]).reverse()
    batch: Value = {
        "members": [{"address": DECISION, "patch": {"options": cast("Value", options)}}],
        "inspection": {"targets": [{"address": DECISION, "seen": fingerprint(record_data(source.entries[DECISION]))}]},
    }
    if surface == "api":
        saved = save_batch(root, baseline, batch)
        assert saved.can_save, saved.findings
    else:
        path = tmp_path / "batch.yml"
        any_yaml.replace(path, batch)
        assert run(["put", str(root), "--file", str(path)]) == 0, capsys.readouterr().out
    loaded = read_baseline(root).snapshot
    assert not [f for f in check(loaded) if f.check == "R1"]
    assert record_data(loaded.entries[DECISION])["options"] == options
    assert loaded.allocated_ids == source.allocated_ids
    assert loaded.reserved_parts == source.reserved_parts
    assert loaded.history.events == source.history.events
    assert qualified_ids.entry_keys(DECISION, record_data(loaded.entries[DECISION])) == qualified_ids.entry_keys(
        DECISION, record_data(source.entries[DECISION])
    )
    assert not any("[" in scope for scope, _ in loaded.allocated_ids)
    assert (f"{DECISION}#options/short/accepts/reviewed/outcomes", "ok") in loaded.allocated_ids
    assert not any("/reviewed/reserve/" in scope or "/reviewed/wait/" in scope for scope, _ in loaded.allocated_ids)


@pytest.mark.parametrize("layout", ["entries", "direct"])
@pytest.mark.parametrize("surface", ["api", "cli"])
def test_missing_reviewed_identity_refuses_without_allocation(tmp_path, monkeypatch, capsys, layout, surface):
    """ogy-5x56 rebuild: embedded historical records require authored ids."""
    root = tmp_path / layout
    copytree("tests/fixtures/v3/pet-shop/entries", root)
    baseline = concrete_acceptances(root)
    options = cast("list[dict[str, Value]]", record_data(baseline.snapshot.entries[DECISION])["options"])
    acceptance = cast("list[dict[str, Value]]", options[0]["accepts"])[0]
    cast("dict[str, Value]", acceptance["reviewed"]).pop("id")
    members: Value = [{"address": DECISION, "patch": {"options": cast("Value", options)}}]
    monkeypatch.setattr("ogy.v3.allocation.allocate_id", lambda *args: pytest.fail("embedded reviewed id must not be allocated"))
    if surface == "api":
        result = preview_batch(baseline.snapshot, members)
        assert result.snapshot is None and any(f.check == "R1" and "id" in f.text for f in result.findings)
    else:
        path = tmp_path / "batch.yml"
        any_yaml.replace(path, members)
        assert run(["put", str(root), "--preview", "--file", str(path)]) == 3
        assert "R1 " in capsys.readouterr().out


def test_ordinary_anonymous_creations_keep_their_existing_ids():
    """ogy-5x56 rebuild: inherited matching cannot change established allocation seeds."""
    result = preview_batch(
        Snapshot(),
        [
            {
                "address": "flow/f",
                "create": {
                    "area": "work",
                    "steps": [
                        {"does": "Anonymous work.", "outcomes": [{"label": "done", "to": {"complete": "Done"}}]},
                    ],
                },
            }
        ],
    )
    assert result.snapshot is not None and result.allocated
    step = result.snapshot.entries["flow/f"].records("steps")[0]
    assert step.text("id") == "step-a385aa64f9e8cbb8"
    assert step.records("outcomes")[0].text("id") == "outcome-546fe42a509a3319"
