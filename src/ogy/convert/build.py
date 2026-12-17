"""One v1 entry into the v3 entry it hosts: the mapper per kind, with every field taken or lost."""

from __future__ import annotations

from ogy.convert.decisions import convert_decision, convert_principle, convert_rule
from ogy.convert.entities import convert_entity
from ogy.convert.flows import convert_capability, convert_workflow
from ogy.convert.lend import lend
from ogy.convert.plan import v3_area
from ogy.convert.simple import convert_simple
from ogy.convert.tracker import Tracker
lazy from ogy.convert.links import Context
lazy from ogy.convert.reader import V1Entry
lazy from ogy.v3.values import Value


def build(entry: V1Entry, ctx: Context, host: str, partners: list[V1Entry]) -> dict[str, Value]:
    tr = Tracker(entry.data, entry.address, entry.kind, ctx.sink)
    tr.take("id")
    if entry.kind == "entity":
        data = convert_entity(entry, tr, ctx, host)
    elif entry.kind == "decision":
        data = convert_decision(tr, ctx, host)
    elif entry.kind == "rule":
        data = convert_rule(entry, tr, ctx)
    elif entry.kind == "principle":
        data = convert_principle(tr, ctx)
    elif entry.kind == "workflow":
        data = convert_workflow(tr, ctx, host)
    elif entry.kind == "capability":
        tr.wait("agreed")
        data = convert_capability(tr, ctx)
    else:
        data = convert_simple(entry, tr, ctx)
    for other in partners:
        lend(data, other, host, ctx)
    tr.finish(top=True)
    kind, ident = host.split("/", 1)
    principle = next((other for other in partners if other.kind == "principle"), None)  # v3 knows a principle by its area alone
    return {"id": ident, "kind": kind, "area": v3_area((principle or entry).area), **data}
