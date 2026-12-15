"""Which removal items are legal: the ledger's home, the owner chain and the envelope, by the v1 kind files.

The tables are written out here (the converter reads no v1 module); `tests/test_convert_sweep.py` compares them to the kind files."""

from __future__ import annotations

from ogy.convert.rows import OLD_NAMES
lazy from ogy.v3.values import Value

# kind -> the kinds that may own it (a part), from each kind file's `part_of`
PART_OF = {
    "answer": ("decision",),
    "attribute": ("entity",),
    "case": ("step",),
    "choice": ("step",),
    "effect": ("choice", "case", "timeout"),
    "end": ("workflow",),
    "input": ("interface",),
    "option": ("decision",),
    "proposal": ("decision",),
    "state": ("entity",),
    "step": ("workflow",),
    "timeout": ("step",),
    "transition": ("entity",),
    "workaround": ("dependency",),
}
# part kind -> the owner's field that holds it, from each kind file's `key`
KEYS = {
    "answer": "answers",
    "attribute": "attributes",
    "case": "cases",
    "choice": "choices",
    "effect": "effects",
    "end": "ends",
    "input": "inputs",
    "option": "options",
    "proposal": "proposal",
    "state": "states",
    "step": "steps",
    "timeout": "timeout",
    "transition": "transitions",
    "workaround": "workarounds",
}
# whole kind -> the layers it may live in, from each kind file's `layers`; the principle lives in the constitution
LAYERS = {
    "actor": ("product",),
    "area": ("product", "software"),
    "capability": ("product",),
    "decision": ("product", "software"),
    "dependency": ("software",),
    "entity": ("product", "software"),
    "enum": ("product", "software"),
    "goal": ("product",),
    "handler": ("software",),
    "interface": ("product",),
    "pain": ("product",),
    "principle": ("constitution",),
    "quantity": ("product", "software"),
    "rule": ("product", "software"),
    "setting": ("software",),
    "term": ("product", "software"),
    "workflow": ("product", "software"),
}
# the collection key an older v1 wrote for a part kind
KEY_ALIASES = {"attribute": ("attrs",)}
ENVELOPE = {"id", "kind", "parent", "title", "said", "why", "replaced_by", "at", "last_seen", "hash", "ontology", "snapshot"}
TEXT_OR_NONE = ("title", "said", "replaced_by")


def kind_name(raw: Value) -> str:
    return OLD_NAMES.get(str(raw), str(raw))


def chain_problem(parts: list[str], depth: int) -> str | None:
    """Walk an address from its tail: every part sits under an owner of a kind that may hold it, down to a whole entry at `depth`."""
    kind = OLD_NAMES.get(parts[-2], parts[-2])
    if kind not in PART_OF:
        if len(parts) != depth:
            return "a whole entry's address has a part's depth, or its owner is no v1 owner"
        layers = LAYERS.get(kind)
        if layers is not None and parts[0] not in layers:
            return f"a {kind} cannot live in {parts[0]}"
        return None
    if len(parts) < depth + 2:
        return "a part's address has no owner above it"
    owner = OLD_NAMES.get(parts[-4], parts[-4])
    if owner not in PART_OF[kind]:
        return f"a {kind} is not part of a {owner}"
    return chain_problem(parts[:-2], depth)


def parent_problem(parent: Value, ident: str, kind: str) -> str | None:
    if not (
        isinstance(parent, dict)
        and set(parent) == {"address", "key", "position"}
        and isinstance(parent["key"], str)
        and isinstance(parent["position"], int)
        and not isinstance(parent["position"], bool)
        and parent["position"] >= 0
    ):
        return "the parent is not {address, key, position}"
    if parent["address"] != ident.rsplit("/", 2)[0]:
        return "the parent address is not the address without its last two segments"
    return (
        None
        if parent["key"] in (KEYS[kind], *KEY_ALIASES.get(kind, ()))
        else f"a {kind} sits under the owner's `{KEYS[kind]}`, not `{parent['key']}`"
    )


def address_problem(item: dict[str, Value], home: str) -> str | None:
    """The envelope is exactly v1's, the address lies in the ledger's own home, and its kind, owner chain and parent are legal."""
    if set(item) != ENVELOPE:
        return "the item's keys are not the v1 removal envelope"
    ident = item["id"]
    if not isinstance(ident, str) or not isinstance(item["kind"], str):
        return "the item has no id or no kind"
    parts = ident.split("/")
    kind = kind_name(item["kind"])
    texts = all(isinstance(item[name], str | None) for name in TEXT_OR_NONE) and all(
        isinstance(item[name], str) for name in ("last_seen", "hash", "ontology")
    )
    if not texts or not all(parts) or not ident.startswith(home + "/") or OLD_NAMES.get(parts[-2], parts[-2]) != kind:
        return "the item's bookkeeping, home or kind disagree with its address"
    problem = chain_problem(parts, len(home.split("/")) + 2)
    parent = item["parent"]
    if problem or (parent is None) != (kind not in PART_OF):
        return problem or "a part names no parent, or a whole entry names one"
    return None if parent is None else parent_problem(parent, ident, kind)
