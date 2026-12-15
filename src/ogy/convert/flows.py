"""capability and workflow -> flow; interface -> flow entries. Effects other than a state move have no home."""

from __future__ import annotations

from ogy.convert.coerce import mapping, value, words
from ogy.convert.common import common, reasons
from ogy.convert.model import CONVERTED, LOST, MERGED, IdentityRow, Loss, Note
from ogy.convert.rows import cut_row
from ogy.convert.sentinels import UNKNOWN
from ogy.convert.tracker import Tracker, show
lazy from ogy.convert.links import Context
lazy from ogy.v3.values import Value


def convert_capability(tr: Tracker, ctx: Context) -> dict[str, Value]:
    tr.wait("agreed")
    data = common(tr, ctx)
    realized = reasons(tr, ctx, "realizes")
    if realized:
        data["because"] = list(dict.fromkeys([*data.get("because", []), *realized]))  # type: ignore[list-item]
    return data


def condition_of(tr: Tracker, ctx: Context, raw: Value) -> dict[str, Value] | None:
    """A guard: text, parameters it uses and facts or states it reads; any other link is a listed partial loss."""
    if not isinstance(raw, dict):
        return None
    sub = Tracker(raw, tr.address, "case", ctx.sink, f"{tr.path}when.")
    found: dict[str, Value] = {}
    if sub.has("text"):
        found["text"] = sub.take("text")
    uses: list[str] = []
    reads: list[str] = []
    dropped: list[str] = []
    for link in words(sub.take("reads")):
        target = ctx.ref(link)
        if target is not None and target.startswith("parameter/"):
            uses.append(target)
        elif target is not None and target.startswith("term/") and "#" in target:
            reads.append(target)
        else:
            dropped.append(link)
    sub.partial(
        "reads", value(dropped), "A guard reads parameters, facts or states in v3; this target is none of those or is not converted."
    )
    if uses:
        found["uses"] = value(uses)
    if reads:
        found["reads"] = value(reads)
    sub.finish()
    return found or None


def destination(ctx: Context, then: Value, host: str, steps: set[str], ends: dict[str, str]) -> dict[str, Value] | None:
    """A qualified v3 destination for a v1 `then`: a step of this flow, an end, another flow or a qualified step."""
    if not isinstance(then, str):
        return None
    if then in steps:
        return {"step": f"{host}#steps/{then}"}
    if then in ends:
        ctx.used_ends.add((host, then))
        return {"complete": ends[then]}
    target = ctx.ref(then)
    if target is None:
        return None
    if target.startswith("flow/") and "#steps/" in target:
        return {"step": target}
    return {"flow": target} if target.startswith("flow/") and "#" not in target else None


def moves_of(tr: Tracker, ctx: Context, effects: Value) -> list[dict[str, Value]]:
    """A `move` effect that names a transition becomes a Move; a creation move has no `from`; other effects have no home."""
    moves: list[dict[str, Value]] = []
    for index, raw in enumerate(effects if isinstance(effects, list) else []):
        effect = raw if isinstance(raw, dict) else {}
        on = str(effect.get("on", ""))
        if effect.get("do") == "move" and on in ctx.transitions:
            origin, target = ctx.transitions[on]
            if origin:
                ctx.performed[on] = tr.address
                moves.append({"from": value(origin), "to": target})
            else:
                ctx.created.add(on)
                why = "A creation: v3 checks every Move against a prior state, and creation has none; the entity's initial state stays."
                ctx.sink.losses.append(Loss(tr.address, f"{tr.path}effects.{index}", cut_row("effect", "", why), show(effect)))
        else:
            why = "Only a state move has an outcome field; this effect has no v3 home."
            ctx.sink.losses.append(Loss(tr.address, f"{tr.path}effects.{index}", cut_row("effect", "", why), show(effect)))
    return moves


def local(raw: Value, address: str) -> tuple[str, Value]:
    """A step or end named by its full v1 address of this workflow, as (`step` or `end`, local key); else ("", raw)."""
    if isinstance(raw, str):
        for marker in ("step", "end"):
            prefix = f"{address}/{marker}/"
            if raw.startswith(prefix):
                return marker, raw[len(prefix) :]
    return "", raw


def place(sub: Tracker, ctx: Context, host: str, steps: set[str], ends: dict[str, str]) -> Value:
    """Where an outcome leads; a `then` with no v3 destination is a listed loss and the outcome leads `unknown`."""
    marker, then = local(sub.take("then"), sub.address)
    found: dict[str, Value] | None
    if marker == "end":
        found = {"complete": ends[then]} if isinstance(then, str) and then in ends else None
        if found and isinstance(then, str):
            ctx.used_ends.add((host, then))
    elif marker == "step":
        found = {"step": f"{host}#steps/{then}"} if isinstance(then, str) and then in steps else None
    else:
        found = destination(ctx, then, host, steps, ends)
    if found is None:
        sub.lose("then", "The destination is no step or end of this flow and no converted flow; v3 names it `unknown`.")
    return value(found) if found is not None else UNKNOWN


def outcome(
    tr: Tracker, ctx: Context, key: str, body: Value, kind: str, *, steps: set[str], ends: dict[str, str], host: str
) -> dict[str, Value]:
    sub = Tracker(body if isinstance(body, dict) else {}, tr.address, kind, ctx.sink, f"{tr.path}{kind}s.{key}.")
    found: dict[str, Value] = {"id": key, "label": sub.take("label") if sub.has("label") else key}
    if sub.has("order"):
        sub.take("order")
        if kind == "choice" or key == "otherwise":
            sub.lose("order", "v1 tries a case with a condition by its `order`; a choice or the fallback keeps no order in v3.")
        else:
            ctx.sink.notes.append(Note(tr.address, "a case's `order` is its position among the outcomes", f"{sub.path}order"))
    found["to"] = place(sub, ctx, host, steps, ends)
    when = condition_of(sub, ctx, sub.take("when"))
    if when:
        found["when"] = when
    moves = moves_of(sub, ctx, sub.take("effects"))
    if moves:
        found["moves"] = value(moves)
    sub.finish()
    return found


def priority(item: tuple[str, Value]) -> tuple[int, int | float]:
    """v1 tries cases by their numeric `order`; the case with no `when` (`otherwise`) is last."""
    name, body = item
    order = body.get("order") if isinstance(body, dict) else None
    if name == "otherwise":
        return (2, 0.0)
    if isinstance(order, int | float) and not isinstance(order, bool):
        return (0, order)
    return (1, 0.0)


def timeout_outcome(tr: Tracker, ctx: Context, raw: Value, *, steps: set[str], ends: dict[str, str], host: str) -> dict[str, Value]:
    sub = Tracker(raw if isinstance(raw, dict) else {}, tr.address, "timeout", ctx.sink, f"{tr.path}timeout.")
    found: dict[str, Value] = {"id": "timeout", "label": "Timeout"}
    after = ctx.ref(str(sub.take("after")))
    if after and after.startswith("parameter/"):
        found["after"] = after
    else:
        found["after"] = UNKNOWN
        sub.lose("after", "The timer is no converted parameter; v3 names it `unknown`.")
    found["to"] = place(sub, ctx, host, steps, ends)
    moves = moves_of(sub, ctx, sub.take("effects"))
    if moves:
        found["moves"] = value(moves)
    sub.finish()
    return found


def tail_of(
    sub: Tracker,
    ctx: Context,
    step: dict[str, Value],
    outcomes: list[dict[str, Value]],
    *,
    seen: set[str],
    groups: tuple[object, object],
    scope: tuple[set[str], dict[str, str], str],
) -> None:
    """The timeout outcome, when its id is free, and the selection mode the step's cases and choices imply."""
    cases, choices = groups
    steps, ends, host = scope
    key = sub.path.removeprefix("steps.").rstrip(".")
    if sub.has("timeout"):
        if "timeout" in seen:
            sub.lose("timeout", "A v1 choice or case already uses the outcome id `timeout`; v3 would hold two, and no id is invented.")
        else:
            outcomes.append(timeout_outcome(sub, ctx, sub.take("timeout"), steps=steps, ends=ends, host=host))
            ctx.rows.append(IdentityRow(f"{sub.address}/step/{key}/timeout", f"{host}#outcomes/{key}/timeout", CONVERTED, part="outcomes"))
    if outcomes:
        step["outcomes"] = value(outcomes)
    if "to" in step:
        step["mode"] = "call"
    elif choices:
        step["mode"] = UNKNOWN if cases else "choice"
    elif cases:
        step["mode"] = "automatic"


def step_of(flow: Tracker, ctx: Context, key: str, body: Value, *, steps: set[str], ends: dict[str, str], host: str) -> dict[str, Value]:
    sub = Tracker(body if isinstance(body, dict) else {}, flow.address, "step", ctx.sink, f"steps.{key}.")
    step: dict[str, Value] = {"id": key}
    actor = ctx.ref(str(sub.take("actor"))) if sub.has("actor") else None
    if actor and actor.startswith("actor/"):
        step["who"] = actor
    else:
        step["who"] = UNKNOWN
        sub.lose("actor", "The actor is not a converted v3 actor; v3 names it `unknown`.")
    if sub.has("says"):
        step["does"] = sub.take("says")
    called = ctx.ref(str(sub.take("calls"))) if sub.has("calls") else None
    if called and called.startswith("flow/") and "#" not in called:
        step["to"] = called
    elif sub.has("calls"):
        sub.lose("calls", "The called workflow is not a converted flow.")
    outcomes: list[dict[str, Value]] = []
    sub.wait("agreed")
    cases, choices = mapping(sub.take("cases")), mapping(sub.take("choices"))
    seen: set[str] = set()
    for group, kind in ((sorted(cases.items(), key=priority), "case"), (list(choices.items()), "choice")):
        for name, item in group:
            outcomes.append(outcome(sub, ctx, name, item, kind=kind, steps=steps, ends=ends, host=host))
            order = mapping(item).get("order")
            if isinstance(order, int | float) and not isinstance(order, bool):
                ctx.orders[f"{host}#outcomes/{key}/{name}"] = order
            seen.add(name)
            ctx.rows.append(
                IdentityRow(f"{flow.address}/step/{key}/{kind}/{name}", f"{host}#outcomes/{key}/{name}", CONVERTED, part="outcomes")
            )
    tail_of(sub, ctx, step, outcomes, seen=seen, groups=(cases, choices), scope=(steps, ends, host))
    sub.finish()
    ctx.rows.append(IdentityRow(f"{flow.address}/step/{key}", f"{host}#steps/{key}", CONVERTED, part="steps"))
    return step


def ends_of(tr: Tracker, ctx: Context) -> dict[str, str]:
    ends: dict[str, str] = {}
    for key, body in (tr.take("ends") or {}).items():  # type: ignore[union-attr]
        sub = Tracker(body if isinstance(body, dict) else {}, tr.address, "end", ctx.sink, f"ends.{key}.")
        ends[str(key)] = str(sub.take("says", key))
        sub.wait("agreed")
        sub.finish()
        ctx.rows.append(IdentityRow(f"{tr.address}/end/{key}", None, MERGED, "an end is the text of a `complete` destination", "ends"))
    return ends


def entry_of(tr: Tracker, ctx: Context, host: str, start: str | None, who: Value = None) -> list[dict[str, Value]]:
    """How the flow starts: a schedule, an event, or its declared start step; the source it names is kept when v3 can name it."""
    first = f"{host}#steps/{start}" if start else None
    schedule, event = tr.take("schedule"), tr.take("event")
    entries: list[dict[str, Value]] = []
    timer = ctx.ref(schedule) if isinstance(schedule, str) else None
    moved = ctx.transitions.get(str(event))
    if timer and timer.startswith("parameter/"):
        entries.append({"id": "schedule", "kind": "schedule", "source": timer, **({"to": first} if first else {})})
        if event:
            tr.lose("event", "A flow with a schedule and an event trigger keeps the schedule; the event is not restated.")
    else:
        if schedule:
            tr.lose("schedule", "The schedule names no converted parameter.")
        if moved is not None:
            entries.append({"id": "event", "kind": "event", "source": moved[1], **({"to": first} if first else {})})
            tr.partial("event", str(event), "v3 names the state a transition enters, not the transition itself.")
        elif event:
            tr.lose("event", "The event names no converted transition.")
    if not entries and first:
        source = who if isinstance(who, str) and who.startswith("actor/") else UNKNOWN
        entries.append({"id": "start", "kind": "start", "source": source, "to": first})
    return entries


def lose_unused_ends(tr: Tracker, ctx: Context, host: str, ends: dict[str, str]) -> None:
    """An end is the text of a `complete` destination; one no outcome names has no place in v3, and its sentence is listed."""
    for key, text in ends.items():
        if (host, key) not in ctx.used_ends:
            why = "No outcome of the flow ends in it, so no `complete` destination carries its sentence."
            ctx.sink.losses.append(Loss(tr.address, f"ends.{key}", cut_row("end", "", why), show(text)))
            ctx.rows[:] = [
                IdentityRow(row.v1, None, LOST, why, row.part) if row.v1 == f"{tr.address}/end/{key}" else row for row in ctx.rows
            ]


def convert_workflow(tr: Tracker, ctx: Context, host: str) -> dict[str, Value]:
    tr.wait("agreed")
    data = common(tr, ctx)
    ends = ends_of(tr, ctx)
    ctx.ends[host] = ends
    raw = mapping(tr.take("steps"))
    if not raw and tr.has("steps"):
        tr.lose("steps", "The steps are not a mapping of step key to step.")
    names = set(raw)
    built = {key: step_of(tr, ctx, key, body, steps=names, ends=ends, host=host) for key, body in raw.items()}
    lose_unused_ends(tr, ctx, host, ends)
    marker, start = local(tr.take("start"), tr.address)
    declared = start if isinstance(start, str) and start in names and marker != "end" else None
    if start is not None and declared is None:
        tr.lose("start", "The declared start names no step of the flow.")
    order = ([declared] if declared else []) + [key for key in built if key != declared]
    data["steps"] = value([built[key] for key in order])
    entries = entry_of(tr, ctx, host, declared, built[declared].get("who") if declared else None)
    if entries:
        data["entries"] = value(entries)
        ctx.rows.extend(
            IdentityRow(tr.address, f"{host}#entries/{item['id']}", MERGED, "how the flow starts", "entries") for item in entries
        )
    return data
