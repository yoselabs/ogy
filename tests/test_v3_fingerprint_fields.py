"""ogy-2aeb: every field and link of every kind changes the entry fingerprint (v1 bug ogy-xdtq: a link-only put kept it)."""

from copy import deepcopy
lazy from collections.abc import Callable

import pytest

from ogy.v3.fingerprints import fingerprint
from ogy.v3.model import Record
from ogy.v3.records import record_data
from ogy.v3.schema import COMMON, KINDS, SHAPES, Reference
lazy from ogy.v3.values import Value

Path = tuple[str | int, ...]
Seen = set[tuple[str, str]]
SKIPPED_SHAPES = {"Answer"}


def fields_of(shape: str) -> dict[str, str]:
    return {**COMMON, **SHAPES[shape]} if shape in KINDS else dict(SHAPES[shape])


SCALARS: dict[str, Value] = {"id": "alpha", "text": "alpha", "text?": "alpha", "texts": ["alpha"], "bool": True, "value": 5}


def reference_sample(form: Reference) -> Value:
    tag = form.partition(":")[0]
    fixed: dict[str, Value] = {
        "patches": {"parameter/limit": {"value": 1}},
        "reason": ["pain/need"],
        "links-or": ["failure"],
        "link-or": "failure",
    }
    link: Value = ["term/known"] if form.multiple else "term/known"
    return fixed.get(tag, link)


def sample(form: str, seen: Seen) -> Value:
    """A filled value of a field's form; every shape field it fills is recorded in `seen`."""
    if isinstance(form, Reference):
        return reference_sample(form)
    if form in SCALARS:
        return deepcopy(SCALARS[form])
    if form.startswith("enum:"):
        return next(item for item in form[5:].split(",") if item != "unknown")
    if form.startswith(("list:", "map:")):
        inner = sample(form.partition(":")[2], seen)
        return [inner] if form.startswith("list") else {"name": inner}
    if form == "Destination":  # exactly one tag is valid; the other tags are walked in their own test
        seen.update((form, tag) for tag in SHAPES[form])
        return {"complete": "done"}
    return filled(form, seen)


def filled(shape: str, seen: Seen) -> dict[str, Value]:
    result: dict[str, Value] = {}
    for field, form in fields_of(shape).items():
        seen.add((shape, field))
        result[field] = sample(form, seen)
    return result


def entry_data(kind: str, seen: Seen) -> dict[str, Value]:
    data = filled(kind, seen)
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


def changed(value: Value) -> Value:
    if isinstance(value, bool):
        return not value
    if isinstance(value, int):
        return value + 1
    if isinstance(value, str):
        return value + "-changed"
    if isinstance(value, list):
        return [*value, "added"]
    if isinstance(value, dict):
        return {**value, "added": "added"}
    return "changed"


def edits(data: dict[str, Value]) -> list[tuple[str, dict[str, Value]]]:
    """Every single change of one field, link or nested leaf: its value changed, the field dropped, or set to unknown."""
    result: list[tuple[str, dict[str, Value]]] = []
    for path in paths(data):
        label = "/".join(str(step) for step in path)
        parent = at(data, path[:-1]) if len(path) > 1 else data
        for how, new in (("change", changed(at(data, path))), ("unknown", "unknown")):
            copy = deepcopy(data)
            target = at(copy, path[:-1]) if len(path) > 1 else copy
            target[path[-1]] = new  # type: ignore[index]
            result.append((f"{how} {label}", copy))
        if isinstance(parent, dict):
            copy = deepcopy(data)
            target = at(copy, path[:-1]) if len(path) > 1 else copy
            del target[path[-1]]  # type: ignore[arg-type]
            result.append((f"drop {label}", copy))
    return result


def insensitive(digest: Callable[[Value], str], data: dict[str, Value]) -> list[str]:
    base = digest(data)
    return [label for label, edited in edits(data) if digest(edited) == base]


@pytest.mark.parametrize("kind", KINDS)
def test_every_field_and_link_changes_the_fingerprint(kind):
    data = entry_data(kind, set())
    assert insensitive(fingerprint, record_data(Record(data))) == []


def test_the_walk_fills_every_field_of_every_kind_and_nested_shape():
    seen: Seen = set()
    for kind in KINDS:
        entry_data(kind, seen)
    wanted = {(shape, field) for shape in SHAPES if shape not in SKIPPED_SHAPES for field in fields_of(shape)}
    assert wanted - seen == set(), "a field no kind's sample fills is never walked"


@pytest.mark.parametrize("tag", SHAPES["Destination"])
def test_every_destination_tag_changes_the_fingerprint(tag):
    assert insensitive(fingerprint, {tag: "alpha"}) == []


def test_the_walk_catches_a_fingerprint_that_ignores_links():
    data = entry_data("decision", set())

    def ignores_links(value: Value) -> str:
        assert isinstance(value, dict)
        return fingerprint({key: item for key, item in value.items() if key not in {"applies_to", "because", "uses"}})

    assert {"change applies_to", "change because", "change uses"} <= set(insensitive(ignores_links, data))
