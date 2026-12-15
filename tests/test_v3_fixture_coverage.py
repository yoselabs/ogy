"""V3 fixture entries exercise the declared ontology, including nested fields (ogy-d926g)."""

from __future__ import annotations

from pathlib import Path
from shutil import copytree
from typing import cast

import any_yaml
import pytest
from tests.v3_schema import fields_of

from ogy.v3.checks import check
from ogy.v3.model import validate_entry
from ogy.v3.records import record_data
from ogy.v3.schema import SHAPES, Reference
from ogy.v3.snapshot import load
from ogy.v3.storage_lock import marked_root
from ogy.v3.values import FillValue, Unresolved, Value
from ogy.v3.work import Status, computed_work

ROOT = Path(__file__).parent / "fixtures/v3"
# Shape.field (or a whole shape) -> why no fixture entry exercises it.
UNEXERCISED = {
    "area.because": "Fixture areas group the examples; no decision or pain motivates their placement.",
    "pain.because": "Fixture pains are starting observations, without an earlier pain or decision as their reason.",
    "Source.revision": "Fixture sources describe working-copy documents, without a pinned revision.",
}


def filled(value: Value) -> bool:
    if isinstance(value, (Unresolved, FillValue)):
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, dict):
        return any(filled(item) for item in value.values())
    if isinstance(value, list):
        return any(filled(item) for item in value)
    return value is not None


def exercised(data: dict[str, Value], shape: str) -> set[str]:
    """Count concrete fields and descend only through schema-declared nested shapes."""
    found = {shape}
    for field, form in fields_of(shape).items():
        value = data.get(field)
        if not filled(value):
            continue
        found.add(f"{shape}.{field}")
        nested = form.partition(":")[2] if form.startswith(("list:", "map:")) else form
        if nested not in SHAPES:
            continue
        if form.startswith("list:") and isinstance(value, list):
            items = value
        elif form.startswith("map:") and isinstance(value, dict):
            items = list(value.values())
        else:
            items = [value]
        for item in items:
            if isinstance(item, dict):
                found |= exercised(item, nested)
    return found


def fixture_coverage(root: Path = ROOT) -> set[str]:
    paths = sorted(root.rglob("*.yml"))
    assert paths, "No v3 fixture entries discovered"
    found: set[str] = set()
    for path in paths:
        # The put manifest and generated history are not authored schema entries.
        if ".ogy" in path.relative_to(root).parts or (path.name == "base.yml" and marked_root(path.parent) is not None):
            continue
        raw = cast("Value", any_yaml.load_plain(path.read_text(encoding="utf-8")))
        entry = validate_entry(raw)
        found |= exercised(record_data(entry), entry.text("kind"))
    return found


def assert_coverage() -> None:
    found = fixture_coverage()
    wanted = set(SHAPES) | {f"{shape}.{field}" for shape in SHAPES for field in fields_of(shape)}
    exemptions = set(UNEXERCISED)
    assert all(reason.strip() and "\n" not in reason for reason in UNEXERCISED.values()), "UNEXERCISED needs one-line reasons"
    assert not (obsolete := exemptions - wanted), f"UNEXERCISED names undeclared items: {sorted(obsolete)}"
    assert not (stale := exemptions & found), f"UNEXERCISED is already exercised: {sorted(stale)}"
    assert not (missing := wanted - found - exemptions), f"V3 fixtures leave schema items unexercised: {sorted(missing)}"


def test_every_v3_kind_and_field_is_exercised_or_listed() -> None:
    """Given v3 fixtures, every declared shape and field has data or an explicit reason."""
    assert_coverage()


@pytest.mark.parametrize(
    "value,expected",
    [
        (False, True),
        (0, True),
        ("value", True),
        (" \t\n", False),
        ([], False),
        ({}, False),
        ([" ", "\t"], False),
        ({"name": "\n"}, False),
        ([" ", "value"], True),
        ([Unresolved.UNKNOWN], False),
        ({"name": FillValue("name")}, False),
    ],
)
def test_only_concrete_content_exercises_a_field(value: Value, expected: bool) -> None:
    """Unknown-only containers cannot satisfy coverage; false and zero are real values."""
    assert filled(value) is expected


@pytest.mark.parametrize("layout", ["flat", "entries"])
def test_an_entry_named_base_is_exercised(tmp_path: Path, layout: str) -> None:
    """A base marker is skipped, while pain/base.yml contributes its concrete fields."""
    base = tmp_path / "library"
    base.mkdir()
    (base / "base.yml").write_bytes((ROOT / "tool-library/base.yml").read_bytes())
    root = base
    if layout == "entries":
        root = base / "entries"
        root.mkdir()
    pain = root / "pain"
    pain.mkdir()
    (pain / "base.yml").write_text("kind: pain\nid: base\narea: library\nsays: Borrowers cannot find tools.\n")
    assert "pain.says" in fixture_coverage(base)


def test_tool_library_findings_and_work_are_written_down(tmp_path: Path) -> None:
    """Given the put-written example, its deliberately unfinished work stays visible."""
    snapshot = load(copytree(ROOT / "tool-library", tmp_path / "library"))
    assert not snapshot.errors
    findings = check(snapshot)
    holes = {
        ("C5c.outcome-destination", "flow/lend#outcomes/hand-over/given"),
        ("C5c.outcome-destination", "flow/lend#outcomes/hand-over/policy"),
        ("C5c.step-escape", "flow/lend#steps/hand-over"),
        ("C5g.nonterminal-action", "term/tool#states/available"),
    }
    assert sorted((finding.variant.value, finding.subject) for finding in findings) == sorted(
        [*holes, ("C8a.missing-alternatives", "decision/loan-policy")]
    )
    report = computed_work(snapshot, findings)
    expected: set[tuple[str, tuple[Status, ...]]] = {(subject, (Status.HOLE, Status.TO_ASK)) for _, subject in holes}
    expected.add(("decision/loan-policy#proposal/delegate", (Status.WAITING,)))
    expected.add(("decision/loan-policy", ()))
    assert report.counts == {Status.HOLE: 4, Status.TO_ASK: 4, Status.WAITING: 1, Status.PARKED: 0, Status.SETTLED: 0}
    assert sum(finding.hint for finding in findings) == 1
    assert len(report.waiting) == 1
    assert len(report.agent_repairs) == 0
    assert len(report.items) == 6
    assert sorted((item.subject, item.labels) for item in report.items) == sorted(expected)


@pytest.mark.parametrize("shape,field", [("parameter", "dummy_field"), ("Step", "dummy_link"), ("dummy_kind", "says")])
def test_new_schema_items_fail_coverage(monkeypatch: pytest.MonkeyPatch, shape: str, field: str) -> None:
    """Given an added declaration, the unchanged fixtures fail with its name."""
    if shape not in SHAPES:
        monkeypatch.setitem(SHAPES, shape, {})
    monkeypatch.setitem(SHAPES[shape], field, Reference("links:term") if field == "dummy_link" else "text")
    with pytest.raises(AssertionError, match=rf"unexercised:.*{shape}\.{field}"):
        assert_coverage()


@pytest.mark.parametrize("mutation", ["missing", "stale", "obsolete"])
def test_exemptions_must_match_real_gaps(monkeypatch: pytest.MonkeyPatch, mutation: str) -> None:
    """Given a removed, exercised or nonexistent exemption, coverage refuses it."""
    if mutation == "missing":
        monkeypatch.delitem(UNEXERCISED, "Source.revision")
        message = r"unexercised:.*Source\.revision"
    elif mutation == "stale":
        monkeypatch.setitem(UNEXERCISED, "actor.nature", "A deliberately stale exemption.")
        message = r"already exercised:.*actor\.nature"
    else:
        monkeypatch.setitem(UNEXERCISED, "actor.deleted_field", "A deliberately obsolete exemption.")
        message = r"undeclared items:.*actor\.deleted_field"
    with pytest.raises(AssertionError, match=message):
        assert_coverage()
