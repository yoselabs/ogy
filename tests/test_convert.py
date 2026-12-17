"""The v1 -> v3 converter dry run (ogy-0hdb, ogy-h4zr): reads raw v1 YAML, builds v3 entries and events, writes nothing."""

from pathlib import Path
from shutil import copytree

import any_yaml
import pytest
from content_digest import digest, digest_file

from ogy.convert import convert_kb
from ogy.convert.__main__ import main
from ogy.convert.coerce import mapping
from ogy.convert.report import render_identity_map, render_loss_report
from ogy.v3.history_events import read_event
from ogy.v3.model import validate_entry

FIXTURE = Path(__file__).parent / "fixtures" / "tool-library" / "docs" / "kb"


def write(root: Path, files: dict[str, object]) -> Path:
    for rel, data in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        any_yaml.write(path, data)
    return root


def tree_digest(root: Path) -> str:
    files = [(path.relative_to(root).as_posix(), digest_file(path)) for path in sorted(root.rglob("*")) if path.is_file()]
    return digest(files, length=64)


@pytest.fixture
def library(tmp_path: Path) -> Path:
    return copytree(FIXTURE, tmp_path / "kb")


def small(tmp_path: Path, files: dict[str, object]) -> Path:
    base = {"product/shop/area.yml": {"says": "Selling pets."}}
    return write(tmp_path / "kb", {**base, **files})


def statuses(conversion, address: str) -> list[str]:
    return [row.status for row in conversion.identity_map if row.v1 == address]


def test_dry_run_writes_nothing(library: Path) -> None:
    before = tree_digest(library)
    convert_kb(library)
    assert tree_digest(library) == before


def test_every_v1_entry_is_in_the_identity_map_exactly_once(library: Path) -> None:
    conversion = convert_kb(library)
    keys = [(row.v1, row.v3, row.part) for row in conversion.identity_map]
    assert len(keys) == len(set(keys))
    whole = [row.v1 for row in conversion.identity_map if row.part is None]
    assert len(whole) == len(set(whole))
    top = set(whole)
    assert "product/lending/quantity/max-loans" in top
    assert "product/lending/workflow/borrow" in top
    assert "software/lending/handler/lend" in top
    assert "constitution/principle/members-first" in top


def test_every_top_level_field_has_one_home(library: Path) -> None:
    conversion = convert_kb(library)
    counted = 0
    for path in library.rglob("*.yml"):
        rel = path.relative_to(library).parts
        if rel[0] == "built" or path.name == "removed.yml":
            continue
        data = any_yaml.load(path.read_text())
        if isinstance(data, list):
            counted += sum(len(item) for item in data if isinstance(item, dict))
        elif isinstance(data, dict):
            counted += len(data)
    assert counted == len(conversion.fields)
    assert {row.status for row in conversion.fields} <= {"converted", "partial", "lost", "awaiting-4b", "refused"}
    assert len({(row.v1, row.name) for row in conversion.fields}) == len(conversion.fields)


def test_owner_answers_wait_for_phase_4b(library: Path) -> None:
    conversion = convert_kb(library)
    waiting = {(row.v1, row.name) for row in conversion.fields if row.status == "awaiting-4b"}
    assert ("product/lending/decision/fee-rounding", "answers") in waiting
    assert ("product/lending/actor/owner", "agreed") in waiting
    for entry in conversion.entries.values():
        assert "agreed" not in entry
        assert "answer" not in entry
    assert conversion.events == {} or all(event["operation"] != "answer" for event in conversion.events.values())


def test_converted_entries_are_valid_v3(library: Path) -> None:
    conversion = convert_kb(library)
    assert conversion.entries
    assert conversion.invalid == []
    for address, entry in conversion.entries.items():
        assert validate_entry(entry, address).address == address


def test_units_become_parameters_and_cut_kinds_are_listed(library: Path) -> None:
    conversion = convert_kb(library)
    fee = conversion.entries["parameter/max-loans"]
    assert fee["value"] == 3
    assert fee["unit"] == "tools"
    lost = {(row.v1, row.name) for row in conversion.losses}
    assert ("software/lending/handler/lend", "") in lost
    cut = next(row for row in conversion.losses if row.v1 == "software/lending/handler/lend")
    assert "handler" in cut.row
    assert "Cut" in cut.row


def test_rule_and_decision_with_one_id_merge(tmp_path: Path) -> None:
    root = small(
        tmp_path,
        {
            "product/shop/rule/hold.yml": {"says": "A hold lasts five days."},
            "product/shop/decision/hold.yml": {
                "question": "How long is a hold?",
                "options": {"five": {"label": "Five days"}},
                "proposal": {"chose": "five", "why": "Common."},
            },
        },
    )
    conversion = convert_kb(root)
    assert statuses(conversion, "product/shop/rule/hold") == ["merged"]
    assert statuses(conversion, "product/shop/decision/hold") == ["converted"]
    entry = conversion.entries["decision/hold"]
    assert entry["says"] == "How long is a hold? — Merged rule: A hold lasts five days."
    assert conversion.merged_pairs == 1
    assert any("carried whole" in row.text for row in conversion.notes)


def test_other_clashes_are_refused_and_no_id_is_invented(tmp_path: Path) -> None:
    root = small(
        tmp_path,
        {
            "product/shop/quantities.yml": [{"id": "clerk", "says": "How many clerks.", "is": 2, "unit": "clerks"}],
            "product/shared/glossary.yml": [{"id": "clerk", "word": "clerk", "says": "A seller."}],
            "product/shared/area.yml": {"says": "Shared."},
        },
    )
    conversion = convert_kb(root)
    assert statuses(conversion, "product/shop/quantity/clerk") == ["refused"]
    assert statuses(conversion, "product/shared/term/clerk") == ["refused"]
    assert not [address for address in conversion.entries if address.endswith("/clerk")]
    assert len(conversion.refusals) == 1
    assert set(conversion.refusals[0].members) == {"product/shop/quantity/clerk", "product/shared/term/clerk"}


def test_removed_ledger_becomes_a_valid_loss_event(tmp_path: Path) -> None:
    item = {
        "id": "product/shop/rule/old-hold",
        "kind": "rule",
        "parent": None,
        "title": None,
        "said": "A hold lasts a week.",
        "why": "The shop shortened it.",
        "replaced_by": None,
        "at": "2026-11-18T22:13:11+00:00",
        "last_seen": "a" * 40,
        "hash": "7c5b586007c7",
        "ontology": "software",
        "snapshot": {"says": "A hold lasts a week."},
    }
    root = small(tmp_path, {"product/shop/removed.yml": {"format": 1, "items": [item]}})
    conversion = convert_kb(root)
    assert len(conversion.events) == 1
    key, event = next(iter(conversion.events.items()))
    read_event(key, event)
    assert event["operation"] == "remove"
    assert event["reason"] == "The shop shortened it."
    assert event["before"] == {"decision/old-hold": next(iter(conversion.content))}
    assert event["after"] == {"decision/old-hold": None}
    assert statuses(conversion, "product/shop/rule/old-hold") == ["removed"]


def test_event_keys_and_content_are_deterministic(tmp_path: Path) -> None:
    item = {
        "id": "product/shop/term/old",
        "kind": "term",
        "parent": None,
        "said": "Old word.",
        "why": "Gone.",
        "at": "2026-11-18T22:13:11+00:00",
        "snapshot": {"says": "Old word."},
    }
    first = convert_kb(small(tmp_path / "a", {"product/shop/removed.yml": {"format": 1, "items": [item]}}))
    second = convert_kb(small(tmp_path / "b", {"product/shop/removed.yml": {"format": 1, "items": [item]}}))
    assert first.events == second.events
    assert first.content == second.content


def test_removed_id_reused_by_a_live_entry_is_refused(tmp_path: Path) -> None:
    item = {
        "id": "product/shop/rule/hold",
        "kind": "rule",
        "parent": None,
        "said": "Old.",
        "why": "Gone.",
        "at": "2026-11-18T22:13:11+00:00",
        "snapshot": {"says": "Old."},
    }
    root = small(
        tmp_path,
        {
            "product/shop/removed.yml": {"format": 1, "items": [item]},
            "product/shop/decision/hold.yml": {"question": "How long?", "options": {"a": {"label": "A"}}},
        },
    )
    conversion = convert_kb(root)
    assert statuses(conversion, "product/shop/rule/hold") == ["refused"]
    assert conversion.events == {}


def test_removed_part_keeps_its_qualified_key(tmp_path: Path) -> None:
    item = {
        "id": "product/shop/entity/pet/attribute/colour",
        "kind": "attribute",
        "parent": {"address": "product/shop/entity/pet", "key": "attributes", "position": 0},
        "title": None,
        "said": "The colour.",
        "why": "Not needed.",
        "replaced_by": None,
        "at": "2026-11-18T22:13:11+00:00",
        "last_seen": "a" * 40,
        "hash": "b" * 12,
        "ontology": "software",
        "snapshot": {"says": "The colour."},
    }
    root = small(
        tmp_path,
        {
            "product/shop/entity/pet.yml": {"says": "An animal for sale."},
            "product/shop/removed.yml": {"format": 1, "items": [item]},
        },
    )
    conversion = convert_kb(root)
    event = next(iter(conversion.events.values()))
    read_event(next(iter(conversion.events)), event)
    before = mapping(event["before"])
    assert list(before) == ["term/pet"]
    saved = conversion.content[str(before["term/pet"])]
    assert "colour" in mapping(saved["facts"])


def test_cut_kind_removals_are_listed_not_invented(tmp_path: Path) -> None:
    item = {
        "id": "product/shop/command/message",
        "kind": "command",
        "parent": None,
        "title": None,
        "said": "Stores a reply.",
        "why": "Gone.",
        "replaced_by": None,
        "at": "2026-11-18T22:13:11+00:00",
        "last_seen": "a" * 40,
        "hash": "b" * 12,
        "ontology": "software",
        "snapshot": {"says": "Stores a reply."},
    }
    conversion = convert_kb(small(tmp_path, {"product/shop/removed.yml": {"format": 1, "items": [item]}}))
    assert conversion.events == {}
    assert statuses(conversion, "product/shop/command/message") == ["lost"]


def test_built_lines_are_a_listed_loss(library: Path) -> None:
    conversion = convert_kb(library)
    assert conversion.built_files > 0
    assert "built" in render_loss_report(conversion).lower()


def test_loss_report_names_the_design_row(library: Path) -> None:
    text = render_loss_report(convert_kb(library))
    assert "§9" in text
    assert "awaiting phase 4b (owner decision)" in text


def test_identity_map_text_lists_each_v1_address(library: Path) -> None:
    text = render_identity_map(convert_kb(library))
    assert "product/lending/quantity/max-loans" in text
    assert "parameter/max-loans" in text


def test_fixture_clashes_are_the_two_a_decision_and_a_quantity_make(library: Path) -> None:
    """A setting and a pinned dependency are cut, so they take no part in a clash (remind-every, mailer); the entity and term `loan` and
    the actor and term `member` merge (owner, v3-convert-id-clash-kinds)."""
    conversion = convert_kb(library)
    clashing = {refusal.identity for refusal in conversion.refusals}
    assert clashing == {"late-fee", "reply-wait"}
    assert statuses(conversion, "product/shared/term/loan") == ["merged"]
    assert statuses(conversion, "product/shared/term/member") == ["merged"]


def test_the_converter_imports_no_v1_module() -> None:
    root = Path(__file__).parent.parent / "src" / "ogy" / "convert"
    imported = {
        tuple(line.split()[1].split(".")[0:2])
        for path in root.glob("*.py")
        if path.name != "__main__.py"  # the command alone asks v1's own check: the one import-linter ignore
        for line in path.read_text().splitlines()
        if line.startswith(("from ogy", "import ogy"))
    }
    assert all(parts[1] in {"v3", "convert"} for parts in imported if len(parts) > 1)


def test_help_changes_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        main(["--help"])
    assert stop.value.code == 0
    assert "dry run" in capsys.readouterr().out.lower()


def test_unknown_flag_is_refused() -> None:
    with pytest.raises(SystemExit) as stop:
        main(["--bogus"])
    assert stop.value.code == 2
