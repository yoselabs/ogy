"""Input integrity of the v1 -> v3 converter (PR 93 recheck): no input is dropped unseen, no history lands on a stranger."""

import os
from shutil import copytree
lazy from pathlib import Path

import pytest
from tests.test_convert import FIXTURE, small
from tests.test_convert_review import removal, workflow

from ogy.convert import convert_kb, reader
from ogy.convert.__main__ import main
from ogy.convert.coerce import sequence
lazy from ogy.convert.model import Conversion, IdentityRow

LEDGER = "product/shop/removed.yml"

# Written by hand from the fixture's folder listing, not from the converter's own discovery.
EXPECTED_V1 = {
    "constitution/principle/members-first",
    "product/lending/actor/mail-relay",
    "product/lending/actor/member",
    "product/lending/actor/owner",
    "product/lending/actor/reminder-bot",
    "product/lending/area/lending",
    "product/lending/capability/lend-tools",
    "product/lending/decision/fee-details",
    "product/lending/decision/fee-rounding",
    "product/lending/decision/late-fee",
    "product/lending/decision/reply-wait",
    "product/lending/entity/loan",
    "product/lending/entity/tool",
    "product/lending/enum/tool-condition",
    "product/lending/goal/tools-reach-members",
    "product/lending/interface/borrow-cli",
    "product/lending/interface/borrow-page",
    "product/lending/interface/leave-button",
    "product/lending/interface/loans-report",
    "product/lending/pain/buying-rare-tools",
    "product/lending/quantity/late-fee",
    "product/lending/quantity/max-loans",
    "product/lending/quantity/remind-every",
    "product/lending/quantity/reply-wait",
    "product/lending/rule/agent-decides-fee-details",
    "product/lending/rule/at-most-max-loans",
    "product/lending/rule/fees-round-up",
    "product/lending/rule/late-fee-is-per-day",
    "product/lending/rule/tools-are-checked-on-return",
    "product/lending/workflow/borrow",
    "product/lending/workflow/close-loan",
    "product/lending/workflow/notify",
    "product/lending/workflow/remind",
    "product/shared/area/shared",
    "product/shared/term/loan",
    "product/shared/term/member",
    "software/lending/area/lending",
    "software/lending/decision/mailer",
    "software/lending/dependency/mailer",
    "software/lending/handler/lend",
    "software/lending/handler/send-reminder",
    "software/lending/rule/one-reminder-a-day",
    "software/lending/setting/remind-every",
    "software/lending/setting/smtp-host",
}
ANSWERED = {
    "product/lending/decision/fee-details",
    "product/lending/decision/fee-rounding",
    "product/lending/decision/late-fee",
    "software/lending/decision/mailer",
}
LEDGER_IDS = {"product/lending/rule/old-reminder-rule"}


def resolves(conversion: Conversion, v3: str | None) -> bool:
    """A destination exists: the entry itself, or the part of an entry that holds it."""
    if v3 is None:
        return False
    entry, _, part = v3.partition("#")
    body = conversion.entries.get(entry)
    if body is None:
        return False
    if not part:
        return True
    field, _, key = part.partition("/")
    return any(isinstance(item, dict) and item.get("id") == key for item in sequence(body.get(field)))


def inventory_gaps(conversion: Conversion) -> set[str]:
    """Hand-listed v1 inputs with no destination that exists and no explicit disposition."""
    rows: dict[str, list[IdentityRow]] = {}
    for row in conversion.identity_map:
        rows.setdefault(row.v1, []).append(row)
    gaps = set()
    for address in EXPECTED_V1 | LEDGER_IDS:
        mine = rows.get(address, [])
        kept = [r for r in mine if r.status in {"converted", "merged", "folded"}]
        ruled = [r for r in mine if r.status in {"refused", "lost", "removed"}]
        if not (any(resolves(conversion, r.v3) for r in kept) or ruled):
            gaps.add(address)
    return gaps


def test_every_expected_v1_entry_and_ledger_item_has_a_disposition(tmp_path: Path) -> None:
    conversion = convert_kb(copytree(FIXTURE, tmp_path / "kb"))
    assert inventory_gaps(conversion) == set()
    for address in ANSWERED:
        rows = [f for f in conversion.fields if f.v1 == address and f.name in {"agreed", "answers"}]
        assert rows and all(f.status in {"awaiting-4b", "refused"} for f in rows)


def test_the_inventory_catches_an_omitted_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = copytree(FIXTURE, tmp_path / "kb")
    real = reader.yaml_files
    monkeypatch.setattr(reader, "yaml_files", lambda r, u: [p for p in real(r, u) if "product/shared" not in p.as_posix()])
    gaps = inventory_gaps(convert_kb(root))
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
    empty = tmp_path / "empty"
    empty.mkdir()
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


@pytest.mark.parametrize(
    ("ident", "kind", "parent"),
    [
        ("constitution/principle/reserved", "principle", None),
        ("product/shop/entity/pet/attribute/leg/state/absent", "state", {"address": "product/shop/entity/pet"}),
        ("product/shop/decision/old/option/x/rule/gone", "rule", None),
    ],
)
def test_malformed_identities_make_no_event(tmp_path: Path, ident: str, kind: str, parent: object) -> None:
    item = removal(ident, kind, "2026-11-18T10:00:00+00:00", parent=parent)
    conversion = convert_kb(small(tmp_path, {LEDGER: {"format": 1, "items": [item]}}))
    assert conversion.events == {} and conversion.content == {}
    assert any(row.status == "refused" for row in conversion.identity_map)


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
    assert all(resolves(conversion, v3) for v3 in merged)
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


def test_the_default_cli_prints_every_unread_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = copytree(FIXTURE, tmp_path / "kb")
    fail_scan(monkeypatch, "product/lending")
    main([str(root), "--check"])
    shown = capsys.readouterr().out
    assert "unread inputs: 0" not in shown and "unread: product/lending" in shown


def test_ids_that_differ_only_in_case_are_not_paired(tmp_path: Path) -> None:
    files: dict[str, object] = {"product/shop/decision/q.yml": {"question": "Q?"}, "product/shop/rule/Q.yml": {"says": "A rule."}}
    conversion = convert_kb(small(tmp_path, files))
    rows = {row.v1: row for row in conversion.identity_map}
    assert rows["product/shop/rule/Q"].status == "refused"
    assert any(f.v1 == "product/shop/rule/Q" for f in conversion.fields)
    assert conversion.merged_pairs == 0


@pytest.mark.parametrize(
    "ident",
    [
        "product/shop/term/pet/state/gone",
        "product/shop/decision/old/entity/pet/state/gone",
        "product/shop/x/entity/pet/state/gone",
    ],
)
def test_a_removed_part_needs_a_legal_owner_chain(tmp_path: Path, ident: str) -> None:
    owner = {"says": "A pet.", "states": {"live": {"says": "Live."}}}
    parent = {"address": ident.rsplit("/", 2)[0], "key": "states", "position": 0}
    item = removal(ident, "state", "2026-11-18T10:00:00+00:00", parent=parent)
    files: dict[str, object] = {"product/shop/entity/pet.yml": owner, LEDGER: {"format": 1, "items": [item]}}
    conversion = convert_kb(small(tmp_path, files))
    assert conversion.events == {} and conversion.content == {}


@pytest.mark.parametrize(
    "parent", [{"address": "product/shop/entity/pet"}, {"address": "product/shop/entity/pet", "key": "states", "position": -1}]
)
def test_a_removed_part_needs_a_whole_parent_envelope(tmp_path: Path, parent: dict[str, object]) -> None:
    owner = {"says": "A pet.", "states": {"live": {"says": "Live."}}}
    item = removal("product/shop/entity/pet/state/gone", "state", "2026-11-18T10:00:00+00:00", parent=parent)
    files: dict[str, object] = {"product/shop/entity/pet.yml": owner, LEDGER: {"format": 1, "items": [item]}}
    conversion = convert_kb(small(tmp_path, files))
    assert conversion.events == {}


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
