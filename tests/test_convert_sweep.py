"""Accounting by sweep: every raw leaf is read, listed as a loss or deferral, or named `unaccounted`; none vanishes."""

from typing import cast
lazy from pathlib import Path

import any_yaml
import pytest
from tests.test_convert import FIXTURE, small
from tests.test_convert_inputs import LEDGER
from tests.test_convert_review import removal, workflow

from ogy.convert import convert_kb
from ogy.convert.__main__ import main
from ogy.convert.chain import KEYS, LAYERS, PART_OF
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


SHAPES = {
    "cases as a list": (
        "product/shop/workflow/checkout.yml",
        workflow(pay={"says": "Pay.", "cases": [{"then": "done"}]}),
        "steps.pay.cases",
    ),
    "choices as a list": (
        "product/shop/workflow/checkout.yml",
        workflow(pay={"says": "Pay.", "choices": [{"then": "done"}]}),
        "steps.pay.choices",
    ),
    "effects as a mapping": (
        "product/shop/workflow/checkout.yml",
        workflow(pay={"says": "Pay.", "cases": {"x": {"then": "done", "effects": {"a": "b"}}}}),
        "steps.pay.cases.x.effects",
    ),
    "when as text": (
        "product/shop/workflow/checkout.yml",
        workflow(pay={"says": "Pay.", "cases": {"x": {"then": "done", "when": "always"}}}),
        "steps.pay.cases.x.when",
    ),
    "sets as a list": (
        "product/shop/decision/q.yml",
        {"question": "Q?", "options": {"a": {"label": "A", "sets": ["x"]}}},
        "options.a.sets",
    ),
    "a scalar proposal": ("product/shop/decision/q.yml", {"question": "Q?", "proposal": "pick a"}, "proposal"),
    "an unknown actor nature": ("product/shop/actors.yml", [{"id": "bot", "says": "A bot.", "nature": "system"}], "nature"),
    "an unreferenced end": (
        "product/shop/workflow/checkout.yml",
        {**workflow(pay={"says": "Pay.", "cases": {"otherwise": {"then": "pay"}}}), "ends": {"done": {"says": "A sentence."}}},
        "ends.done",
    ),
}


@pytest.mark.parametrize("shape", sorted(SHAPES))
def test_a_malformed_shape_is_never_converted_silently(tmp_path: Path, shape: str) -> None:
    path, data, name = SHAPES[shape]
    conversion = convert_kb(small(tmp_path, {path: data}))
    v1 = next(
        row.v1
        for row in conversion.identity_map
        if (row.v1.startswith("product/shop/") and path.split("/")[-1].removesuffix(".yml") in row.v1) or row.v1.endswith("/bot")
    )
    assert listed(conversion, v1, name) or any(name in item for item in unaccounted(conversion)), (shape, conversion.losses)
    top = name.split(".")[0]
    assert next(f.status for f in conversion.fields if f.v1 == v1 and f.name == top) != "converted"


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


@pytest.mark.parametrize("missing", ["hash", "last_seen", "ontology", "parent", "title", "said", "replaced_by"])
def test_a_removal_with_a_missing_envelope_key_is_refused(tmp_path: Path, missing: str) -> None:
    item = envelope()
    del item[missing]
    conversion = convert_kb(small(tmp_path, {**PAIR, LEDGER: {"format": 1, "items": [item]}}))
    assert conversion.events == {} and conversion.content == {}


def test_a_ledger_with_an_extra_key_is_unread(tmp_path: Path) -> None:
    conversion = convert_kb(small(tmp_path, {**PAIR, LEDGER: {"format": 1, "items": [], "it" + "mes": [envelope()]}}))
    assert any(path.endswith("removed.yml") for path, _ in conversion.unread)


@pytest.mark.parametrize(
    ("ident", "kind", "key"),
    [
        ("constitution/entity/pet/state/gone", "state", "states"),
        ("product/shop/entity/pet/state/gone", "state", "attributes"),
        ("product/shop/principle/only", "principle", None),
        ("software/shop/actor/joe", "actor", None),
    ],
)
def test_a_removal_must_sit_in_a_home_its_kind_allows(tmp_path: Path, ident: str, kind: str, key: str | None) -> None:
    parent = {"address": ident.rsplit("/", 2)[0], "key": key, "position": 0} if key else None
    item = removal(ident, kind, "2026-11-18T10:00:00+00:00", parent=parent)
    ledger = "constitution/removed.yml" if ident.startswith("constitution") else LEDGER
    conversion = convert_kb(small(tmp_path, {**PAIR, ledger: {"format": 1, "items": [item]}}))
    assert conversion.events == {} and conversion.content == {}


def test_a_yaml_syntax_error_is_listed_for_its_file_and_the_rest_converts(tmp_path: Path) -> None:
    root = small(tmp_path, PAIR)
    (root / "product/shop/entity/broken.yml").write_text("says: [unclosed\n")
    conversion = convert_kb(root)
    assert any(path.endswith("broken.yml") for path, _ in conversion.unread)
    assert "term/pet" in conversion.entries


def test_an_incomplete_run_exits_with_status_1(tmp_path: Path) -> None:
    root = small(tmp_path, PAIR)
    assert main([str(root)]) == 0
    (root / "product/shop/entity/broken.yml").write_text("says: [unclosed\n")
    assert main([str(root)]) == 1


def test_a_failed_decision_build_names_each_refused_field_once(tmp_path: Path) -> None:
    decision = {"question": "Q?", "options": {"a": {"label": "A", "sets": {"constitution": {"says": "x"}}}}}
    conversion = convert_kb(small(tmp_path, {"product/shop/rule/q.yml": {"says": "R."}, "product/shop/decision/q.yml": decision}))
    rows = [(f.v1, f.name) for f in conversion.fields]
    assert len(rows) == len(set(rows))


def kind_files() -> dict[str, dict[str, object]]:
    root = Path(__file__).parent.parent / "src" / "ogy" / "ontologies" / "software" / "kinds"
    return {path.stem: cast("dict[str, object]", any_yaml.load(path.read_text())) for path in sorted(root.glob("*.yml"))}


def as_tuple(value: object) -> tuple[str, ...]:
    return tuple(cast("list[str]", value)) if isinstance(value, list) else (str(value),)


def test_the_owner_tables_equal_the_v1_kind_files() -> None:
    kinds = kind_files()
    assert {k: as_tuple(v["part_of"]) for k, v in kinds.items() if "part_of" in v} == {k: tuple(v) for k, v in PART_OF.items()}
    assert {k: v["key"] for k, v in kinds.items() if "key" in v} == KEYS
    homes = {k: tuple(cast("list[str]", v["layers"])) for k, v in kinds.items() if "layers" in v}
    assert homes == {k: v for k, v in LAYERS.items() if k != "principle"}
