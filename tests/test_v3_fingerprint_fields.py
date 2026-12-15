"""ogy-2aeb: every field and link of every kind changes the entry fingerprint (v1 bug ogy-xdtq: a link-only put kept it)."""

from copy import deepcopy
lazy from collections.abc import Callable

import pytest

from ogy.v3.fingerprints import fingerprint
from ogy.v3.model import Record
from ogy.v3.records import record_data
from ogy.v3.schema import COMMON, KINDS, SHAPES, Reference
from ogy.v3.values import FillValue, Unresolved, Value

Path = tuple[str | int, ...]
Seen = set[tuple[str, str]]
SKIPPED_SHAPES = {"Answer"}


def fields_of(shape: str) -> dict[str, str]:
    return {**COMMON, **SHAPES[shape]} if shape in KINDS else dict(SHAPES[shape])


SCALARS: dict[str, Value] = {"id": "alpha", "text": "alpha", "text?": "alpha", "texts": ["alpha"], "bool": True, "value": [5, 6]}


def reference_sample(form: Reference) -> Value:
    tag = form.partition(":")[0]
    fixed: dict[str, Value] = {
        "patches": {
            "parameter/limit": {"value": FillValue("n"), "unit": "days"},
            "parameter/grace": None,
            "decision/other": {"uses": ["parameter/x", "parameter/y"], "says": None},
        },
        "reason": ["pain/need", "decision/why"],
        "links-or": ["silence", "flow/known#outcomes/wait/done"],
        "link-or": "flow/known#outcomes/wait/done",
    }
    link: Value = ["term/known#facts/one", "term/other#states/two"] if form.multiple else "term/known#facts/one"
    return fixed.get(tag, link)


def sample(form: str, seen: Seen, tag: str) -> Value:
    """A filled value of a field's form; every shape field it fills is recorded in `seen`."""
    if isinstance(form, Reference):
        return reference_sample(form)
    if form in SCALARS:
        return deepcopy(SCALARS[form])
    if form.startswith("enum:"):
        return next(item for item in form[5:].split(",") if item != "unknown")
    if form.startswith(("list:", "map:")):
        inner = sample(form.partition(":")[2], seen, tag)
        return [inner] if form.startswith("list") else {"name": inner}
    if form == "Destination":  # exactly one tag is valid: each tag is walked inside the entry in its own run
        seen.add((form, tag))
        return {tag: "flow/known#steps/one"}
    return filled(form, seen, tag)


def filled(shape: str, seen: Seen, tag: str) -> dict[str, Value]:
    result: dict[str, Value] = {}
    for field, form in fields_of(shape).items():
        seen.add((shape, field))
        result[field] = sample(form, seen, tag)
    return result


def entry_data(kind: str, seen: Seen, tag: str = "complete") -> dict[str, Value]:
    data = filled(kind, seen, tag)
    data.update({"kind": kind, "id": "alpha", "area": "shop"})
    return data


def paths(value: Value, here: Path = ()) -> list[Path]:
    found: list[Path] = [here] if here else []
    if isinstance(value, dict):
        for key, item in value.items():
            found += paths(item, (*here, key))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found += paths(item, (*here, index))
    return found


def at(value: Value, path: Path) -> Value:
    for step in path:
        value = value[step]  # type: ignore[index]
    return value


CHANGES: dict[type, Callable[[Value], Value]] = {
    FillValue: lambda value: FillValue(f"{value.name}-changed"),  # type: ignore[union-attr]
    bool: lambda value: not value,
    int: lambda value: value + 1,  # type: ignore[operator]
    str: lambda value: value + "-changed",  # type: ignore[operator]
    list: lambda value: [*value, "added"],  # type: ignore[misc]
    dict: lambda value: {**value, "added": "added"},  # type: ignore[dict-item]
}


def changed(value: Value) -> Value:
    return CHANGES.get(type(value), lambda _: "changed")(value)


def edits(data: dict[str, Value]) -> list[tuple[str, dict[str, Value]]]:
    """Every single change of one field, link or nested leaf: its value changed, the field dropped, or set to unknown."""
    result: list[tuple[str, dict[str, Value]]] = []
    for path in paths(data):
        label = "/".join(str(step) for step in path)
        parent = at(data, path[:-1]) if len(path) > 1 else data
        for how, new in (("change", changed(at(data, path))), ("unknown", Unresolved.UNKNOWN)):
            copy = deepcopy(data)
            target = at(copy, path[:-1]) if len(path) > 1 else copy
            target[path[-1]] = new  # type: ignore[index]
            result.append((f"{how} {label}", copy))
        if isinstance(parent, dict):
            copy = deepcopy(data)
            target = at(copy, path[:-1]) if len(path) > 1 else copy
            target[f"{path[-1]}-renamed"] = target.pop(path[-1])  # type: ignore[union-attr,operator]
            result.append((f"rename {label}", copy))
            copy = deepcopy(data)
            target = at(copy, path[:-1]) if len(path) > 1 else copy
            del target[path[-1]]  # type: ignore[arg-type]
            result.append((f"drop {label}", copy))
    return result


def insensitive(digest: Callable[[Value], str], data: dict[str, Value]) -> list[str]:
    base = digest(data)
    return [label for label, edited in edits(data) if digest(edited) == base]


def collisions(digest: Callable[[Value], str], data: dict[str, Value]) -> list[str]:
    """Different edits of one field, link or leaf (changed, unknown, renamed, dropped) must not share a fingerprint."""
    seen: dict[str, str] = {}
    found: list[str] = []
    for label, edited in edits(data):
        key = f"{label.partition(' ')[2]}|{digest(edited)}"
        if key in seen:
            found.append(f"{seen[key]} = {label}")
        seen[key] = label
    return found


def stored_fingerprint(data: Value) -> str:
    """The production path: the data becomes a record, is serialized, then fingerprinted."""
    assert isinstance(data, dict)
    return fingerprint(record_data(Record(data)))


@pytest.mark.parametrize("tag", SHAPES["Destination"])
@pytest.mark.parametrize("kind", KINDS)
def test_every_field_and_link_changes_the_fingerprint(kind, tag):
    data = entry_data(kind, set(), tag)
    assert insensitive(stored_fingerprint, data) == []
    assert collisions(stored_fingerprint, data) == []


@pytest.mark.parametrize("value", [5, "five", True])
def test_a_scalar_parameter_value_changes_the_fingerprint(value):
    data = entry_data("parameter", set())
    data["value"] = value
    assert insensitive(stored_fingerprint, data) == []
    assert collisions(stored_fingerprint, data) == []


def test_the_walk_fills_every_field_of_every_kind_and_nested_shape():
    seen: Seen = set()
    for kind in KINDS:
        for tag in SHAPES["Destination"]:
            entry_data(kind, seen, tag)
    wanted = {(shape, field) for shape in SHAPES if shape not in SKIPPED_SHAPES for field in fields_of(shape)}
    assert wanted - seen == set(), "a field no kind's sample fills is never walked"


def test_the_walk_catches_a_fingerprint_that_ignores_links():
    data = entry_data("decision", set())

    def ignores_links(value: Value) -> str:
        assert isinstance(value, dict)
        return fingerprint({key: item for key, item in value.items() if key not in {"applies_to", "because", "uses"}})

    assert {"change applies_to", "change because", "change uses"} <= set(insensitive(ignores_links, data))


def test_the_walk_catches_a_fingerprint_that_ignores_a_patch_target_address():
    data = entry_data("decision", set())

    def values_only(value: Value) -> str:
        assert isinstance(value, dict)
        clean = deepcopy(value)
        options = clean.get("options")
        for option in options if isinstance(options, list) else []:
            if isinstance(option, dict) and isinstance(option.get("sets"), dict):
                option["sets"] = sorted(option["sets"].values(), key=repr)
        return fingerprint(clean)

    assert any(label.startswith("rename options/0/sets/parameter/limit") for label in insensitive(values_only, data))
