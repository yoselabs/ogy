"""One exactness rule for the v1 -> v3 converter (ogy-jzvw), checked against the output as v3 reads it back.

Every leaf of every v1 input, at its exact path (list indices included), is accounted for in one way: the typed value v3 reads back at
its exact mapped place in the destination of its own identity equals it, or a loss, reading or waiting answer names that leaf or a
container above it. A nearby loss excuses nothing else; a value found elsewhere in the base is not found. A removal is matched to its
own event, whose before holds the part and whose after does not."""

from __future__ import annotations

lazy from collections.abc import Iterator
lazy from pathlib import Path

import any_yaml
from tests.v1_fixtures import python

from ogy.convert.coerce import sequence
from ogy.convert.common import sources
from ogy.convert.decisions import PATCH_FIELDS, kind_of
from ogy.convert.removed import event_key, moment
from ogy.convert.sentinels import Intended, strip
from ogy.kinds import Holds
from ogy.snapshot import load
from ogy.source import WorktreeSource
from ogy.v3.fingerprints import fingerprint
from ogy.v3.model import parse_fields, record_data, validate_entry
from ogy.v3.values import Unresolved, same_literal
lazy from ogy.convert.model import Conversion, IdentityRow

KEPT = {"converted", "merged", "folded"}
Place = tuple[str, tuple[str, ...], object]


def leaves(found: object, *, keys: bool = True) -> Iterator[object]:
    """Every scalar a value holds, at any depth. In built output a mapping's keys count (a `facts` mapping names its parts by key); in
    v1 input they are structure, and what they name is checked through the part's own identity."""
    if isinstance(found, dict):
        for key, item in found.items():
            if keys:
                yield key
            yield from leaves(item, keys=keys)
    elif isinstance(found, list):
        for item in found:
            yield from leaves(item, keys=keys)
    elif found is not None:
        yield found


def find(held: object, key: str) -> object | None:
    if isinstance(held, dict):
        return held.get(key)
    return next((i for i in sequence(held) if isinstance(i, dict) and i.get("id") == key), None)  # type: ignore[arg-type]


def within(found: object, part: str) -> object | None:
    """The part a qualified address (`steps/send`, `outcomes/send/ok`, `facts/out`) names inside one entry's content."""
    segments = part.split("/") if part else []
    if segments[:1] == ["outcomes"] and len(segments) == 3:  # an outcome is held by its step: outcomes/<step>/<key>
        found = find(found.get("steps") if isinstance(found, dict) else None, segments[1])
        segments = ["outcomes", segments[2]]
    for field, key in zip(segments[::2], segments[1::2], strict=False):
        found = find(found.get(field) if isinstance(found, dict) else None, key)
    return found


def destination(conversion: Conversion, v3: str | None) -> object | None:
    """The object a qualified v3 address names in the built entries."""
    entry, _, part = (v3 or "").partition("#")
    return within(conversion.entries.get(entry), part) if v3 is not None else None


def retained(conversion: Conversion, print_: str, entry: str) -> object | None:
    """The content kept under a fingerprint if it hashes back to it, read through v3, and is the content of that entry."""
    content = conversion.content.get(print_)
    try:
        ok = content is not None and fingerprint(record_data(validate_entry(content))) == print_
    except ValueError:
        return None
    return content if ok and entry == f"{content.get('kind')}/{content.get('id')}" else None


def paths(found: object, above: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], object]]:
    """Every leaf of a v1 value with its exact path: keys, and list indices. A null is a leaf: it deletes."""
    if isinstance(found, dict):
        for key, item in found.items():
            yield from paths(item, (*above, str(key)))
    elif isinstance(found, list):
        for index, item in enumerate(found):
            yield from paths(item, (*above, str(index)))
    elif above:
        yield above, found


def get(found: object, way: tuple[str, ...]) -> tuple[object, bool]:
    """What a typed v3 value holds at a path of keys and indices, and whether it holds anything there."""
    for token in way:
        if isinstance(found, dict) and token in found:
            found = found[token]
        elif isinstance(found, list) and token.isdigit() and int(token) < len(found):
            found = found[int(token)]
        else:
            return None, False
    return found, True


FIELD = {
    "reads": "uses",
    "effects": "moves",
    "invoked_as": "via",
    "members": "value",
    "is": "value",
    "attrs": "attributes",
    "constrains": "applies_to",
}
RENAMED = {"attrs": "attributes"}
KIND_FIELD = {
    ("decision", "question"): "says",
    ("step", "says"): "does",
    ("step", "actor"): "who",
    ("goal", "says"): "wanted",
    ("term", "word"): "id",
}


def typed(found: object) -> object:
    """A value as v3 reads it back: the converter's own deliberate `unknown` is the unresolved marker."""
    if isinstance(found, Intended):
        return Unresolved.UNKNOWN
    if isinstance(found, dict):
        return {key: typed(item) for key, item in found.items()}
    return [typed(item) for item in found] if isinstance(found, list) else found


def merged_in(way: tuple[str, ...], held: object, wanted: object) -> bool:
    """A sentence merged into the `says` of the entry of its id follows the host's, after `Merged <kind>:`."""
    return (
        way == ("says",) and isinstance(held, str) and isinstance(wanted, str) and "— Merged " in held and " ".join(wanted.split()) in held
    )


class Accounts:
    """The rule over one conversion and the v1 input it came from."""

    def __init__(self, conversion: Conversion, root: Path) -> None:
        self.conversion = conversion
        self.ontology = python()
        self.entries = {str(a): e.fields for a, e in load(WorktreeSource(root, "docs/kb"), self.ontology).entries.items()}
        self.typed = {key: parse_fields(strip(body), str(body["kind"])) for key, body in conversion.entries.items()}  # type: ignore[arg-type]
        self.rows: dict[str, list[IdentityRow]] = {}
        for row in conversion.identity_map:
            self.rows.setdefault(row.v1, []).append(row)
        self.listed: dict[str, set[str]] = {}
        for loss in conversion.losses:
            self.listed.setdefault(loss.v1, set()).add(loss.name)
        for field in conversion.fields:
            if field.status not in {"converted", "partial"}:  # a partial field names what it dropped by loss rows of its own
                self.listed.setdefault(field.v1, set()).add(field.name)
        for note in conversion.notes:  # a reading the owner reviews names what moved
            self.listed.setdefault(note.v1, set()).add(note.detail)
        self.ledgers = {str(i["id"]): i for p in sorted((root / "docs/kb").rglob("removed.yml")) for i in self.items(p)}

    @staticmethod
    def items(path: Path) -> list[dict[str, object]]:
        return list(any_yaml.load(path.read_text(encoding="utf-8"))["items"])  # type: ignore[arg-type, index]

    # -- where a v1 identity landed, typed as v3 reads it ------------------------------------------------------------------

    def typed_at(self, v3: str | None) -> object | None:
        entry, _, part = (v3 or "").partition("#")
        return within(self.typed.get(entry), part) if v3 is not None else None

    def owner(self, address: str) -> str | None:
        """The nearest ancestor of a part that has identity rows of its own."""
        parts = address.split("/")
        while len(parts) > 4:
            parts = parts[:-1] if parts[-1] in {"proposal", "timeout"} and len(parts) % 2 == 1 else parts[:-2]
            if "/".join(parts) in self.rows:
                return "/".join(parts)
        return None

    def destinations(self, address: str) -> list[object] | None:
        """The typed objects v3 holds for a v1 identity: those its own rows name, or, for a part with no row, the part's place
        in its owner's object (by the part kind's key). None when the identity has no destination (lost, refused, merged away)."""
        own = [row for row in self.rows.get(address, []) if row.status in KEPT and row.v3 is not None]
        if own:
            return [self.typed_at(row.v3) for row in own]
        if address in self.rows:
            return None
        home = self.owner(address)
        if home is None:
            return None
        parts = address.split("/")
        keyless = parts[-1] in {"proposal", "timeout"} and len(parts) % 2 == 1
        kind = self.ontology.kinds[parts[-1] if keyless else parts[-2]]
        owned = self.destinations(home) or []
        found: list[object] = []
        for obj in owned:
            held = obj.get(kind.key or "") if isinstance(obj, dict) else None
            if keyless or (kind.key and not isinstance(held, (dict, list))):
                found.append(held)
            elif isinstance(held, dict):
                found.append(held.get(parts[-1]))
            elif isinstance(held, list):
                found.append(find(held, parts[-1]))
        return found

    def chain(self, address: str) -> tuple[str, ...]:
        """The path from the whole entry down to a part, as the converter names losses (`steps.send.cases.ok`)."""
        parts = address.split("/")
        down = parts[3:] if parts[0] == "constitution" else parts[4:]
        named = tuple(token for kind, key in zip(down[::2], down[1::2], strict=False) for token in (self.key_of(kind), key))
        return (*named, down[-1]) if len(down) % 2 else named  # a keyless part is named by its kind alone

    def key_of(self, kind: str) -> str:
        """The name a part kind's container has in v3 (`attrs` is `attributes` there)."""
        key = getattr(self.ontology.get(kind), "key", None) or kind
        return RENAMED.get(key, key)

    def whole(self, address: str) -> str:
        parts = address.split("/")
        return "/".join(parts[:3] if parts[0] == "constitution" else parts[:4])

    # -- the exact rule ----------------------------------------------------------------------------------------------------

    def listed_exact(self, address: str, way: tuple[str, ...]) -> bool:
        """A loss, reading or waiting answer names this leaf or a container above it: its name is a head of the leaf's own path, read
        from the part itself or, as the converter names parts, from the whole entry down. A bare name excuses a whole part only."""
        full = (*self.chain(address), *way)
        for host, path in ((address, way), (address, full), (self.whole(address), full)):
            for name in self.listed.get(host, set()):
                if name in {"", "snapshot"}:
                    if host == address:
                        return True
                elif path[: len(name.split("."))] == tuple(name.split(".")):
                    return True
        return False

    def ref(self, leaf: object) -> object:
        """A v1 address as v3 names it: the identity its own kept row gives; any other value stays as it is."""
        for row in self.rows.get(leaf, []) if isinstance(leaf, str) else []:
            if row.status in KEPT and row.v3 is not None:
                return row.v3
        return leaf

    def expected(self, address: str, kind: str, way: tuple[str, ...], leaf: object) -> list[Place]:
        """Where v3 holds a leaf and what it holds there, as (scope, path, wanted); scope `part` is the destination of the leaf's own
        identity, `whole` its entry. A `src` item is the record `sources()` decodes it to, a `then` the destination it resolves to, a
        reference the identity of the row it names; a list of references holds it somewhere, whatever its position."""
        field = way[0]
        found: list[Place]
        if kind == "option" and field == "sets" and len(way) > 1:
            found = self.patched(way, leaf)
        elif field == "then":
            found = [("part", ("to",), self.resolved(address, leaf))]
        elif field == "src" and len(way) == 2 and isinstance(leaf, str):
            found = [("part", ("src", way[1]), typed(sources([leaf])[0]))]
        elif field == "schedule":
            found = [("whole", ("entries",), {"kind": "schedule", "source": self.ref(leaf)})]
        elif field == "start":
            wanted = {"kind": ("start", "schedule", "event"), "to": self.ref(f"{self.whole(address)}/step/{leaf}")}
            found = [("whole", ("entries",), wanted)]
        elif field in {"calls", "serves"}:
            found = [("part", ("to",), self.ref(leaf))]
        else:
            found = self.named(kind, way, leaf)
        return found

    def patched(self, way: tuple[str, ...], leaf: object) -> list[Place]:
        """A leaf of an option's patch: under the v3 identity of its target, with the patch field's v3 name."""
        patch = PATCH_FIELDS.get(kind_of(way[1]), {})
        named = (patch.get(way[2], way[2]), *way[3:]) if len(way) > 2 else ()
        wanted = typed(sources([leaf])[0]) if way[2:3] == ("src",) and len(way) == 4 and isinstance(leaf, str) else self.ref(leaf)
        return [("part", ("sets", str(self.ref(way[1])), *named), wanted)]

    def named(self, kind: str, way: tuple[str, ...], leaf: object) -> list[Place]:
        """Any other leaf: under the field's v3 name; a reference may sit anywhere in its list, or, for the links a flow gathers, on
        the whole entry."""
        field, rest = way[0], way[1:]
        name = KIND_FIELD.get((kind, field), RENAMED.get(field, FIELD.get(field, field)))
        found: list[Place] = [("part", (name, *(FIELD.get(token, token) for token in rest)), self.ref(leaf))]
        if name in {"because", "uses", "satisfies", "realizes"} or (way[-1].isdigit() and isinstance(leaf, str)):
            found += [(scope, path[:-1], ("in", self.ref(leaf))) for scope, path, _ in found if path[-1:] and path[-1].isdigit()]
            found += [("whole", ("because",), ("in", self.ref(leaf)))] if field in {"satisfies", "realizes"} else []
        return found

    def resolved(self, address: str, target: object) -> object:
        """What `to` holds for an outcome whose v1 `then` names a step or an end of its workflow: the step's identity, or the end's text."""
        flow = address.split("/step/", maxsplit=1)[0]
        layers = [flow.replace(flow.split("/")[0], layer, 1) for layer in ("product", "software")]  # v3 has one id per name
        for home in (target, *(f"{base}/{kind}/{target}" for base in dict.fromkeys(layers) for kind in ("step", "end"))):
            for row in self.rows.get(home, []):  # type: ignore[call-overload]
                if row.status in KEPT and row.v3 is not None:
                    return {"step": row.v3}
                if row.status in KEPT and row.v3 is None:
                    return {"complete": self.entries[home]["says"]}  # type: ignore[index]
        return None

    def leaf_ok(self, address: str, kind: str, way: tuple[str, ...], leaf: object, objects: list[object]) -> bool:
        """The leaf is listed by name, or v3 holds it at its exact place."""
        if self.listed_exact(address, way):
            return True
        if not way:
            return False  # the part itself holds a bare value: only a listing accounts for it
        if kind == "goal" and way[0] == "because":  # the pain that hosts a goal is its reason
            return self.ref(leaf) in {row.v3 for row in self.rows.get(address, [])}
        return self.held(address, kind, way, leaf, objects)

    def held(self, address: str, kind: str, way: tuple[str, ...], leaf: object, objects: list[object]) -> bool:
        wholes = [self.typed.get(row.v3.partition("#")[0]) for row in self.rows.get(self.owner(address) or address, []) if row.v3]
        for scope, place, wanted in self.expected(address, kind, way, leaf):
            for obj in objects if scope == "part" else wholes:
                held, there = get(obj, place)
                if isinstance(wanted, tuple) and wanted[:1] == ("in",):
                    if there and isinstance(held, list) and any(same_literal(item, wanted[1]) for item in held):  # type: ignore[arg-type]
                        return True
                elif isinstance(wanted, dict) and place == ("entries",):
                    if (
                        there
                        and isinstance(held, list)
                        and any(
                            isinstance(i, dict) and all(i.get(k) in v if isinstance(v, tuple) else i.get(k) == v for k, v in wanted.items())
                            for i in held
                        )
                    ):
                        return True
                elif there and (same_literal(held, wanted) or merged_in(way, held, wanted)):  # type: ignore[arg-type]
                    return True
        return False

    def kept(self, address: str) -> bool:
        objects = self.destinations(address)
        if objects is None:
            return any(row.status in {"lost", "refused", "removed", *KEPT} for row in self.rows.get(address, []))
        parts = address.split("/")
        keyless = parts[-1] in {"proposal", "timeout"} and len(parts) % 2 == 1
        kind = parts[-1] if keyless else parts[-2] if len(parts) > 4 else parts[1 if parts[0] == "constitution" else 2]
        found = [obj for obj in objects if obj is not None]
        return all(self.leaf_ok(address, kind, way, leaf, found) for way, leaf in paths(self.entries[address]))

    def removed(self, address: str) -> bool:
        rows = self.rows.get(address, [])
        return (
            bool(rows)
            and all(row.status in {"removed", "lost", "refused"} for row in rows)
            and all(self.retired(address, row.v3) for row in rows if row.status == "removed")
        )

    def retired(self, address: str, v3: str | None) -> bool:
        """The removal's own event: its before holds the qualified part with every leaf of the snapshot, its after does not, and it
        carries the item's own instant and reason."""
        item = self.ledgers[address]
        event = self.conversion.events.get(event_key(item))  # type: ignore[arg-type]
        entry, _, part = (v3 or "").partition("#")
        stamp = moment(item["at"])  # type: ignore[arg-type]
        if event is None or event["at"] != stamp or event["reason"] != str(item["why"]).strip():
            return False
        before = self.read(event["before"].get(entry), entry)  # type: ignore[union-attr]
        after_print = event["after"].get(entry)  # type: ignore[union-attr]
        if before is None or (after_print is None) != (v3 == entry):
            return False
        if v3 != entry and (
            within(before, part) is None or within(self.read(after_print, entry) or self.typed.get(entry), part) is not None
        ):
            return False
        kind = str(item["kind"])
        mine = within(before, part) if v3 != entry else before
        return all(self.snapshot_leaf_ok((address, kind, way, leaf), [mine], before) for way, leaf in paths(item.get("snapshot")))

    def child_of(self, address: str, kind: str, way: tuple[str, ...]) -> tuple[str, str, tuple[str, ...]] | None:
        """The inline part a snapshot leaf sits in: its v1 address, its kind and the leaf's path inside it (`transitions.acquire.to`
        is `<item>/transition/acquire` and `to`), or None for a leaf of the item itself."""
        for name, spec in self.ontology.kinds.items():
            if spec.key == RENAMED.get(way[0], way[0]) and kind in spec.part_of and name != kind:
                if spec.holding is Holds.ONE:
                    return f"{address}/{name}", name, way[1:]
                if len(way) > 1:
                    return f"{address}/{name}/{way[1]}", name, way[2:]
        return None

    def snapshot_leaf_ok(self, where: tuple[str, str, tuple[str, ...], object], objects: list[object], before: object) -> bool:
        """One leaf of a removed snapshot: in the retained content of the item, or of the part it sits in (that part's own removal
        row names where), or listed against the item or that part."""
        address, kind, way, leaf = where
        child = self.child_of(address, kind, way)
        if child is None:
            return self.leaf_ok(address, kind, way, leaf, objects)
        home, part_kind, rest = child
        homes = [within(before, row.v3.partition("#")[2]) for row in self.rows.get(home, []) if row.status == "removed" and row.v3]
        if not homes and home.endswith(f"/{part_kind}") and rest != way:  # a part held alone sits under its kind's key in its owner
            homes = [found.get(part_kind) if isinstance(found, dict) else None for found in objects]
        return self.leaf_ok(home, part_kind, rest, leaf, [found for found in homes if found is not None])

    def read(self, print_: str | None, entry: str) -> object | None:
        """Retained content (or the live entry), typed as v3 reads it, if it hashes to the fingerprint and is that entry's."""
        if print_ is None:
            return None
        content = retained(self.conversion, print_, entry)
        return parse_fields(strip(content), str(content["kind"])) if content is not None else None  # type: ignore[arg-type, index]

    def gaps(self) -> set[str]:
        found = {a for a in self.entries if not self.kept(a)}
        return found | {a for a in self.ledgers if not self.removed(a)}
