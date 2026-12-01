"""`ogy kinds <kind>` ends with one entry of the kind as a reference case writes it, so an agent sees the shape before it writes
one (decision product/inspection/decision/kind-example, answered in-kinds).

The case is the tool library (`tests/fixtures/tool-library`, written through ogy, every kind and field filled). It ships with
the package as `ogy/reference/tool-library`, a link to the fixture's `docs/kb` that the wheel and the sdist resolve into files,
so the example reads the same in any repository, an empty one too, and the fixture stays its one home. Only the shipped
default ontology describes it: under another ontology no example is printed.

The entry is the first, in address order, of those of the kind that fill the most fields; a part is shown inside its owner's
entry. The owner is trimmed: `agreed`, `decided_of` and `answers` go (only ogy writes them; `ogy kinds answer` says so instead
of an example), the other parts of a part key and the items of a list after the second leave a `# ... N more` line, and the
snippet stops at `LIMIT` lines.

Built here: decision product/inspection/decision/kind-example.
"""

import re
from dataclasses import replace
from importlib.resources import files
from typing import TYPE_CHECKING

from any_yaml import dump, load

from ogy.kinds import Holds, Shape
from ogy.ontology import DEFAULT_ONTOLOGY, packaged
from ogy.snapshot import build

if TYPE_CHECKING:
    from importlib.resources.abc import Traversable

    from ogy.model import Address, Entry
    from ogy.ontology import Ontology

CASE = "tool-library"
LIMIT = 30  # lines of the snippet, its `# ...` lines included
LISTED = 2  # items of a list kept before `# ... N more`
# written only by ogy (an agreement, a hash, the owner's answers), never by an agent: a weak agent copies what it sees
STAMPS = frozenset({"agreed", "decided_of", "answers"})
NO_EXAMPLE = "Example: none; an answer is written only by ogy answer or ogy reply, never by put"
_MORE = re.compile(r"^(\s*)(?:- )?__more_(\d+)__:?.*$")

__all__ = ["example_lines"]


def _case_files() -> dict[str, str]:
    """Every YAML file of the reference case, by its path inside the knowledge base."""
    found: dict[str, str] = {}

    def walk(folder: Traversable, prefix: str) -> None:
        for item in sorted(folder.iterdir(), key=lambda each: each.name):
            if item.is_dir():
                walk(item, f"{prefix}{item.name}/")
            elif item.name.endswith(".yml"):
                found[prefix + item.name] = item.read_text()

    root = files("ogy").joinpath("reference", CASE)
    if root.is_dir():
        walk(root, "")
    return found


def _filled(entry: Entry) -> int:
    return len([name for name in entry.fields if name not in STAMPS])


def _keys(ontology: Ontology, address: Address) -> list[str]:
    """The keys from the owner's mapping down to the part (empty for an entry of its own)."""
    keys: list[str] = []
    for kind, key in address.path[1:]:
        part = ontology.kinds[kind]
        keys.append(part.key or kind)
        if part.holding is Holds.MAP:
            keys.append(key)
    return keys


def _chosen(ontology: Ontology, entries: dict[Address, Entry], kind: str) -> tuple[Address, list[str]] | None:
    """The owner's address and the keys down to the example: the first of the fullest entries of the kind; for a part held as
    a list (no address of its own), the first of the fullest owners that hold one."""
    spec = ontology.kinds[kind]
    if spec.addressable:
        found = [address for address in entries if address.kind == kind]
        if not found:
            return None
        best = min(found, key=lambda address: (-_filled(entries[address]), str(address)))
        return best, _keys(ontology, best)
    holders = [address for address, entry in entries.items() if address.kind in spec.part_of and spec.key in entry.fields]
    if not holders or spec.key is None:
        return None
    best = min(holders, key=lambda address: (-_filled(entries[address]), str(address)))
    return best, [*_keys(ontology, best), spec.key]


def _trim(value: object, keep: list[str], parts: frozenset[str], key: str | None = None) -> object:
    """The value without stamps, a part key down to one part (the kept one) and a list down to `LISTED` items."""
    if isinstance(value, dict):
        items = [(name, inner) for name, inner in value.items() if name not in STAMPS]
        if key in parts and len(items) > 1:
            first = next((pair for pair in items if keep and pair[0] == keep[0]), items[0])
            items = [first, (f"__more_{len(items) - 1}__", None)]
        return {name: _trim(inner, keep[1:] if keep and name == keep[0] else [], parts, name) for name, inner in items}
    if isinstance(value, list):
        kept = [_trim(item, [], parts) for item in value[:LISTED]]
        return kept + ([f"__more_{len(value) - LISTED}__"] if len(value) > LISTED else [])
    return value


def _owner_data(ontology: Ontology, texts: dict[str, str], entry: Entry) -> object:
    """The owner as its file writes it: the whole file, or its one item of a list file."""
    data = load(texts[entry.path])
    if ontology.kinds[entry.address.kind].shape is Shape.LIST and isinstance(data, list):
        return [next(item for item in data if isinstance(item, dict) and item.get("id") == entry.address.key)]
    return data


def _snippet(data: object) -> list[str]:
    lines = [_MORE.sub(r"\1# ... \2 more", line) for line in dump(data).splitlines()]
    return lines if len(lines) <= LIMIT else [*lines[: LIMIT - 1], "# ..."]


def example_lines(kind: str, ontology_name: str) -> list[str]:
    """`Example (from <path>):` and the snippet, indented; nothing when the case holds no entry of the kind."""
    if ontology_name != DEFAULT_ONTOLOGY:
        return []
    ontology, texts = packaged(), _case_files()
    if kind not in ontology.kinds or not texts:
        return []
    if ontology.kinds[kind].key in STAMPS:
        return [NO_EXAMPLE]
    entries = build(ontology, texts).entries
    chosen = _chosen(ontology, entries, kind)
    if chosen is None:
        return []
    address, keep = chosen
    owner = entries[replace(address, path=address.path[:1])]
    parts = frozenset(spec.key for spec in ontology.kinds.values() if spec.shape is Shape.INLINE and spec.holding is Holds.MAP and spec.key)
    data = _owner_data(ontology, texts, owner)
    data = [_trim(item, keep, parts) for item in data] if isinstance(data, list) else _trim(data, keep, parts)
    return [f"Example (from {CASE}/{owner.path}):", *(f"  {line}" for line in _snippet(data))]
