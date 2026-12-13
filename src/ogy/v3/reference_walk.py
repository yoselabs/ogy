"""Schema-typed reference traversal for entries, options and sparse patches."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from ogy.v3.model import COMMON, KINDS, SHAPES, Record, reference_form, text_matches
from ogy.v3.records import thaw_value
from ogy.v3.schema import Reference, ReferenceRole
from ogy.v3.values import Value, is_known

if TYPE_CHECKING:
    from collections.abc import Iterator


@dataclass(frozen=True)
class Link:
    target: str
    kinds: tuple[str, ...]
    part: str = ""
    parent: str = ""
    patch_target: bool = False
    implicit_area: bool = False
    field_path: str = ""
    occurrence: tuple[str | int, ...] = ()
    role: ReferenceRole = "reference"


def references(value: str | list[str]) -> Iterator[str]:
    """Select addresses from explicit diagnostic fields, never from entry text."""
    if isinstance(value, str):
        base, _, part = value.partition("#")
        kind, slash, identity = base.partition("/")
        parts_valid = all(text_matches(piece, "id") for piece in part.split("/")) if "#" in value else True
        if kind in KINDS and slash and text_matches(identity, "id") and parts_valid:
            yield value
    elif isinstance(value, list):
        for item in value:
            yield from references(item)


def field_link(record: Record, form: Reference, target: str, *, owner: str) -> Link:
    if form.role == "area":
        return Link(f"area/{target}", ("area",), implicit_area=True, role=form.role)
    kinds, part = form.sources[record.text("kind")] if form.sources else (form.kinds or KINDS, form.part)
    return Link(target, kinds, part, owner if form.parent else "", role=form.role)


def field_links(record: Record, key: str, form: Reference, owner: str, *, historical: bool) -> Iterator[Link]:
    value = record.value(key)
    targets = value if form.multiple and isinstance(value, list) else [value]
    for index, target in enumerate(targets):
        if not isinstance(target, str) or not target or target in form.alternatives:
            continue
        path = f"{key}[{index}]" if form.multiple else key
        link = Link(target, KINDS, role=form.role) if historical and form.role != "area" else field_link(record, form, target, owner=owner)
        yield replace(link, field_path=path, occurrence=(key, index) if form.multiple else (key,))


def field_value(record: Record, shape: str, key: str) -> Value:
    if shape == "decision" and key == "options":
        return []
    return thaw_value(record.sets()) if shape == "Option" and key == "sets" else record.value(key)


def walk(
    record: Record,
    shape: str,
    owner: str,
    subject: str,
    *,
    historical: bool = False,
    path: str = "",
    occurrence: tuple[str | int, ...] = (),
) -> Iterator[tuple[str, Link]]:
    """Extract declared references, preserving each occurrence and its patch role."""
    fields = {**COMMON, **SHAPES[shape]} if shape in KINDS else SHAPES[shape]
    for key, form in fields.items():
        value = field_value(record, shape, key)
        if (not record.has(key)) or value is None or (not isinstance(value, (list, dict)) and not is_known(value)):
            continue
        if (reference_form(form) or form == "patches") and not isinstance(form, Reference):
            message = f"{shape}.{key}: reference form needs a schema descriptor"
            raise TypeError(message)
        if isinstance(form, Reference) and form.role != "patch":
            yield from (
                (subject, replace(link, field_path=f"{path}{link.field_path}", occurrence=(*occurrence, *link.occurrence)))
                for link in field_links(record, key, form, owner, historical=historical)
            )
        elif form.startswith("list:"):
            parts = record.options() if shape == "decision" and key == "options" else record.records(key)
            for index, part in enumerate(parts):
                identity = part.text("id")
                local = f"{subject}/{key}/{identity}" if "#" in subject else f"{owner}#{key}/{identity}"
                if key == "outcomes" and not historical:
                    local = f"{owner}#outcomes/{record.text('id')}/{identity}"
                field_path = f"{key}/{identity}" if "id" in part.data else f"{key}[{index}]"
                yield from walk(
                    part,
                    form.split(":")[1],
                    owner,
                    local,
                    historical=historical,
                    path=f"{path}{field_path}.",
                    occurrence=(*occurrence, key, identity if "id" in part.data else index),
                )
        elif form.startswith("map:"):
            for identity, part in record.mapping(key).items():
                yield from walk(
                    part,
                    form.split(":")[1],
                    owner,
                    f"{owner}#{key}/{identity}",
                    historical=historical,
                    path=f"{path}{key}/{identity}.",
                    occurrence=(*occurrence, key, identity),
                )
        elif form in SHAPES:
            # Evidence keeps resolvable addresses without imposing today's typed constraints.
            yield from walk(
                record.child(key),
                form,
                owner,
                subject,
                historical=historical or key == "reviewed",
                path=f"{path}{key}.",
                occurrence=(*occurrence, key),
            )
        elif isinstance(form, Reference) and form.role == "patch":
            yield from patch_links(value, subject, form, path=f"{path}{key}.", occurrence=(*occurrence, key))


def patch_links(
    patches: Value, subject: str, form: Reference, *, path: str = "", occurrence: tuple[str | int, ...] = ()
) -> Iterator[tuple[str, Link]]:
    if not isinstance(patches, dict):
        return
    for target, patch in patches.items():
        yield (
            subject,
            Link(target, KINDS, patch_target=True, field_path=f"{path}{target}", occurrence=(*occurrence, target), role=form.role),
        )
        if isinstance(patch, dict) and target.split("/")[0] in KINDS:
            yield from walk(Record(patch), target.split("/")[0], target, subject, path=f"{path}{target}.", occurrence=(*occurrence, target))
