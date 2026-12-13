"""Literal identity and unresolved values (ogy-oxop, ogy-oh0h)."""

import ast
from pathlib import Path

import pytest

from ogy.v3.model import COMMON, SHAPES, Record, Unresolved, Value, literal_data, parse_fields, same_literal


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
