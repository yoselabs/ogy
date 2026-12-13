"""Literal identity and unresolved values (ogy-oxop, ogy-oh0h)."""

import ast
from pathlib import Path

import pytest

from ogy.v3.model import COMMON, KINDS, REQUIRED, SHAPES, Record, Unresolved, Value, literal_data, parse_fields, same_literal, validate
from ogy.v3.values import FillValue, is_known


def sets_reads(tree: ast.AST) -> list[int]:
    """ogy-kq1l: Explicit sets reads belong only to Record.sets."""
    violations = []
    readers = {"get", "pop", "setdefault", "__getitem__", "value", "child", "mapping", "records", "strings", "text", "flag"}
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in readers
            and any(isinstance(arg, ast.Constant) and arg.value == "sets" for arg in node.args)
        ):
            violations.append(node.lineno)
        if (
            isinstance(node, ast.Subscript)
            and isinstance(node.ctx, ast.Load)
            and isinstance(node.slice, ast.Constant)
            and node.slice.value == "sets"
        ):
            violations.append(node.lineno)
    return violations


def test_only_typed_accessor_reads_option_sets():
    violations = []
    for path in Path("src/ogy/v3").rglob("*.py"):
        tree = ast.parse(path.read_text())
        if path.name == "model.py":
            record = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "Record")
            record.body = [node for node in record.body if not (isinstance(node, ast.FunctionDef) and node.name == "sets")]
        violations.extend(f"{path}:{line}" for line in sets_reads(tree))
    assert not violations, violations


@pytest.mark.parametrize("read", ['option.child("sets")', 'option.value("sets")', 'option.data.get("sets", {})', 'option.data["sets"]'])
def test_sets_guard_detects_bypasses(read):
    assert sets_reads(ast.parse(read)) == [1]


@pytest.mark.parametrize("value", [FillValue("duration"), Unresolved.UNKNOWN, Unresolved.MISSING, None, {}])
def test_sets_accessor_preserves_typed_whole_value(value):
    assert same_literal(Record({"sets": value}).sets(), value)
    assert Record({}).sets() == {}


def test_only_parser_compares_raw_unknown() -> None:
    """ogy-iyeb: All v3 consumers use typed values, including prose and collections."""
    violations = []
    for path in Path("src/ogy/v3").rglob("*.py"):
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
    for path in Path("src/ogy/v3").rglob("*.py"):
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
                if (
                    (path.name, function.name) == ("evidence.py", "input_binding")
                    and isinstance(node, ast.Compare)
                    and any(isinstance(part, ast.Attribute) and part.attr == "MISSING" for part in ast.walk(node))
                ):  # Missing input selection has a declared empty default.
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
        ("Answer", "chose", "unknown", Unresolved.UNKNOWN),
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


def test_missing_and_unknown_are_not_strings_or_null() -> None:
    record = Record({**parse_fields({"chose": "unknown"}, "Answer"), "value": None})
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
        parse_fields({"answer": {} if pick is None else {"chose": pick}, "options": [{"id": "unknown"}, {"id": "one"}]}, "decision")
    )
    assert not record.selected()


@pytest.mark.parametrize("count", [1, 2])
def test_known_pick_requires_one_option(count: int) -> None:
    """Given a known pick, only one matching option can activate its effects."""
    record = Record({"answer": {"chose": "one"}, "options": [{"id": "one"}] * count})
    assert len(record.selected()) == (1 if count == 1 else 0)
