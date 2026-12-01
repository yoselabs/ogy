"""Uncaptured code: the repository holds code (a file whose suffix a `symbol` evidence scheme names, as `ogy.yml` declares) and
no entry of the area a change touches cites any (a code `src` or a `proof`), so the existing product would be ignored. What
exists is described before the why is asked. Computed from the tracked paths and the entries, never stored.

Which areas are touched: the areas a write wrote, else the command's scope; with neither, the whole knowledge base counts,
and its areas are uncaptured only while no entry anywhere cites code (an area a change brings in new has no code to capture,
so it never holds the whole list back).

Built here: decision product/inspection/decision/baseline-first.
Built here: decision product/inspection/decision/capture-before-why.
"""

lazy from collections.abc import Iterable, Sequence

from ogy.declared import Reader
from ogy.kinds import Shape
from ogy.model import Address, home_of, in_scope
from ogy.receipts import Status, Work
lazy from ogy.declared import Declared
lazy from ogy.ontology import Ontology
lazy from ogy.snapshot import Snapshot
lazy from ogy.source import Source

__all__ = ["code_files", "uncaptured"]


def code_files(source: Source, ontology: Ontology) -> list[str]:
    """The tracked files a code evidence item may name: their suffix is one a `symbol` scheme lists."""
    suffixes = tuple(suffix for scheme in ontology.declared.evidence.values() if scheme.reads is Reader.SYMBOL for suffix in scheme.files)
    return [path for path in source.repo_paths() if suffixes and path.endswith(suffixes)]


def _items(value: object, declared: Declared) -> Iterable[str]:
    """Every `src` and `proof` item of an entry, its rows included."""
    if isinstance(value, dict):
        for key, held in value.items():
            if key in (declared.roles.src, declared.roles.proof) and isinstance(held, list):
                yield from (item for item in held if isinstance(item, str))
            else:
                yield from _items(held, declared)
    elif isinstance(value, list):
        for held in value:
            yield from _items(held, declared)


def _cites_code(item: str, declared: Declared) -> bool:
    scheme = declared.scheme_of(item)
    return "::" in item if scheme is None else scheme.reads is Reader.SYMBOL


def _captured(snapshot: Snapshot) -> set[str]:
    """The areas (by name, in any layer) where an entry cites code."""
    declared = snapshot.ontology.declared
    return {
        address.area
        for address, entry in snapshot.entries.items()
        if any(_cites_code(item, declared) for item in _items(entry.fields, declared))
    }


def _areas(snapshot: Snapshot) -> list[tuple[str, str]]:
    """Every `<layer>/<area>` holding an entry, the shared areas left out: they hold only what other areas use."""
    shared = snapshot.ontology.declared.shared.area
    return sorted({(at.layer, at.area) for at in snapshot.entries if at.layer and at.area != shared})


def _address(snapshot: Snapshot, layer: str, area: str) -> str:
    """The area's own entry, which every area holds; its home when it has none yet."""
    kinds = snapshot.ontology.kinds.values()
    single = next((kind for kind in kinds if kind.every_area and kind.shape is Shape.SINGLE and layer in kind.layers), None)
    at = Address(layer, area, ((single.kind, area),)) if single is not None else None
    return str(at) if at is not None and at in snapshot.entries else f"{layer}/{area}"


def uncaptured(snapshot: Snapshot, code: Sequence[str], scope: str | None = None, written: Iterable[str] = ()) -> list[Work]:
    """Work on each touched area no entry of which cites code, while the repository has code (`code`: its code files)."""
    if not code:
        return []
    captured, wrote = _captured(snapshot), {home_of(text, snapshot.ontology) for text in written}
    areas = _areas(snapshot)
    touched: list[tuple[str, str]]
    if wrote:
        touched = [(layer, area) for layer, area in areas if f"{layer}/{area}" in wrote]
    elif scope is not None:
        touched = [(layer, area) for layer, area in areas if in_scope(f"{layer}/{area}", scope)]
    else:
        touched = [] if captured else areas
    note = (
        f"{len(code)} code file(s) and no entry of this area cites one: capture what the code does here, entries with "
        "`src: [code:<path>#<symbol>]`, before asking why; an area no code serves yet has nothing to capture: go on from "
        "`ogy work`, never cite code it does not use"
    )
    return [Work(_address(snapshot, layer, area), Status.UNCAPTURED, "", None, note) for layer, area in touched if area not in captured]
