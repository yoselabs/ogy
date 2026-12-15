"""Input integrity of the v1 -> v3 converter (PR 93 recheck): no input is dropped unseen, no history lands on a stranger."""

import os
from shutil import copytree
lazy from pathlib import Path

import pytest
from tests.test_convert import FIXTURE, small
from tests.test_convert_review import removal, workflow

from ogy.convert import convert_kb
from ogy.convert.__main__ import main

LEDGER = "product/shop/removed.yml"

# Written by hand from the fixture's folder listing, not from the converter's own discovery.
EXPECTED_V1 = {
    "constitution/principle/members-first",
    "product/lending/actor/member",
    "product/lending/decision/fee-details",
    "product/lending/decision/fee-rounding",
    "product/lending/decision/late-fee",
    "product/lending/decision/reply-wait",
    "product/lending/entity/loan",
    "product/lending/entity/tool",
    "product/lending/interface/borrow-cli",
    "product/lending/interface/borrow-page",
    "product/lending/interface/leave-button",
    "product/lending/interface/loans-report",
    "product/lending/rule/agent-decides-fee-details",
    "product/lending/rule/at-most-max-loans",
    "product/lending/rule/fees-round-up",
    "product/lending/rule/late-fee-is-per-day",
    "product/lending/rule/tools-are-checked-on-return",
    "product/lending/workflow/borrow",
    "product/lending/workflow/close-loan",
    "product/lending/workflow/notify",
    "product/lending/workflow/remind",
    "software/lending/decision/mailer",
    "software/lending/dependency/mailer",
    "software/lending/handler/lend",
    "software/lending/handler/send-reminder",
    "software/lending/rule/one-reminder-a-day",
}
ANSWERED = {
    "product/lending/decision/fee-details",
    "product/lending/decision/fee-rounding",
    "product/lending/decision/late-fee",
    "software/lending/decision/mailer",
}
LEDGER_IDS = {"product/lending/rule/old-reminder-rule"}


def test_every_expected_v1_entry_and_ledger_item_has_a_disposition(tmp_path: Path) -> None:
    conversion = convert_kb(copytree(FIXTURE, tmp_path / "kb"))
    seen = {row.v1 for row in conversion.identity_map} | {loss.v1 for loss in conversion.losses}
    assert seen >= EXPECTED_V1
    assert {row.v1 for row in conversion.identity_map} >= LEDGER_IDS
    for address in ANSWERED:
        rows = [f for f in conversion.fields if f.v1 == address and f.name in {"agreed", "answers"}]
        assert rows and all(f.status in {"awaiting-4b", "refused"} for f in rows)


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
    parent = {"address": "software/old/entity/pet", "key": "x", "position": 0}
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
    assert merged <= set(conversion.entries) | {v for v in merged if "#" in str(v)}


def test_a_synthetic_flow_is_unaffected(tmp_path: Path) -> None:
    conversion = convert_kb(small(tmp_path, {"product/shop/workflow/checkout.yml": workflow(pay={"says": "Pay."})}))
    assert "flow/checkout" in conversion.entries
