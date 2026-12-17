"""Identities: which v1 entry hosts which v3 entry, which pairs merge, which clashes are refused. No id is invented."""

from __future__ import annotations

from dataclasses import dataclass, field

from ogy.convert.model import CONVERTED, FOLDED, MERGED, REFUSED, IdentityRow, Refusal
from ogy.v3.identities import collision_key
from ogy.v3.snapshot import Context, validate_context
lazy from ogy.convert.reader import V1Entry
lazy from ogy.v3.values import Value

HOSTS = {
    "actor": "actor",
    "area": "area",
    "term": "term",
    "pain": "pain",
    "quantity": "parameter",
    "enum": "parameter",
    "decision": "decision",
    "rule": "decision",
    "principle": "decision",
    "entity": "term",
    "capability": "flow",
    "workflow": "flow",
}
V3_AREAS = {
    "ontology": "kind-model",
    "constitution": "principles",
}  # owner: v3-ontology-area-id (v3 ids are global; the terms keep their words)


def v3_area(name: str) -> str:
    """The v3 id of a v1 area name: only the two areas that share a word with a term are renamed."""
    return V3_AREAS.get(name, name)


BASE: dict[str, Value] = {
    "format": "ogy-v3",
    "constitution": f"area/{v3_area('constitution')}",
}  # the converted base's base.yml; every snapshot the converter builds reads it


def converted_context() -> Context:
    """The v3 context of the converted base: the same `base.yml` the output holds, so a receipt names the constitution area it will have."""
    return validate_context(BASE)


def v3_ident(entry: V1Entry) -> str:
    """The id an entry takes in v3: an area is renamed where v3's global ids need it, every other entry keeps its id."""
    return v3_area(entry.ident) if entry.kind == "area" else entry.ident


HOSTS_OF_GROUP: dict[tuple[str, ...], str] = {
    ("decision", "rule"): "decision",
    ("decision", "principle"): "decision",
    ("decision", "principle", "rule"): "decision",
    ("entity", "term"): "entity",
    ("actor", "term"): "actor",
}  # kinds of one id that merge into one v3 entry, and the v1 kind that hosts it (owner: v3-convert-id-clash-kinds = merge)

PRODUCT_FIRST = {"product": 0, "software": 1, "": 2}


def host_kind(entry: V1Entry) -> str | None:
    """The v3 kind a v1 entry makes for itself, or None when §9 merges it into another entry or cuts it."""
    if entry.kind == "dependency":
        return None if "pin" in entry.data else "actor"
    return HOSTS.get(entry.kind)


@dataclass
class Plan:
    """The outcome of identity work: accepted hosts by v1 address, merges, folds, refusals."""

    accepted: dict[str, str] = field(default_factory=dict)
    merged: dict[str, str] = field(default_factory=dict)
    hosted_by: dict[str, str] = field(default_factory=dict)
    folded: dict[str, str] = field(default_factory=dict)
    refused: dict[str, str] = field(default_factory=dict)
    refusals: list[Refusal] = field(default_factory=list)
    pairs: int = 0

    def by_original(self, kind: str, ident: str) -> str | None:
        """The one accepted or merged v3 entry whose v1 address has this kind and id, or None when none or several do."""
        found = {
            v3
            for table in (self.accepted, self.merged)
            for v1, v3 in table.items()
            if v1.split("/")[-2:] == [kind, ident] or (v1.split("/")[0] == "constitution" and v1.split("/")[-2:] == [kind, ident])
        }
        return found.pop() if len(found) == 1 else None

    def v3(self, address: str) -> str | None:
        return self.accepted.get(address) or self.merged.get(address) or self.folded.get(address)


def fold_areas(members: list[V1Entry], plan: Plan) -> list[V1Entry]:
    """One area name in two layers is one v3 area: the first layer hosts it, the others fold into it."""
    areas = sorted((m for m in members if m.kind == "area"), key=lambda m: PRODUCT_FIRST.get(m.layer, 3))
    if len(areas) < 2 or len(areas) != len(members):
        return members
    for other in areas[1:]:
        plan.folded[other.address] = f"area/{v3_ident(areas[0])}"
    return [areas[0]]


def resolve_group(members: list[V1Entry], plan: Plan) -> None:
    members = fold_areas(members, plan)
    kinds = sorted(m.kind for m in members)
    if len(members) == 1:
        plan.accepted[members[0].address] = f"{host_kind(members[0])}/{v3_ident(members[0])}"
        return
    host_of = HOSTS_OF_GROUP.get(tuple(kinds))
    host = next((m for m in members if m.kind == host_of), None)
    if host is not None and len({m.ident for m in members}) == 1:
        plan.accepted[host.address] = f"{host_kind(host)}/{host.ident}"
        for member in members:
            if member is not host:
                plan.merged[member.address] = plan.accepted[host.address]
                plan.hosted_by[member.address] = host.address
        plan.pairs += 1
        return
    reason = (
        "one id, several v1 entries; only a decision with a rule or a principle, an entity and a term, or an actor and a term "
        "of the very same id merge, so no entry is invented for the others"
    )
    for member in members:
        plan.refused[member.address] = reason
    plan.refusals.append(Refusal(members[0].ident, tuple(sorted(m.address for m in members)), reason))


def plan_identities(entries: list[V1Entry]) -> Plan:
    plan = Plan()
    groups: dict[str, list[V1Entry]] = {}
    for entry in entries:
        if host_kind(entry) is not None:
            groups.setdefault(collision_key(v3_ident(entry)), []).append(entry)
    for key in sorted(groups):
        resolve_group(groups[key], plan)
    return plan


def identity_rows(entries: list[V1Entry], plan: Plan) -> list[IdentityRow]:
    rows = []
    for entry in entries:
        address = entry.address
        if address in plan.refused:
            rows.append(IdentityRow(address, None, REFUSED, plan.refused[address]))
        elif address in plan.merged:
            host = plan.hosted_by[address].split("/")[-2]
            rows.append(IdentityRow(address, plan.merged[address], MERGED, f"{entry.kind} merged into the {host} of the same id"))
        elif address in plan.folded:
            rows.append(IdentityRow(address, plan.folded[address], FOLDED, "area of the same name in the other layer"))
        elif address in plan.accepted:
            rows.append(IdentityRow(address, plan.accepted[address], CONVERTED))
    return rows
