"""One accounting rule for the v1 -> v3 converter (ogy-jzvw), checked against the output as v3 reads it back.

Every leaf of every v1 input is retained (found in the destination its identity row names, in the re-read output), listed as a loss, or
refused. There is no per-kind walk: a nested part is an entry of its own with its own destination, so what it holds is looked for in
that destination alone (an outcome's `then` is found in that outcome, never elsewhere in its workflow)."""

from __future__ import annotations

lazy from collections.abc import Iterator
lazy from pathlib import Path

import any_yaml
from tests.conftest import python

from ogy.convert.coerce import sequence
from ogy.convert.restore import RENAMED
from ogy.snapshot import load
from ogy.source import WorktreeSource
from ogy.v3.fingerprints import fingerprint
from ogy.v3.model import record_data, validate_entry
lazy from ogy.convert.model import Conversion, IdentityRow

KEPT = {"converted", "merged", "folded"}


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
    """Every scalar of a v1 value with the keys on its way (a list item is named by its `id` when it has one)."""
    if isinstance(found, dict):
        for key, item in found.items():
            yield from paths(item, (*above, str(key)))
    elif isinstance(found, list):
        for item in found:
            yield from paths(item, (*above, str(item["id"])) if isinstance(item, dict) and "id" in item else above)
    elif found is not None:
        yield above, found


class Accounts:
    """The rule over one conversion and the v1 input it came from."""

    def __init__(self, conversion: Conversion, root: Path) -> None:
        self.conversion = conversion
        self.entries = {str(a): e.fields for a, e in load(WorktreeSource(root, "docs/kb"), python()).entries.items()}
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
        self.everything = {leaf for body in conversion.entries.values() for leaf in leaves(body)}
        self.ledgers = {str(i["id"]): i for p in sorted((root / "docs/kb").rglob("removed.yml")) for i in self.items(p)}

    @staticmethod
    def items(path: Path) -> list[dict[str, object]]:
        return list(any_yaml.load(path.read_text(encoding="utf-8"))["items"])  # type: ignore[arg-type, index]

    def named(self, address: str, field: str) -> bool:
        """A loss, a waiting note or a non-converted row names this field of this input. A part is named from its whole entry by the
        keys on its way down (`attributes.out.type`), in order, ending in the field or a prefix of it (`sets.<address>`)."""
        parts = address.split("/")
        whole = "/".join(parts[:3] if parts[0] == "constitution" else parts[:4])
        chain = parts[3:][1::2] if parts[0] == "constitution" else parts[4:][1::2]
        keyless = parts[-1] in {"proposal", "timeout"} and len(parts) == 5  # a part named by its kind alone is its container's key
        if keyless:
            chain = [parts[4]]
        for host in {address, whole}:
            for name in self.listed.get(host, set()):
                tokens = name.split(".") if host == whole and chain else [name]
                if host == address and name in {field, "", "snapshot"}:
                    return True
                if host == address and field.startswith(f"{name}."):
                    return True
                if host == whole and not chain and (name in {field, "", "snapshot"} or field.startswith(f"{name}.")):
                    return True
                if host == whole and chain and self.on_the_way(tokens, [*chain, field]):
                    return True
                if host == whole and chain and name == f"{parts[4]}s":  # the parent lists the whole container of such parts
                    return True
        return False

    @staticmethod
    def on_the_way(tokens: list[str], want: list[str]) -> bool:
        """The wanted keys occur in order among the tokens (the container key apart), and the tokens end there or go deeper."""
        at = 0 if tokens[0] == want[0] else 1
        for key in want:
            if key not in tokens[at:]:
                return False
            at = tokens.index(key, at) + 1
        return True

    def forms(self, leaf: object) -> set[object]:
        """The ways v3 may hold a v1 leaf: as it is, without a `code:` scheme, or as the identity of the address it names."""
        found: set[object] = {leaf}
        if isinstance(leaf, str):
            found |= set(leaf.split(":"))  # a `code:` or `doc:<revision>:` scheme: v3 keeps the location and the revision apart
            found |= {row.v3 for row in self.rows.get(leaf, []) if row.status in KEPT and row.v3 is not None}
        return found

    def referred(self, address: str, leaf: object, held: set[object]) -> bool:
        """A leaf naming a sibling step or end of the same workflow whose identity, or whose text for a merged end, is held."""
        if not isinstance(leaf, str):
            return False
        flow = address.split("/step/", maxsplit=1)[0].split("/end/", maxsplit=1)[0]
        elsewhere = [flow.replace(f"{flow.split('/')[0]}/", f"{layer}/", 1) for layer in ("product", "software")]  # v3 has one id per name
        for target in (leaf, *(f"{home}/{kind}/{leaf}" for home in {flow, *elsewhere} for kind in ("step", "end"))):
            for row in self.rows.get(target, []):
                if row.status not in KEPT:
                    continue
                if row.v3 is not None and row.v3 in held:
                    return True
                if row.v3 is None and self.entries.get(target, {}).get("says") in held:  # a merged end is the text of a `complete`
                    return True
        return False

    def accounted(self, address: str, field: str, leaf: object, held: set[object]) -> bool:
        """One leaf: found here, listed, or a reference whose target is kept (an outcome's `then` is found in that outcome alone)."""
        if self.named(address, field) or self.referred(address, leaf, held):
            return True
        if field == "then":
            return False  # an outcome ends where its own `then` says, nowhere else
        return bool(self.forms(leaf) & held) or bool(self.forms(leaf) & self.everything)

    def owner(self, address: str) -> str | None:
        """The nearest ancestor of a part that has identity rows of its own."""
        parts = address.split("/")
        while len(parts) > 4:
            parts = parts[:-1] if parts[-1] in {"proposal", "timeout"} and len(parts) % 2 == 1 else parts[:-2]
            if "/".join(parts) in self.rows:
                return "/".join(parts)
        return None

    def kept(self, address: str) -> bool:
        """Every leaf of one live v1 entry is found where it landed (its own destination, or its owner's when it has no row of its own),
        or is listed, or refers to a kept part; an entry with no destination is lost, refused or merged away, and says so."""
        rows = self.rows.get(address)
        if rows is None:
            home = self.owner(address)
            if home is None:
                return False
            if not any(row.status in KEPT and row.v3 is not None for row in self.rows[home]):
                return True  # its owner is itself lost, refused or removed
            rows = self.rows[home]
        mine = [row for row in rows if row.status in KEPT and row.v3 is not None]
        if any(destination(self.conversion, row.v3) is None for row in mine):
            return False  # a claimed identity that the re-read output does not hold
        if not mine:
            return any(row.status in {"lost", "refused", "removed", *KEPT} for row in rows)
        held = {leaf for row in mine for leaf in leaves(destination(self.conversion, row.v3))}
        return all(
            self.accounted(address, field, leaf, held) for field, body in self.entries[address].items() for leaf in leaves(body, keys=False)
        )

    def removed(self, address: str) -> bool:
        """A removed item has its event, the retained content for that identity, and every leaf of its snapshot kept in that content or
        listed; an item with no event (lost or refused whole) says so by a row."""
        rows = self.rows.get(address, [])
        if not rows or any(row.status not in {"removed", "lost", "refused"} for row in rows):
            return False
        item = self.ledgers[address]
        for row in rows:
            if row.status != "removed":
                continue
            content = self.content_of(row.v3)
            if content is None:
                return False
            held = set(leaves(content))
            if not all(
                self.forms(leaf) & held or self.listed_at(address, way) or self.referred(address, leaf, held)
                for way, leaf in paths(item.get("snapshot"))
            ):
                return False
        return True

    def listed_at(self, address: str, way: tuple[str, ...]) -> bool:
        """The snapshot, or a field, or this very path into it is listed against the item or its whole entry: a listed name is a path
        from the whole entry (`steps.skip.cases.untouched.when.reads`), so it ends with the leaf's own path or a head of it."""
        parts = address.split("/")
        whole = "/".join(parts[:3] if parts[0] == "constitution" else parts[:4])
        way = tuple(RENAMED.get(key, key) for key in way)
        for name in self.listed.get(address, set()) | self.listed.get(whole, set()):
            tokens = tuple(name.split("."))
            if name == "snapshot" or any(tokens[-n:] == way[:n] for n in range(1, len(way) + 1)):
                return True
        return False

    def content_of(self, v3: str | None) -> object | None:
        """The retained content an event hands over for exactly this qualified identity, or None."""
        entry = (v3 or "").partition("#")[0]
        for event in self.conversion.events.values():
            print_ = event["before"].get(entry)  # type: ignore[union-attr]
            if print_ is not None:
                content = retained(self.conversion, print_, entry)  # type: ignore[arg-type]
                if content is not None and (v3 == entry or within(content, (v3 or "").partition("#")[2]) is not None):
                    return content
        return None

    def gaps(self) -> set[str]:
        found = {a for a in self.entries if not self.kept(a)}
        return found | {a for a in self.ledgers if not self.removed(a)}
