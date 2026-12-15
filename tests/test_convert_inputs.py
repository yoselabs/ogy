"""Input integrity of the v1 -> v3 converter (PR 93 recheck): no input is dropped unseen, no history lands on a stranger."""

import os
from shutil import copytree
lazy from collections.abc import Callable
lazy from pathlib import Path

import pytest
from tests.convert_inventory import Accounts, destination
from tests.test_convert import FIXTURE, small
from tests.test_convert_review import removal, workflow

from ogy.convert import convert_kb, reader
from ogy.convert.__main__ import main
from ogy.convert.report import render_summary
from ogy.v3.fingerprints import fingerprint
from ogy.v3.model import record_data, validate_entry
lazy from ogy.convert.model import Conversion

LEDGER = "product/shop/removed.yml"

ANSWERED = {
    "product/lending/decision/fee-details",
    "product/lending/decision/fee-rounding",
    "product/lending/decision/late-fee",
    "software/lending/decision/mailer",
}
REPO = FIXTURE.parent.parent


def copy_of_the_fixture(tmp_path: Path, name: str) -> Path:
    """A repository folder holding a copy of the fixture's knowledge base."""
    return copytree(FIXTURE, tmp_path / name / "docs/kb").parents[1]


def inventory_gaps(conversion: Conversion, root: Path = REPO) -> set[str]:
    """v1's own inputs, each leaf found where it landed in the output as v3 reads it, listed, or refused (tests/convert_inventory.py)."""
    return Accounts(conversion, root).gaps()


def test_every_expected_v1_entry_and_ledger_item_has_a_disposition(tmp_path: Path) -> None:
    root = copy_of_the_fixture(tmp_path, "kb")
    conversion = convert_kb(root / "docs/kb")
    assert inventory_gaps(conversion, root) == set()
    for address in ANSWERED:
        rows = [f for f in conversion.fields if f.v1 == address and f.name in {"agreed", "answers"}]
        assert rows and all(f.status in {"awaiting-4b", "refused"} for f in rows)


def built(tmp_path: Path, name: str) -> tuple[Conversion, Path]:
    root = copy_of_the_fixture(tmp_path, name)
    return convert_kb(root / "docs/kb"), root


def drop_key(conversion: Conversion, field: str, key: str) -> None:
    """Remove one part (by its id or key in a field) from every built entry, as a converter that forgot it would."""
    for body in conversion.entries.values():
        items = body.get(field)
        if isinstance(items, dict):
            items.pop(key, None)
        elif isinstance(items, list):
            items[:] = [i for i in items if not (isinstance(i, dict) and i.get("id") == key)]


def drop_outcome(conversion: Conversion, entry: str, step: str, key: str) -> None:
    for item in conversion.entries[entry]["steps"]:  # type: ignore[union-attr]
        if item["id"] == step:  # type: ignore[index]
            item["outcomes"] = [o for o in item["outcomes"] if o["id"] != key]  # type: ignore[index]


def step_outcome(conversion: Conversion, key: str) -> dict[str, object]:
    return next(o for o in conversion.entries["flow/notify"]["steps"][0]["outcomes"] if o["id"] == key)  # type: ignore[index, union-attr]


def swap_destinations(conversion: Conversion) -> None:
    ok, other = step_outcome(conversion, "ok"), step_outcome(conversion, "otherwise")
    ok["to"], other["to"] = other["to"], ok["to"]


def foreign_content(conversion: Conversion) -> None:
    """Another entry's correctly fingerprinted content under the event of the removed rule: it hashes, but is not that entry."""
    rule = next(print_ for print_, c in conversion.content.items() if c.get("id") == "old-reminder-rule")
    other = {**conversion.entries["decision/mailer"]}
    new = fingerprint(record_data(validate_entry(other)))
    conversion.content[new] = other
    for event in conversion.events.values():
        before = event["before"]
        if before.get("decision/old-reminder-rule") == rule:  # type: ignore[union-attr]
            before["decision/old-reminder-rule"] = new  # type: ignore[index]


def retained_rule(conversion: Conversion) -> dict[str, object]:
    return next(c for c in conversion.content.values() if c.get("id") == "old-reminder-rule")  # type: ignore[union-attr]


def test_the_inventory_has_no_gap_on_an_honest_run(tmp_path: Path) -> None:
    assert inventory_gaps(*built(tmp_path, "kb")) == set()


@pytest.mark.parametrize(
    ("name", "damage", "gap"),
    [
        ("option", lambda c: drop_key(c, "options", "smtp"), "software/lending/decision/mailer/option/smtp"),
        ("attribute", lambda c: drop_key(c, "facts", "parts"), "product/lending/entity/tool/attribute/parts"),
        ("step", lambda c: drop_key(c, "steps", "send"), "product/lending/workflow/notify/step/send"),
        ("flow entry", lambda c: drop_key(c, "entries", "start"), "product/lending/workflow/borrow"),
        ("proposal", lambda c: [b.pop("proposal", None) for b in c.entries.values()], "software/lending/decision/mailer/proposal"),
        (
            "one outcome",
            lambda c: drop_outcome(c, "flow/notify", "send", "otherwise"),
            "product/lending/workflow/notify/step/send/case/otherwise",
        ),
        ("every event", lambda c: c.events.clear(), "product/lending/rule/old-reminder-rule"),
        ("all retained content", lambda c: c.content.clear(), "product/lending/rule/old-reminder-rule"),
        ("both", lambda c: (c.events.clear(), c.content.clear()), "product/lending/rule/old-reminder-rule"),
        ("a completion deleted", lambda c: step_outcome(c, "ok").pop("to"), "product/lending/workflow/notify/step/send/case/ok"),
        (
            "a completion replaced by the other",
            lambda c: step_outcome(c, "ok").update(to=step_outcome(c, "otherwise")["to"]),
            "product/lending/workflow/notify/step/send/case/ok",
        ),
        ("success and failure swapped", swap_destinations, "product/lending/workflow/notify/step/send/case/otherwise"),
        ("a removal event deleted", lambda c: c.events.clear(), "product/lending/rule/old-reminder-rule"),
        ("foreign retained content", foreign_content, "product/lending/rule/old-reminder-rule"),
        ("a retained sentence deleted", lambda c: retained_rule(c).pop("says"), "product/lending/rule/old-reminder-rule"),
        ("retained content emptied", lambda c: retained_rule(c).clear(), "product/lending/rule/old-reminder-rule"),
    ],
)
def test_the_inventory_notices_output_that_disappears_while_the_claims_stay(
    tmp_path: Path, name: str, damage: Callable[[Conversion], object], gap: str
) -> None:
    conversion, root = built(tmp_path, name.replace(" ", "-"))
    damage(conversion)
    assert gap in inventory_gaps(conversion, root), name


def test_the_inventory_catches_an_omitted_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = copy_of_the_fixture(tmp_path, "kb")
    real = reader.yaml_files
    monkeypatch.setattr(reader, "yaml_files", lambda r, u: [p for p in real(r, u) if "product/shared" not in p.as_posix()])
    gaps = inventory_gaps(convert_kb(root / "docs/kb"), root)
    assert {"product/shared/area/shared", "product/shared/term/loan", "product/shared/term/member"} <= gaps


def fail_scan(monkeypatch: pytest.MonkeyPatch, needle: str) -> None:
    real = os.scandir

    def scandir(path: str = ".") -> object:
        if needle in os.fspath(path):
            raise PermissionError(13, "denied", os.fspath(path))
        return real(path)

    monkeypatch.setattr(os, "scandir", scandir)


def test_a_failed_subtree_scan_is_named_as_unread(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = copytree(FIXTURE, tmp_path / "kb")
    fail_scan(monkeypatch, "product/lending")
    conversion = convert_kb(root)
    assert any("product/lending" in path for path, _ in conversion.unread)


def test_a_failed_root_scan_refuses_and_a_missing_root_is_not_an_empty_one(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = copytree(FIXTURE, tmp_path / "kb")
    fail_scan(monkeypatch, str(root))
    with pytest.raises(OSError):
        convert_kb(root)
    monkeypatch.undo()
    with pytest.raises(SystemExit) as missing:
        main([str(tmp_path / "nowhere")])
    assert missing.value.code == 2
    empty = tmp_path / "empty" / "docs" / "kb"
    empty.mkdir(parents=True)
    assert main([str(empty)]) == 0


def test_moved_owner_recovery_matches_the_original_v1_kind(tmp_path: Path) -> None:
    files: dict[str, object] = {
        "product/shop/glossary.yml": [{"id": "pet", "word": "pet", "says": "A term."}],
        "product/shop/rule/pet2.yml": {"says": "A rule."},
        "software/old/area.yml": {"says": "Old."},
    }
    parent = {"address": "software/old/entity/pet", "key": "states", "position": 0}
    item = removal("software/old/entity/pet/state/removed", "state", "2026-11-18T10:00:00+00:00", parent=parent)
    files["software/old/removed.yml"] = {"format": 1, "items": [item]}
    conversion = convert_kb(small(tmp_path, files))
    assert conversion.events == {}
    assert any(row.status in {"lost", "refused"} and row.v1.endswith("state/removed") for row in conversion.identity_map)


def test_a_failed_decision_build_accounts_for_its_merged_rule(tmp_path: Path) -> None:
    decision = {"question": "Q?", "options": {"a": {"label": "A", "sets": {"constitution": {"says": "x"}}}}}
    files: dict[str, object] = {"product/shop/rule/q.yml": {"says": "A rule."}, "product/shop/decision/q.yml": decision}
    conversion = convert_kb(small(tmp_path, files))
    assert "decision/q" not in conversion.entries
    rows = {row.v1: row.status for row in conversion.identity_map}
    assert rows["product/shop/rule/q"] != "merged"
    assert rows["product/shop/decision/q"] == "refused"
    assert any(f.v1 == "product/shop/rule/q" for f in conversion.fields)
    merged = {row.v3 for row in conversion.identity_map if row.status == "merged"}
    assert all(destination(conversion, v3) is not None for v3 in merged)
    assert conversion.merged_pairs == 0


def test_a_synthetic_flow_is_unaffected(tmp_path: Path) -> None:
    conversion = convert_kb(small(tmp_path, {"product/shop/workflow/checkout.yml": workflow(pay={"says": "Pay."})}))
    assert "flow/checkout" in conversion.entries


class Flaky:
    """A directory entry whose type cannot be told."""

    def __init__(self, entry: os.DirEntry[str]) -> None:
        self.entry, self.name, self.path = entry, entry.name, entry.path

    def is_dir(self, *, follow_symlinks: bool = True) -> bool:
        raise OSError(5, "Input/output error", self.path)

    def is_file(self, *, follow_symlinks: bool = True) -> bool:
        raise OSError(5, "Input/output error", self.path)

    def is_symlink(self) -> bool:
        raise OSError(5, "Input/output error", self.path)


def fail_classify(monkeypatch: pytest.MonkeyPatch, needle: str) -> None:
    real = os.scandir

    class Listing:
        def __init__(self, path: str) -> None:
            self.items = [Flaky(e) if needle in e.path else e for e in real(path)]

        def __enter__(self) -> Listing:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def __iter__(self) -> object:
            return iter(self.items)

    monkeypatch.setattr(os, "scandir", Listing)


def test_a_directory_that_cannot_be_classified_is_named_as_unread(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = copytree(FIXTURE, tmp_path / "kb")
    fail_classify(monkeypatch, "product/lending")
    conversion = convert_kb(root)
    assert any("product/lending" in path for path, _ in conversion.unread)


def test_when_every_child_of_the_root_cannot_be_classified_nothing_passes_clean(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = copytree(FIXTURE, tmp_path / "kb")
    fail_classify(monkeypatch, str(root))
    conversion = convert_kb(root)
    assert {path for path, _ in conversion.unread} >= {"constitution", "product", "software"}


def test_the_summary_prints_every_unread_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = copytree(FIXTURE, tmp_path / "kb")
    fail_scan(monkeypatch, "product/lending")
    shown = render_summary(convert_kb(root), None)
    assert "unread inputs: 0" not in shown and "unread: product/lending" in shown


def test_ids_that_differ_only_in_case_are_not_paired(tmp_path: Path) -> None:
    files: dict[str, object] = {"product/shop/decision/q.yml": {"question": "Q?"}, "product/shop/rule/Q.yml": {"says": "A rule."}}
    conversion = convert_kb(small(tmp_path, files))
    rows = {row.v1: row for row in conversion.identity_map}
    assert rows["product/shop/rule/Q"].status == "refused"
    assert any(f.v1 == "product/shop/rule/Q" for f in conversion.fields)
    assert conversion.merged_pairs == 0


@pytest.mark.parametrize("items", [None, False, 0, "", {}])
def test_a_ledger_without_a_list_of_items_is_unread(tmp_path: Path, items: object) -> None:
    ledger: dict[str, object] = {"format": 1} if items is None else {"format": 1, "items": items}
    conversion = convert_kb(small(tmp_path, {LEDGER: ledger}))
    assert any(path.endswith("removed.yml") for path, _ in conversion.unread)


def test_an_empty_item_list_is_a_valid_ledger(tmp_path: Path) -> None:
    conversion = convert_kb(small(tmp_path, {LEDGER: {"format": 1, "items": []}}))
    assert conversion.unread == []


def test_discarded_values_are_named_losses(tmp_path: Path) -> None:
    flow = {
        **workflow(pay={"says": "Pay.", "cases": {"otherwise": {"then": "done"}}}),
        "start": "nowhere",
        "schedule": "nothing",
        "event": "nobody",
    }
    decision = {"question": "Q?", "options": ["a", "b"]}
    files: dict[str, object] = {"product/shop/workflow/checkout.yml": flow, "product/shop/decision/q.yml": decision}
    conversion = convert_kb(small(tmp_path, files))
    lost = {(f.v1.rsplit("/", 1)[-1], f.name): f.status for f in conversion.fields}
    for key in (("checkout", "start"), ("checkout", "schedule"), ("checkout", "event"), ("q", "options")):
        assert lost[key] != "converted"


def test_a_failed_build_leaves_no_provisional_rows_and_counts_merges_after_construction(tmp_path: Path) -> None:
    decision = {"question": "Q?", "options": {"a": {"label": "A", "sets": {"constitution": {"says": "x"}}}}}
    files: dict[str, object] = {"product/shop/rule/q.yml": {"says": "A rule."}, "product/shop/decision/q.yml": decision}
    conversion = convert_kb(small(tmp_path, files))
    assert conversion.merged_pairs == 0
    assert not [r for r in conversion.identity_map if r.v1.startswith("product/shop/decision/q/") and r.status == "converted"]
