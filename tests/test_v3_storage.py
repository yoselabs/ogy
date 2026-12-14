"""Inspected reservations and projected identity normalization (ogy-108i)."""

from typing import cast

import any_yaml
import pytest
from tests.test_removed import make, ok
from tests.test_v3_writer import contents, creates, edit

from ogy import removed
from ogy.v3.candidates import same_projection
from ogy.v3.cli import run
from ogy.v3.inspections import fingerprint
from ogy.v3.model import Record, Value
from ogy.v3.storage import read_baseline
from ogy.v3.transactions import preview_batch
from ogy.v3.writer import save_batch


@pytest.mark.parametrize("change", ["lost-ledger", "memory", "unchanged"])
def test_inspected_historical_reservations_cannot_disappear(tmp_path, change):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(root / "flow/f.yml", {"kind": "flow", "id": "f", "area": "work"})
    removed.append(root, "product/work", make("product/work/term/former"), ok)
    removed.append(root, "product/work", make("product/work/flow/f/step/old", snapshot={"does": "Old."}), ok)
    baseline = read_baseline(root)
    assert not baseline.snapshot.errors
    if change == "lost-ledger":
        (root / "product/work/removed.yml").unlink()
    elif change == "memory":
        baseline.snapshot.reserved_ids |= {"ghost"}
        baseline.snapshot.allocated_ids |= {("flow/f#steps", "extra")}
    before = contents(tmp_path)
    result = save_batch(root, baseline, edit(baseline.snapshot, 3))
    if change == "unchanged":
        assert result.can_save
        assert result.snapshot is not None and "former" in result.snapshot.reserved_ids
        assert ("flow/f#steps", "old") in result.snapshot.allocated_ids
    else:
        assert result.snapshot is None and any(f.check == "R2" for f in result.findings)
        assert contents(tmp_path) == before


def test_inline_projection_introducing_a_step_matches_saved_identity_state(tmp_path):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(root / "flow/f.yml", {"kind": "flow", "id": "f", "area": "work"})
    any_yaml.replace(
        root / "decision/policy.yml",
        {
            "kind": "decision",
            "id": "policy",
            "area": "work",
            "options": [{"id": "keep", "sets": {"flow/f": {"steps": [{"id": "work", "does": "Work."}]}}}],
            "answer": {"chose": "keep"},
        },
    )
    baseline = read_baseline(root)
    batch: Value = {
        "members": [{"address": "area/work", "patch": {"says": "Updated."}}],
        "inspection": {"targets": [{"address": "area/work", "seen": fingerprint(baseline.snapshot.entries["area/work"].data)}]},
    }
    preview = preview_batch(baseline.snapshot, batch)
    saved = save_batch(root, baseline, batch)
    assert preview.snapshot is not None and saved.snapshot is not None
    assert ("flow/f#steps", "work") in preview.snapshot.allocated_ids
    assert same_projection(preview.snapshot, saved.snapshot)


@pytest.mark.parametrize("carry_ids", [False, True])
@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_separate_cli_calls_require_the_previewed_ids(tmp_path, capsys, layout, *, carry_ids):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(root / "flow/f.yml", {"kind": "flow", "id": "f", "area": "work"})
    baseline = read_baseline(root)
    step: dict[str, Value] = {"does": "New."}
    batch: Value = {
        "members": [{"address": "flow/f", "patch": {"steps": [step]}}],
        "inspection": {"targets": [{"address": "flow/f", "seen": fingerprint(baseline.snapshot.entries["flow/f"].data)}]},
    }
    path = tmp_path / "batch.yml"
    any_yaml.replace(path, batch)
    assert run(["put", str(root), "--preview", "--file", str(path)]) == 0
    displayed = Record(cast("dict[str, Value]", any_yaml.load_plain(capsys.readouterr().out.split("# candidate\n")[1])))
    identity = displayed.child("entries").child("flow/f").records("steps")[0].text("id")
    assert identity
    any_yaml.replace(
        root / "decision/reserve.yml",
        {
            "kind": "decision",
            "id": "reserve",
            "area": "work",
            "options": [{"id": "keep", "sets": {"flow/f": {"steps": [{"id": identity, "does": "Other."}]}}}],
        },
    )
    if carry_ids:
        step["id"] = identity
        any_yaml.replace(path, batch)
    assert run(["put", str(root), "--file", str(path)]) == (0 if carry_ids else 3)
    output = capsys.readouterr().out
    if carry_ids:
        assert read_baseline(root).snapshot.entries["flow/f"].records("steps")[0].text("id") == identity
    else:
        assert "R2" in output
        assert not read_baseline(root).snapshot.entries["flow/f"].records("steps")
