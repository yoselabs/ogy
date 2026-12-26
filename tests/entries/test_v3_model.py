"""Literal identity and unresolved values (ogy-oxop, ogy-oh0h)."""

import ast
from pathlib import Path
from types import MappingProxyType

import any_yaml
import pytest
from tests.v3_records import write_answer

from ogy.check.checks import check
from ogy.entries.model import (
    KINDS,
    REQUIRED,
    SHAPES,
    ApprovalClaim,
    Record,
    Unresolved,
    Value,
    literal_data,
    parse_fields,
    same_literal,
    validate,
)
from ogy.entries.records import record_data, thaw_value
from ogy.entries.schema import COMMON
from ogy.entries.values import FillValue, fill_marker, is_known
from ogy.review.inspections import fingerprint
from ogy.storage.snapshot import Snapshot, base_path, load
from ogy.storage.storage import read_baseline
from ogy.write.transactions import preview_batch
from ogy.write.writer import save_batch


def test_raw_marker_parser_does_not_reinterpret_parsed_values():
    """Round 4: Keep main's distinction between raw marker syntax and an already parsed FillValue."""
    assert fill_marker({"fill": "days"}) == FillValue("days")
    assert fill_marker(FillValue("days")) is None


def test_only_effective_builder_and_parser_read_raw_decision_choices() -> None:
    """ogy-ss29 D1: Consumers use the effective view; candidate inspection has one boundary."""
    violations = []
    for path in Path("src/ogy").rglob("*.py"):
        if path.name in {"assignments.py", "model.py", "records.py", "candidates.py"}:
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            raw = False
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                raw = node.func.attr == "selected" or (
                    node.func.attr in {"get", "value", "text", "child", "records", "mapping", "strings"}
                    and bool(node.args)
                    and isinstance(node.args[0], ast.Constant)
                    and node.args[0].value in {"options", "answer"}
                )
            elif isinstance(node, ast.Subscript):
                raw = isinstance(node.slice, ast.Constant) and node.slice.value in {"options", "answer"}
            elif isinstance(node, ast.Compare):
                raw = isinstance(node.left, ast.Constant) and node.left.value in {"options", "answer"}
            if raw:
                violations.append(f"{path}:{getattr(node, 'lineno', '?')}")
    assert not violations, violations


@pytest.mark.parametrize("key", ["options", "sets"])
def test_generic_readers_cannot_expose_decision_fields_even_with_variable_keys(key):
    """ogy-kq1l: Given a key held in a variable, only typed accessors expose decision content."""
    record = Record({"options": [{"id": "one"}], "answer": {"chose": "one"}, "sets": {"parameter/hold": None}})
    assert key not in record.data
    with pytest.raises(KeyError):
        record.data[key]
    assert record.value(key) is Unresolved.MISSING
    assert not record.child(key).data
    assert not record.mapping(key)
    assert not record.records(key)
    assert not record.strings(key)
    assert record.options()[0].text("id") == "one"
    assert record.sets() == {"parameter/hold": None}


@pytest.mark.parametrize("key", ["options", "sets"])
@pytest.mark.parametrize("reader", ["data", "value"])
def test_variable_key_guard_rejects_raw_representation_mutations(key, reader, monkeypatch):
    """The structural guard fails if either generic entry path exposes stored decision content."""
    if reader == "data":
        monkeypatch.setattr(Record, "data", property(record_data))
    else:
        monkeypatch.setattr(Record, "value", lambda self, field: record_data(self).get(field, Unresolved.MISSING))
    with pytest.raises(AssertionError):
        test_generic_readers_cannot_expose_decision_fields_even_with_variable_keys(key)


@pytest.mark.parametrize("value", [FillValue("duration"), Unresolved.UNKNOWN, Unresolved.MISSING, None, {}])
def test_sets_accessor_preserves_typed_whole_value(value):
    assert same_literal(thaw_value(Record({"sets": value}).sets()), value)
    assert Record({}).sets() == {}


def test_decision_views_freeze_nested_effects_and_detach_metadata():
    """ogy-kq1l: Every collection exposed by a choice is frozen or detached from its record."""
    data: dict[str, Value] = {
        "options": [
            {
                "id": "one",
                "sets": {"term/item": {"facts": {"a": {"says": "Item"}}, "avoid": ["Other"]}},
                "accepts": [{"call": "flow/work#steps/wait"}],
            }
        ],
        "answer": {"chose": "one"},
    }
    decision = Record(data)
    options = decision.options()
    assert isinstance(options, tuple)
    option = options[0]
    effects = option.sets()
    assert isinstance(effects, MappingProxyType)
    patch = effects["term/item"]
    assert isinstance(patch, MappingProxyType)
    assert patch["avoid"] == ("Other",)
    facts = patch["facts"]
    assert isinstance(facts, MappingProxyType)
    assert isinstance(facts["a"], MappingProxyType)
    metadata = option.data
    metadata["accepts"] = []
    accepts = option.value("accepts")
    assert isinstance(accepts, list)
    accepts.append("pain/other")
    exported = record_data(option)
    exported["sets"] = None
    for edit in (lambda: option.drop("id"), lambda: option.write("id", "two")):
        with pytest.raises(TypeError):
            edit()
    assert option.value("accepts") == [{"call": "flow/work#steps/wait"}]
    assert option.sets() == effects


def test_only_parser_compares_raw_unknown() -> None:
    """ogy-iyeb: All v3 consumers use typed values, including prose and collections."""
    violations = []
    for path in Path("src/ogy").rglob("*.py"):
        if path.name == "model.py":
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            if not isinstance(node, (ast.Compare, ast.Call)):
                continue
            comparison_call = isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "same_literal"
            if isinstance(node, ast.Call) and not comparison_call:
                continue
            operands = [node.left, *node.comparators] if isinstance(node, ast.Compare) else node.args
            if any(isinstance(part, ast.Constant) and part.value == "unknown" for operand in operands for part in ast.walk(operand)):
                violations.append(f"{path}:{node.lineno}")
    assert not violations


def test_only_values_classifies_known_values() -> None:
    """ogy-z5gn: Consumers cannot independently classify unknown or fill sentinels."""
    violations = []
    for path in Path("src/ogy").rglob("*.py"):
        if path.name == "values.py":
            continue
        tree = ast.parse(path.read_text())
        syntax = {"literal_data", "parse_fields", "validate", "validate_field", "scalar_matches"}
        for function in (node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)):
            if path.name == "model.py" and function.name in syntax:  # Parse, validate and serialize marker syntax.
                continue
            if (path.name, function.name) == ("choices.py", "contains_fill"):  # Detect the C8a exemption, not knownness.
                continue
            for node in ast.walk(function):
                if not isinstance(node, (ast.Compare, ast.Call)):
                    continue
                if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id == "isinstance"):
                    continue
                markers = {part.id for part in ast.walk(node) if isinstance(part, ast.Name)} & {"Unresolved", "FillValue"}
                if not markers:
                    continue
                violations.append(f"{path}:{node.lineno}")
    assert not violations, violations


@pytest.mark.parametrize(
    "value,known",
    [
        (Unresolved.UNKNOWN, False),
        (FillValue("days"), False),
        ([{"nested": FillValue("days")}], False),
        (None, True),
        ("unknown", True),
        (3, True),
    ],
)
def test_knownness_is_recursive_without_reinterpreting_literals(value: Value, known: bool) -> None:
    assert is_known(value) is known


@pytest.mark.parametrize("shape", SHAPES)
def test_patch_fills_are_admitted_exactly_at_nonidentity_fields(shape: str) -> None:
    """ogy-z5gn: Every declared patch field admits a fill except id, kind and area."""
    fields = {**COMMON, **SHAPES[shape]} if shape in KINDS else SHAPES[shape]
    required = {"id", "kind", "area"} if shape in KINDS else REQUIRED.get(shape, set())
    defaults: dict[str, Value] = {
        "id": "entry",
        "kind": shape if shape in KINDS else "handling",
        "area": "shop",
        "runner": "adapter",
        "chose": "one",
        "call": "flow/launch#steps/wait",
        "reviewed": {"id": "wait"},
        "obligations": [],
        "result": "failure",
        "targets": ["decision/policy"],
    }
    for key in fields:
        base = {name: defaults[name] for name in required}
        if shape == "Entry":
            base["kind"] = "start"
        if shape == "Obligation" and key == "reviewed":
            base["result"] = "flow/launch#outcomes/wait/collect"
        base[key] = {"fill": "answer"}
        parsed = parse_fields(base, shape, patch=True)
        if key in {"id", "kind", "area"}:
            with pytest.raises(ValueError):
                validate(parsed, shape)
        else:
            assert isinstance(parsed[key], FillValue)
            validate(parsed, shape)
            assert literal_data(parsed) == base


@pytest.mark.parametrize("shape,fields", [("common", COMMON), *SHAPES.items()])
def test_schema_text_fields_keep_literal_unknown(shape: str, fields: dict[str, str]) -> None:
    """ogy-iyeb: Every schema text field preserves unknown without a prose-name allowlist."""
    for key, form in fields.items():
        if form not in {"text", "texts"}:
            continue
        value: Value = ["unknown"] if form == "texts" else "unknown"
        record = Record(parse_fields({key: value}, "area" if shape == "common" else shape))
        assert same_literal(record.value(key), value)
        assert (record.strings(key) if form == "texts" else record.text(key)) == value


@pytest.mark.parametrize(
    "shape,key,value,expected",
    [
        ("parameter", "because", ["unknown"], [Unresolved.UNKNOWN]),
        ("parameter", "value", "unknown", Unresolved.UNKNOWN),
        ("parameter", "value", ["unknown"], [Unresolved.UNKNOWN]),
        ("Step", "who", "unknown", Unresolved.UNKNOWN),
        ("Step", "mode", "unknown", Unresolved.UNKNOWN),
        ("Proposal", "chose", "unknown", Unresolved.UNKNOWN),
        ("Outcome", "to", "unknown", Unresolved.UNKNOWN),
    ],
)
def test_schema_unresolved_fields_parse_marker(shape: str, key: str, value: Value, expected: Value) -> None:
    """ogy-iyeb: Reasons, references, parameter values and picks retain typed holes."""
    assert same_literal(Record(parse_fields({key: value}, shape)).value(key), expected)


@pytest.mark.parametrize(
    "left,right,equal",
    [
        (True, 1, False),
        (1, 1.0, False),
        (False, 0.0, False),
        (0.0, -0.0, False),
        (float("nan"), float("nan"), True),
        (float("inf"), float("inf"), True),
        (float("-inf"), float("-inf"), True),
        (float("inf"), float("-inf"), False),
        (float("nan"), "nan", False),
        (float("inf"), "inf", False),
        (float("-inf"), "-inf", False),
        ({"value": [float("nan")]}, {"value": [float("nan")]}, True),
        ({"value": [float("inf")]}, {"value": ["inf"]}, False),
        ({"value": [0.0]}, {"value": [-0.0]}, False),
        ([True], [1], False),
        ({"a": [{"b": 1}]}, {"a": [{"b": 1.0}]}, False),
        ({"a": 1, "b": [True, None]}, {"b": [True, None], "a": 1}, True),
        ([1, 2], [2, 1], False),
        ({"a": None}, {}, False),
        (Unresolved.UNKNOWN, "unknown", False),
        (Unresolved.MISSING, None, False),
    ],
)
def test_literal_comparison_preserves_types(left: Value, right: Value, equal: bool) -> None:
    """Given nested literals, equality preserves every scalar type and list position."""
    assert same_literal(left, right) is equal
    assert same_literal(right, left) is equal
    assert (Record({"value": left}) == Record({"value": right})) is equal
    assert (fingerprint(left) == fingerprint(right)) is equal


def test_missing_and_unknown_are_not_strings_or_null() -> None:
    record = Record({**parse_fields({"chose": "unknown"}, "Proposal"), "value": None})
    assert record.value("chose") is Unresolved.UNKNOWN
    assert record.value("absent") is Unresolved.MISSING
    assert record.value("value") is None
    assert not isinstance(record.value("chose"), str)
    assert not isinstance(record.value("absent"), str)
    with pytest.raises(ValueError, match="omit the field"):
        literal_data(record.value("absent"))


@pytest.mark.parametrize("pick", [None, "unknown", True, 1])
def test_unresolved_or_nontext_pick_never_selects_an_option(pick: Value) -> None:
    """Given an absent, unresolved or nontext pick, no local option supplies authority."""
    record = Record(
        parse_fields({"proposal": {} if pick is None else {"chose": pick}, "options": [{"id": "unknown"}, {"id": "one"}]}, "decision")
    )
    assert not record.selected()


@pytest.mark.parametrize("count", [1, 2])
def test_known_pick_requires_one_option(count: int) -> None:
    """Given a known pick, only one matching option can activate its effects."""
    record = Record({"proposal": {"chose": "one"}, "options": [{"id": "one"}] * count})
    assert len(record.selected()) == (1 if count == 1 else 0)


@pytest.mark.parametrize("shape,field", [("term", "avoid"), ("parameter", "because"), ("decision", "uses"), ("parameter", "value")])
@pytest.mark.parametrize("typed", [False, True])
def test_list_schema_distinguishes_prose_from_semantic_unknowns(shape, field, typed):
    """ogy-ul5v round 4: A typed unknown is valid only in an unknown-admitting list."""
    data: dict[str, Value] = {"kind": shape, "id": "t", "area": "work", field: [Unresolved.UNKNOWN] if typed else ["unknown"]}
    if shape == "term" and typed:
        with pytest.raises(ValueError, match="expected texts"):
            validate(data, shape)
        assert any(f.check == "R1" for f in check(Snapshot(entries={"term/t": Record(data)})))
    else:
        validate(data, shape)
        parsed = Record(parse_fields(data, shape))
        assert parsed.value(field) == (["unknown"] if shape == "term" else [Unresolved.UNKNOWN])


@pytest.mark.parametrize("effect", [False, True])
def test_prose_list_unknowns_refuse_before_staging_and_literal_prose_round_trips(tmp_path, monkeypatch, effect):
    """ogy-ul5v round 4 B1: Prose lists cannot lose typed meaning or change approval findings on reload."""
    values: tuple[Value, ...] = (["unknown"], [Unresolved.UNKNOWN])
    for index, avoid in enumerate(values):
        root = tmp_path / str(index) / "entries"
        any_yaml.replace(base_path(root), {"format": "ogy-v3", "constitution": "area/constitution"})
        any_yaml.replace(root / "term/t.yml", {"kind": "term", "id": "t", "area": "work", "avoid": ["unknown"]})
        any_yaml.replace(
            root / "decision/approval.yml",
            {
                "kind": "decision",
                "id": "approval",
                "area": "work",
                "options": [{"id": "keep", "sets": {"term/t": {"avoid": ["unknown"]}}}],
            },
        )
        write_answer(root, "decision/approval", "keep")
        source = read_baseline(root)
        source.snapshot.approval_claims = (ApprovalClaim("term/t", (("avoid",),)),)
        address = "decision/proposed" if effect else "term/new"
        content: dict[str, Value] = {"area": "work", "avoid": avoid}
        if effect:
            content = {"area": "work", "options": [{"id": "edit", "sets": {"term/t": {"avoid": avoid}}}], "proposal": {"chose": "edit"}}
        batch: Value = {"members": [{"address": address, "create": content}], "inspection": {"absent": [address]}}
        result = preview_batch(source.snapshot, batch)
        if index == 0:
            assert result.can_save and result.snapshot is not None
            saved = save_batch(root, source, batch)
            assert saved.can_save and saved.snapshot is not None
            assert saved.snapshot.entries == result.snapshot.entries
            assert not [f for f in result.findings if f.check in {"R1", "C10a"}]
            assert not [f for f in check(load(root)) if f.check == "R1"]
        else:
            assert result.snapshot is None and any(f.check == "R1" for f in result.findings)

            def no_staging(*_args: object, **_kwargs: object) -> None:
                pytest.fail("invalid typed prose reached staging")

            with monkeypatch.context() as blocked:
                blocked.setattr("ogy.write.writer.stage_candidate", no_staging)
                refused = save_batch(root, source, batch)
            assert refused.snapshot is None and any(f.check == "R1" for f in refused.findings)
