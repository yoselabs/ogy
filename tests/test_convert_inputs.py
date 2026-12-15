"""Input integrity of the v1 -> v3 converter (PR 93 recheck): no input is dropped unseen, no history lands on a stranger."""

import os
from shutil import copytree
from typing import cast
lazy from collections.abc import Callable
lazy from pathlib import Path

import any_yaml
import pytest
from tests.conftest import python
from tests.test_convert import FIXTURE, small
from tests.test_convert_review import removal, workflow

from ogy.convert import convert_kb, reader
from ogy.convert.__main__ import main
from ogy.convert.coerce import sequence
from ogy.convert.report import render_summary
from ogy.snapshot import load
from ogy.source import WorktreeSource
from ogy.v3.fingerprints import fingerprint
from ogy.v3.model import record_data, validate_entry
lazy from ogy.convert.model import Conversion, IdentityRow

LEDGER = "product/shop/removed.yml"

ANSWERED = {
    "product/lending/decision/fee-details",
    "product/lending/decision/fee-rounding",
    "product/lending/decision/late-fee",
    "software/lending/decision/mailer",
}
REPO = FIXTURE.parent.parent


def find(held: object, key: str) -> object | None:
    """The part a field holds under a key: a mapping's value, or the list item whose id it is."""
    if isinstance(held, dict):
        return held.get(key)
    return next((item for item in sequence(held) if isinstance(item, dict) and item.get("id") == key), None)  # type: ignore[arg-type]


def destination(conversion: Conversion, v3: str | None) -> object | None:
    """The object a qualified v3 address names in the built entries, or None when nothing is there."""
    if v3 is None:
        return None
    entry, _, part = v3.partition("#")
    found: object | None = conversion.entries.get(entry)
    segments = part.split("/") if part else []
    if segments[:1] == ["outcomes"] and len(segments) == 3:  # the outcome of a step: flow#outcomes/<step>/<key>
        found = find(found.get("steps") if isinstance(found, dict) else None, segments[1])
        segments = ["outcomes", segments[2]]
    for field, key in zip(segments[::2], segments[1::2], strict=False):
        found = find(found.get(field) if isinstance(found, dict) else None, key)
    return found


def resolves(conversion: Conversion, v3: str | None) -> bool:
    """A destination exists: the entry itself, or the part of an entry that holds it."""
    return destination(conversion, v3) is not None


def retained(conversion: Conversion, print_: str) -> bool:
    """The content kept under a fingerprint hashes to that fingerprint again, read back through v3."""
    content = conversion.content.get(print_)
    try:
        return content is not None and fingerprint(record_data(validate_entry(content))) == print_
    except ValueError:
        return False


def event_resolves(conversion: Conversion, v3: str | None) -> bool:
    """A removed row's history is real: an event names the entry and its before fingerprint is retained content."""
    entry = (v3 or "").partition("#")[0]
    return any(
        entry in event["before"] and retained(conversion, event["before"][entry])  # type: ignore[index]
        for event in conversion.events.values()
    )


def v1_inventory() -> set[str]:
    """What v1 itself sees in the fixture: every address its loader reads, parts included, and every id its removed ledgers hold."""
    found = {str(address) for address in load(WorktreeSource(REPO, "docs/kb"), python()).entries}
    for path in FIXTURE.rglob("removed.yml"):
        found |= {item["id"] for item in cast("dict[str, list[dict[str, str]]]", any_yaml.load(path.read_text()))["items"]}
    return found


def holds_key(body: object, key: str) -> bool:
    if isinstance(body, dict):
        return body.get("id") == key or key in body or any(holds_key(item, key) for item in body.values())
    return isinstance(body, list) and any(holds_key(item, key) for item in body)


FOLDED_PARTS = {"proposal": "proposal", "input": "inputs", "end": "ends", "workaround": "workarounds"}
RULED = {"refused", "lost"}


def completions(found: object) -> set[str]:
    """Every text a `complete` destination holds anywhere in an object."""
    if isinstance(found, dict):
        own = {found["complete"]} if isinstance(found.get("complete"), str) else set()
        return own.union(*(completions(item) for item in found.values()))
    return set().union(*(completions(item) for item in found)) if isinstance(found, list) else set()


def end_text(address: str) -> str:
    """The sentence v1 wrote for an end."""
    entry = next(e for a, e in load(WorktreeSource(REPO, "docs/kb"), python()).entries.items() if str(a) == address)
    return str(entry.fields["says"])


def row_ok(conversion: Conversion, row: IdentityRow, rows: dict[str, list[IdentityRow]]) -> bool:
    if row.v3 is None and row.status == "merged" and row.part == "ends":  # an end is the text of a `complete` destination
        flow = row.v1.rsplit("/", 2)[0]
        text = end_text(row.v1)  # this end's own sentence, not any completion of the flow
        return any(text in completions(destination(conversion, own.v3)) for own in rows.get(flow, []) if own.status == "converted")
    if row.status == "removed":
        return event_resolves(conversion, row.v3)
    return row.status in RULED or (row.status in {"converted", "merged", "folded"} and resolves(conversion, row.v3))


def accounted(conversion: Conversion, rows: dict[str, list[IdentityRow]], address: str) -> bool:
    mine = rows.get(address, [])
    if mine:  # every claim the converter made for the address must hold, not one of them
        return all(row_ok(conversion, row, rows) for row in mine)
    parts = address.split("/")
    if len(parts) <= 4 and parts[0] != "constitution":
        return False
    keyless = parts[-1] in {"proposal", "timeout"}  # a part named by its kind alone
    kind, key = (parts[-1] if keyless else parts[-2]), parts[-1]
    owner = address.rsplit("/", 1 if keyless else 2)[0]
    while owner not in rows and owner.count("/") > 3:  # a nested part (a case of a step): the nearest owner with a row
        owner = owner.rsplit("/", 2)[0]
    if any(row.status in RULED | {"folded"} for row in rows.get(owner, [])):
        return True
    homes = [destination(conversion, row.v3) for row in rows.get(owner, []) if row.status in {"converted", "merged"}]
    if kind == "proposal":  # kept as the owner's own field
        return any(isinstance(home, dict) and "proposal" in home for home in homes)
    if kind in FOLDED_PARTS:  # kept as a field of the owner, which has its own row
        return any(f.v1 == owner and f.name == FOLDED_PARTS[kind] for f in conversion.fields)
    return any(holds_key(home, key) for home in homes)


def inventory_gaps(conversion: Conversion) -> set[str]:
    """v1's own inventory with no destination that exists and no explicit disposition."""
    rows: dict[str, list[IdentityRow]] = {}
    for row in conversion.identity_map:
        rows.setdefault(row.v1, []).append(row)
    return {address for address in v1_inventory() if not accounted(conversion, rows, address)}


def test_every_expected_v1_entry_and_ledger_item_has_a_disposition(tmp_path: Path) -> None:
    conversion = convert_kb(copytree(FIXTURE, tmp_path / "kb"))
    assert inventory_gaps(conversion) == set()
    for address in ANSWERED:
        rows = [f for f in conversion.fields if f.v1 == address and f.name in {"agreed", "answers"}]
        assert rows and all(f.status in {"awaiting-4b", "refused"} for f in rows)


def built(tmp_path: Path, name: str) -> Conversion:
    return convert_kb(copytree(FIXTURE, tmp_path / name))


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


def retained_rule(conversion: Conversion) -> dict[str, object]:
    return next(c for c in conversion.content.values() if c.get("id") == "old-reminder-rule")  # type: ignore[union-attr]


def test_the_inventory_has_no_gap_on_an_honest_run(tmp_path: Path) -> None:
    assert inventory_gaps(built(tmp_path, "kb")) == set()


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
        ("a completion deleted", lambda c: step_outcome(c, "ok").pop("to"), "product/lending/workflow/notify/end/sent"),
        (
            "a completion replaced by the other",
            lambda c: step_outcome(c, "ok").update(to=step_outcome(c, "otherwise")["to"]),
            "product/lending/workflow/notify/end/sent",
        ),
        ("a retained sentence deleted", lambda c: retained_rule(c).pop("says"), "product/lending/rule/old-reminder-rule"),
        ("retained content emptied", lambda c: retained_rule(c).clear(), "product/lending/rule/old-reminder-rule"),
    ],
)
def test_the_inventory_notices_output_that_disappears_while_the_claims_stay(
    tmp_path: Path, name: str, damage: Callable[[Conversion], object], gap: str
) -> None:
    conversion = built(tmp_path, name.replace(" ", "-"))
    damage(conversion)
    assert gap in inventory_gaps(conversion), name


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
