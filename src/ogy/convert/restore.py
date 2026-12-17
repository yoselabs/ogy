"""What a removed v1 item looked like, rebuilt as far as v3 can hold it: through the same mappers as a live entry."""

from __future__ import annotations

from copy import deepcopy

from ogy.convert.build import build
from ogy.convert.coerce import mapping
from ogy.convert.decisions import sets_of
from ogy.convert.flows import outcome, step_of
from ogy.convert.links import Context
from ogy.convert.model import AWAITING, REMOVED, IdentityRow, Loss, Note
from ogy.convert.plan import v3_area
from ogy.convert.reader import V1Entry
from ogy.convert.rows import cut_row
from ogy.convert.sentinels import sentinel_losses, strip
from ogy.convert.track import view
from ogy.convert.tracker import WHOLE_LIMIT, Sink, Tracker, show
from ogy.v3.model import validate_entry
lazy from ogy.v3.values import Value

RENAMED = {"attrs": "attributes"}


def scratch(ctx: Context) -> Context:
    """A context of its own: a removed item reports its losses, but registers no live transition, row or field."""
    return Context(ctx.plan, Sink(), ctx.goal_pain, dict(ctx.transitions))


def adopt(ctx: Context, inner: Context, *, skip: str = "") -> None:
    """Move what the scratch run learned into the real sink: losses and nested notes; rows become removed identities."""
    ctx.sink.losses.extend(inner.sink.losses)
    for address in sorted(inner.transitions.keys() - ctx.transitions.keys()):
        why = "A removed entity's transition: no live outcome performs it, so no Move names it."
        ctx.sink.losses.append(Loss(address, "", cut_row("transition", "", why), ""))
    ctx.sink.notes.extend(inner.sink.notes)
    ctx.sink.notes.extend(
        Note(row.v1, "awaiting phase 4b (owner decision)", row.name) for row in inner.sink.fields if row.status == AWAITING
    )
    for row in (r for r in inner.rows if r.v1 != skip):
        ctx.rows.append(IdentityRow(row.v1, row.v3, REMOVED, "part of a removed entry; its key stays reserved", row.part))


def whole_content(item: dict[str, Value], kind: str, host: str, area: str, ctx: Context, *, conforms: bool = True) -> dict[str, Value]:
    """The removed entry as v3 would hold it: its snapshot through the live mappers; refused, it falls back to its sentence."""
    ident = str(item["id"]).rsplit("/", 1)[-1]
    snapshot = item.get("snapshot")
    if not conforms:
        why = "The snapshot does not pass v1's field check; listed whole."
        ctx.sink.losses.append(Loss(str(item["id"]), "snapshot", cut_row(kind, "", why), show(snapshot, WHOLE_LIMIT)))
        return {}
    inner = scratch(ctx)
    data = view(snapshot, RENAMED)
    entry = V1Entry(str(item["id"]), "", area, kind, ident, data)
    content = build(entry, inner, f"{host}/{ident}", [])
    content["area"] = v3_area(area)
    try:
        validate_entry(strip(content))
        ctx.sink.losses.extend(sentinel_losses(str(item["id"]), kind, content))
    except ValueError as error:
        ctx.sink.losses.append(
            Loss(
                str(item["id"]),
                "snapshot",
                cut_row(kind, "", f"The snapshot does not restate as a v3 entry ({error})."),
                show(snapshot, WHOLE_LIMIT),
            )
        )
        return {}
    adopt(ctx, inner, skip=str(item["id"]))
    return mapping(strip(content))


def part_body(item: dict[str, Value], owner: dict[str, Value], ctx: Context, *, scope: str, key: str) -> tuple[Value, Context]:
    """One removed part as its v3 owner holds it, through the live mappers on a scratch context."""
    inner = scratch(ctx)
    snapshot = item.get("snapshot")
    body = view(snapshot, {})
    address = str(item["id"])
    host = f"{owner['kind']}/{owner['id']}"
    if scope in {"facts", "states"}:
        sub = Tracker(body, address, "state", inner.sink)
        found: dict[str, Value] = {"says": sub.take("says")} if sub.has("says") else {"says": str(item.get("said") or key)}
        sub.wait("agreed")
        sub.finish()
        return found, inner
    if scope == "steps":
        names = {str(step["id"]) for step in owner.get("steps", [])} | {key}  # type: ignore[union-attr]
        flow = Tracker({}, address.rsplit("/", 2)[0], "workflow", inner.sink)
        return step_of(flow, inner, key, body, steps=names, ends=ctx.ends.get(host, {}), host=host), inner
    if scope == "options":
        sub = Tracker(body, address, "option", inner.sink)
        option: dict[str, Value] = {"id": key, "label": sub.take("label") if sub.has("label") else key}
        if sub.has("sets"):
            sets = sets_of(Tracker({}, address, "decision", inner.sink), inner, key, sub.take("sets"))
            if sets:
                option["sets"] = sets
        sub.wait("decided", "decided_of")
        sub.finish()
        return option, inner
    names = {str(step["id"]) for step in owner.get("steps", [])}  # type: ignore[union-attr]
    kind = "case" if item.get("kind") == "case" else "choice"
    step = Tracker({}, address.rsplit("/", 4)[0], "step", inner.sink, f"steps.{address.rsplit('/', 3)[1]}.")  # named from the whole entry
    return outcome(step, inner, key, body, kind=kind, steps=names, ends=ctx.ends.get(host, {}), host=host), inner


def case_position(members: list[dict[str, Value]], order: Value, ctx: Context, prefix: str) -> int:
    """Before the first live case with a later `order`, else before the unconditional fallback."""
    for index, member in enumerate(members):
        later = ctx.orders.get(f"{prefix}/{member.get('id')}")
        if isinstance(order, int | float) and later is not None and later > order:
            return index
        if "when" not in member and "after" not in member:
            return index
    return len(members)


def restore(
    owner: dict[str, Value], item: dict[str, Value], ctx: Context, *, scope: str, key: str, step: str | None
) -> tuple[dict[str, Value] | None, Context, Value, int]:
    """The owner as it was before the part left, or None when a live part already holds the key. The caller adopts the
    scratch context only once the restored owner validates, so a refused part reserves nothing."""
    result = deepcopy(owner)
    body, inner = part_body(item, owner, ctx, scope=scope, key=key)
    position = int((item.get("parent") or {}).get("position", 0))  # type: ignore[union-attr, arg-type]
    if scope in {"facts", "states"}:
        group = result.setdefault(scope, {})
        if key in group:  # type: ignore[operator]
            return None, inner, body, -1
        group[key] = body  # type: ignore[index]
        index = list(group).index(key)  # type: ignore[arg-type]
    else:
        members = result.setdefault(scope, []) if scope != "outcomes" else _step(result, step)
        if members is None or any(member.get("id") == key for member in members):  # type: ignore[union-attr]
            return None, inner, body, -1
        if scope == "outcomes" and item.get("kind") == "case":
            snapshot = item.get("snapshot")
            order = snapshot.get("order") if isinstance(snapshot, dict) else None
            prefix = f"{owner['kind']}/{owner['id']}#outcomes/{step}"
            position = case_position(members, order, ctx, prefix)  # type: ignore[arg-type]
            if isinstance(order, int | float) and not isinstance(order, bool):
                ctx.orders[f"{prefix}/{key}"] = order
        index = min(position, len(members))  # type: ignore[arg-type]
        members.insert(index, body)  # type: ignore[union-attr]
    return result, inner, body, index


def _step(owner: dict[str, Value], step: str | None) -> list[dict[str, Value]] | None:
    for candidate in owner.get("steps", []):  # type: ignore[union-attr]
        if candidate.get("id") == step:  # type: ignore[union-attr]
            return candidate.setdefault("outcomes", [])  # type: ignore[union-attr, return-value]
    return None
