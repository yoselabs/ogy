"""The v3 entry envelope and nested record shapes; unknown semantics remain drafts."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import ClassVar, Never

from ogy.v3.schema import COMMON, KINDS, REQUIRED, SHAPES
from ogy.v3.values import FillValue, Unresolved, Value, fill_marker, is_known, same_literal


def literal_data(value: Value) -> Value:
    """Render unresolved markers while preserving prose and deletion null."""
    if isinstance(value, FillValue):
        return {"fill": value.name}
    if value is Unresolved.UNKNOWN:
        return "unknown"
    if value is Unresolved.MISSING:
        message = "absence has no literal representation; omit the field"
        raise ValueError(message)
    if isinstance(value, dict):
        return {key: literal_data(item) for key, item in value.items()}
    if isinstance(value, list):
        return [literal_data(item) for item in value]
    return value


@dataclass(frozen=True, eq=False)
class Record:
    data: dict[str, Value]
    __hash__: ClassVar[None] = None

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Record) and same_literal(self.data, other.data)

    def value(self, key: str) -> Value:
        return self.data.get(key, Unresolved.MISSING)

    def sets(self) -> Value:
        """Read option effects without erasing an unresolved whole-map value."""
        return self.data.get("sets", {})

    def text(self, key: str, default: str = "") -> str:
        value = self.value(key)
        return value if isinstance(value, str) else default

    def flag(self, key: str) -> bool:
        return self.data.get(key) is True

    def strings(self, key: str) -> list[str]:
        value = self.data.get(key, [])
        return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []

    def records(self, key: str) -> list[Record]:
        value = self.data.get(key, [])
        return [Record(item) for item in value if isinstance(item, dict)] if isinstance(value, list) else []

    def mapping(self, key: str) -> dict[str, Record]:
        value = self.data.get(key, {})
        return {name: Record(item) for name, item in value.items() if isinstance(item, dict)} if isinstance(value, dict) else {}

    def child(self, key: str) -> Record:
        value = self.data.get(key, {})
        return Record(value if isinstance(value, dict) else {})

    def selected(self, field: str = "answer") -> list[Record]:
        chosen = self.child(field).value("chose")
        if not isinstance(chosen, str) or not chosen:
            return []
        options = [option for option in self.records("options") if same_literal(option.value("id"), chosen)]
        return options if len(options) == 1 else []

    def patched(self, patch: Record) -> Record:
        data = dict(self.data)
        for key, value in patch.data.items():
            if value is None:
                data.pop(key, None)
            elif isinstance(value, dict):
                data[key] = self.child(key).patched(Record(value)).data
            else:
                data[key] = value
        return Record(data)

    @property
    def address(self) -> str:
        return f"{self.text('kind')}/{self.text('id')}"


@dataclass(frozen=True)
class RecordedEvidence:
    bindings: Record
    result: str

    def __post_init__(self) -> None:
        data = {key: Unresolved.UNKNOWN if same_literal(value, "unknown") else deepcopy(value) for key, value in self.bindings.data.items()}
        object.__setattr__(self, "bindings", Record(data))


@dataclass(frozen=True)
class EvidenceClaim:
    """Select one declared contract and the recorded result claimed for it."""

    host: str
    contract: int
    recorded: RecordedEvidence | None = None


@dataclass(frozen=True)
class ApprovalClaim:
    """Request approval of the current content at entry-root mapping paths."""

    target: str
    fields: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class Supersession:
    answer: str
    target: str
    fields: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class EffectiveAnswer:
    """Trusted in-memory reviewed content, pending durable history projection."""

    id: str
    decision: str
    option: Record
    supersedes: tuple[Supersession, ...] = ()
    effective: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "option", Record(parse_fields(deepcopy(self.option.data), "Option")))


class ShapeError(ValueError):
    def __init__(self, message: str, path: str = "") -> None:
        super().__init__(message)
        self.field_path = path.removeprefix("entry.")


def shape_error(message: str, path: str = "") -> Never:
    raise ShapeError(message, path)


def validate_entry(data: Value, address: str = "") -> Record:
    if not isinstance(data, dict) or not isinstance(data.get("kind"), str) or data.get("kind") not in KINDS:
        shape_error("expected entry mapping with a known kind")
    entry = Record(data)
    validate(data, entry.text("kind"))
    if address and address != entry.address:
        shape_error(f"address must match identity {entry.address}")
    return Record(parse_fields(data, entry.text("kind")))


def reference_form(form: str) -> bool:
    return form.partition(":")[0] in {"link", "links", "link-or", "links-or", "reason"}


def admits_unknown(form: str) -> bool:
    """A question-mark suffix explicitly admits the unresolved marker alongside a scalar."""
    return (
        form.endswith("?")
        or reference_form(form)
        or form in {"value", "Destination"}
        or (form.startswith("enum:") and "unknown" in form[5:].split(","))
    )


def parse_fields(data: dict[str, Value], shape: str, *, patch: bool = False) -> dict[str, Value]:
    """Keep prose and deletion null literal; parse unresolved semantic fields at load."""
    fields = {**COMMON, **SHAPES[shape]} if shape in KINDS else SHAPES[shape]
    parsed = dict(data)
    for key, value in data.items():
        form = fields.get(key, "")
        if (patch or form == "patches") and form and key not in {"id", "kind", "area"} and (marker := fill_marker(value)) is not None:
            parsed[key] = marker
        elif admits_unknown(form) and same_literal(value, "unknown"):
            parsed[key] = Unresolved.UNKNOWN
        elif isinstance(value, dict) and form in SHAPES:
            parsed[key] = parse_fields(value, form, patch=patch)
        elif isinstance(value, list) and form.startswith("list:"):
            parsed[key] = [parse_fields(item, form[5:], patch=patch) if isinstance(item, dict) else item for item in value]
        elif isinstance(value, dict) and form.startswith("map:"):
            parsed[key] = {
                name: parse_fields(item, form[4:], patch=patch) if isinstance(item, dict) else item for name, item in value.items()
            }
        elif isinstance(value, dict) and form == "patches":
            parsed[key] = {
                target: parse_fields(item, target.split("/")[0], patch=True)
                if isinstance(item, dict) and target.split("/")[0] in KINDS
                else item
                for target, item in value.items()
            }
        elif isinstance(value, list) and admits_unknown(form):
            parsed[key] = [Unresolved.UNKNOWN if same_literal(item, "unknown") else item for item in value]
    return parsed


def validate(value: Value, shape: str, path: str = "entry") -> None:
    if shape == "Destination" and (value is Unresolved.UNKNOWN or same_literal(value, "unknown")):
        return
    if not isinstance(value, dict):
        shape_error(f"{path}: expected {shape} mapping", path)
        return
    fields = {**COMMON, **SHAPES[shape]} if shape in KINDS else SHAPES[shape]
    required = {"id", "kind", "area"} if shape in KINDS else REQUIRED.get(shape, set())
    for key in sorted(required - value.keys()):
        shape_error(f"{path}.{key}: missing required field", f"{path}.{key}")
    for key, item in value.items():
        if key not in fields:
            shape_error(f"{path}.{key}: unknown field")
        validate_field(item, fields[key], f"{path}.{key}", identity=key in {"id", "kind", "area"})
    if shape == "Option" and value.get("id") in ("unknown", Unresolved.UNKNOWN):
        shape_error(f"{path}.id: unknown is a reserved option id", f"{path}.id")
    if shape == "Destination" and len(value) != 1:
        shape_error(f"{path}: destination needs exactly one tag")
    if shape == "Grant" and not value.get("targets"):
        shape_error(f"{path}.targets: grant needs at least one decision or area")
    if shape == "Obligation":
        validate_obligation(Record(value), path)
    if shape == "Contract" and "runner" in value and is_known(value["runner"]) and not Record(value).text("runner").strip():
        shape_error(f"{path}.runner: expected non-blank runner", f"{path}.runner")


def validate_obligation(record: Record, path: str) -> None:
    if not is_known(record.value("result")):
        return
    result = record.text("result")
    base, _, part = result.partition("#outcomes/")
    completion = (
        base.startswith("flow/")
        and text_matches(base.removeprefix("flow/"), "id")
        and len(part.split("/")) == 2
        and all(text_matches(name, "id") for name in part.split("/"))
    )
    allowed = {"handling": {"failure", "silence"}, "description": {"results"}, "timing": {"silence"}}
    if result not in allowed[record.text("kind")] and not (completion and record.text("kind") != "timing"):
        shape_error(f"{path}.result: invalid result for {record.text('kind')} obligation")
    if completion != ("reviewed" in record.data):
        shape_error(f"{path}.reviewed: required only for a completion obligation")


def validate_field(value: Value, form: str, path: str, *, identity: bool = False) -> None:
    if identity and (isinstance(value, FillValue) or fill_marker(value) is not None):
        shape_error(f"{path}: identity cannot be a fill-in", path)
    if isinstance(value, FillValue) and form != "id":
        return
    if form == "patches" and fill_marker(value) is not None:
        return
    if form in SHAPES:
        validate(value, form, path)
    elif form.startswith(("list:", "map:")):
        validate_collection(value, form, path)
    elif form == "patches":
        validate_patches(value, path)
    elif not scalar_matches(value, form):
        shape_error(f"{path}: expected {form}", path)


def scalar_matches(value: Value, form: str) -> bool:
    if value is Unresolved.UNKNOWN:
        if not admits_unknown(form):
            return False
        value = "unknown"
    form = form.removesuffix("?")
    if reference_form(form) and form != "reason":
        form = "texts" if form.startswith("links") else "text"
    if form == "bool":
        return isinstance(value, bool)
    if form in {"text", "id"} or form.startswith("enum:"):
        return isinstance(value, str) and text_matches(value, form)
    if form == "reason" and same_literal(value, "unknown"):
        return True
    if form in {"texts", "reason"}:
        return isinstance(value, list) and all(isinstance(item, str) or item is Unresolved.UNKNOWN for item in value)
    return form == "value" and (
        isinstance(value, (str, int, float, bool))
        or (isinstance(value, list) and all(isinstance(item, (str, int, float, bool)) or item is Unresolved.UNKNOWN for item in value))
    )


def text_matches(value: str, form: str) -> bool:
    if form == "id":
        return bool(value) and all(char.isalnum() or char in "-_" for char in value)
    return not form.startswith("enum:") or value in form[5:].split(",")


def validate_collection(value: Value, form: str, path: str) -> None:
    group, shape = form.split(":")
    if group == "list" and isinstance(value, list):
        seen: set[str] = set()
        for index, item in enumerate(value):
            validate(item, shape, f"{path}[{index}]")
            if isinstance(item, dict) and isinstance(item.get("id"), str):
                identity = item["id"]
                if identity in seen:
                    shape_error(f"{path}: duplicate local id {identity}")
                seen.add(identity)
    elif group == "map" and isinstance(value, dict):
        for key, item in value.items():
            validate_field(key, "id", path)
            validate(item, shape, f"{path}/{key}")
    else:
        shape_error(f"{path}: expected {group}", path)


def validate_patches(value: Value, path: str) -> None:
    if not isinstance(value, dict):
        shape_error(f"{path}: expected patch map")
        return
    for target, patch in value.items():
        kind, slash, identity = target.partition("/")
        if kind not in KINDS or not slash or not text_matches(identity, "id"):
            shape_error(f"{path}: invalid patch target {target}", f"{path}.{target}")
        if patch is None:
            continue
        if not isinstance(patch, dict):
            shape_error(f"{path}.{target}: expected sparse patch or null")
            continue
        validate_patch(patch, kind, f"{path}.{target}")


def validate_patch(patch: dict[str, Value], shape: str, path: str = "entry") -> None:
    """Validate sparse mappings against their schema, preserving deletion and field fills."""
    fields = {**COMMON, **SHAPES[shape]} if shape in KINDS else SHAPES[shape]
    parsed = parse_fields(patch, shape, patch=True)
    for key, value in parsed.items():
        location = f"{path}.{key}"
        if key not in fields:
            shape_error(f"{location}: unknown field", location)
        if value is None:
            continue
        form = fields[key]
        if isinstance(value, dict) and form in SHAPES:
            validate_patch(value, form, location)
        elif isinstance(value, dict) and form.startswith("map:"):
            for name, item in value.items():
                validate_field(name, "id", location)
                if item is not None:
                    if not isinstance(item, dict):
                        shape_error(f"{location}/{name}: expected mapping", f"{location}/{name}")
                    validate_patch(item, form[4:], f"{location}/{name}")
        else:
            validate_field(value, form, location, identity=key in {"id", "kind", "area"})
