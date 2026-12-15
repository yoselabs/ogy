"""Accounting by sweep: every raw leaf is read, listed as a loss or deferral, or named `unaccounted`; none vanishes."""

from typing import cast
lazy from pathlib import Path

import pytest
from tests.test_convert import FIXTURE, small
from tests.test_convert_inputs import LEDGER
from tests.test_convert_review import removal, workflow

from ogy.convert import convert_kb
from ogy.convert.track import Census, covers, leaves, tracked
lazy from ogy.convert.model import Conversion
lazy from ogy.v3.values import Value

FLOW = workflow(pay={"says": "Pay.", "cases": {"otherwise": {"then": "done"}}})
PAIR: dict[str, object] = {"product/shop/entity/pet.yml": {"says": "A pet.", "states": {"live": {"says": "Live."}}}}


def unaccounted(conversion: Conversion) -> list[str]:
    return [f"{loss.v1}:{loss.name}" for loss in conversion.losses if loss.row.startswith("unaccounted")]


def listed(conversion: Conversion, v1: str, name: str) -> bool:
    """Some loss row, or a deferral note, lies at or under the path."""
    return any(loss.v1 == v1 and (covers(name, loss.name) or covers(loss.name, name)) for loss in conversion.losses)


def test_leaves_flatten_lists_by_index_and_keep_empty_values() -> None:
    raw: dict[str, object] = {"a": {"b": [1, {"c": 2}], "e": {}}, "f": "x"}
    assert leaves(cast("Value", raw)) == {"a.b[0]": 1, "a.b[1].c": 2, "a.e": {}, "f": "x"}


def test_reading_a_leaf_through_a_tracked_mapping_consumes_it() -> None:
    census = Census()
    data = tracked(cast("dict[str, Value]", {"a": {"b": 1, "c": 2}, "d": [3]}), census)
    assert cast("dict[str, Value]", data["a"]).get("b") == 1
    assert census.read == {"a.b"}


def test_the_fixture_has_no_unaccounted_value(tmp_path: Path) -> None:
    assert unaccounted(convert_kb(FIXTURE)) == []


@pytest.mark.parametrize(
    ("path", "data"),
    [
        ("product/shop/entity/pet.yml", {"says": "A pet.", "mystery": 1}),
        ("product/shop/decision/q.yml", {"question": "Q?", "mystery": [1, 2]}),
        ("product/shop/workflow/checkout.yml", {**FLOW, "mystery": {"a": 1}}),
        ("product/shop/actors.yml", [{"id": "bot", "says": "A bot.", "mystery": "x"}]),
    ],
)
def test_an_unknown_field_on_any_kind_is_listed(tmp_path: Path, path: str, data: object) -> None:
    conversion = convert_kb(small(tmp_path, {path: data}))
    assert any(loss.name.startswith("mystery") for loss in conversion.losses)


def test_an_unread_snapshot_value_of_a_removed_item_is_listed(tmp_path: Path) -> None:
    item = removal("product/shop/entity/pet/state/gone", "state", "2026-11-18T10:00:00+00:00", snapshot={"says": "Gone.", "mystery": [1]})
    item["parent"] = {"address": "product/shop/entity/pet", "key": "states", "position": 0}
    conversion = convert_kb(small(tmp_path, {**PAIR, LEDGER: {"format": 1, "items": [item]}}))
    assert any("mystery" in loss.name for loss in conversion.losses)


def envelope(**changes: object) -> dict[str, object]:
    item = removal("product/shop/entity/pet/state/gone", "state", "2026-11-18T10:00:00+00:00")
    item["parent"] = {"address": "product/shop/entity/pet", "key": "states", "position": 0}
    return {**item, **changes}


def test_a_ledger_with_an_extra_key_is_unread(tmp_path: Path) -> None:
    conversion = convert_kb(small(tmp_path, {**PAIR, LEDGER: {"format": 1, "items": [], "it" + "mes": [envelope()]}}))
    assert any(path.endswith("removed.yml") for path, _ in conversion.unread)


def test_a_yaml_syntax_error_is_listed_for_its_file_and_the_rest_converts(tmp_path: Path) -> None:
    root = small(tmp_path, PAIR)
    (root / "product/shop/entity/broken.yml").write_text("says: [unclosed\n")
    conversion = convert_kb(root)
    assert any(path.endswith("broken.yml") for path, _ in conversion.unread)
    assert "term/pet" in conversion.entries


def test_a_failed_decision_build_names_each_refused_field_once(tmp_path: Path) -> None:
    decision = {"question": "Q?", "options": {"a": {"label": "A", "sets": {"constitution": {"says": "x"}}}}}
    conversion = convert_kb(small(tmp_path, {"product/shop/rule/q.yml": {"says": "R."}, "product/shop/decision/q.yml": decision}))
    rows = [(f.v1, f.name) for f in conversion.fields]
    assert len(rows) == len(set(rows))
