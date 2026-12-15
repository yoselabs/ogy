"""entity -> term with owned facts and states. Transitions become outcome moves (see flows); the rest have no home."""

from __future__ import annotations

from ogy.convert.common import common
from ogy.convert.model import CONVERTED, IdentityRow
from ogy.convert.tracker import Tracker
lazy from ogy.convert.links import Context
lazy from ogy.convert.reader import V1Entry
lazy from ogy.v3.values import Value


def facts_of(entry: V1Entry, tr: Tracker, ctx: Context, host: str) -> dict[str, Value]:
    facts: dict[str, Value] = {}
    for key, body in (tr.take("attributes") or {}).items():  # type: ignore[union-attr]
        sub = Tracker(body if isinstance(body, dict) else {}, entry.address, "attribute", ctx.sink, f"attributes.{key}.")
        fact: dict[str, Value] = {}
        if sub.has("says"):
            fact["says"] = sub.take("says")
        sub.wait("agreed")
        sub.finish()
        facts[str(key)] = fact
        ctx.rows.append(IdentityRow(f"{entry.address}/attribute/{key}", f"{host}#facts/{key}", CONVERTED, part="facts"))
    return facts


def states_of(entry: V1Entry, tr: Tracker, ctx: Context, host: str, starts: set[str]) -> dict[str, Value]:
    states: dict[str, Value] = {}
    for key, body in (tr.take("states") or {}).items():  # type: ignore[union-attr]
        sub = Tracker(body if isinstance(body, dict) else {}, entry.address, "state", ctx.sink, f"states.{key}.")
        state: dict[str, Value] = {}
        if sub.has("says"):
            state["says"] = sub.take("says")
        if key in starts:
            state["initial"] = True
        sub.wait("agreed")
        sub.finish()
        states[str(key)] = state
        ctx.rows.append(IdentityRow(f"{entry.address}/state/{key}", f"{host}#states/{key}", CONVERTED, part="states"))
    return states


def transitions_of(entry: V1Entry, tr: Tracker, ctx: Context, host: str) -> set[str]:
    """Remember each transition for the workflows that perform it; a transition with no `from` makes its `to` an initial state."""
    starts: set[str] = set()
    raw = tr.take("transitions") or {}
    for key, raw_body in raw.items():  # type: ignore[union-attr]
        body = raw_body if isinstance(raw_body, dict) else {}
        prefix = f"{entry.address}/state/"
        origin = [f"{host}#states/{str(item).removeprefix(prefix)}" for item in body.get("from") or []]
        target = str(body.get("to")).removeprefix(prefix)
        ctx.transitions[f"{entry.address}/transition/{key}"] = (origin, f"{host}#states/{target}")
        if not body.get("from") and isinstance(body.get("to"), str):
            starts.add(target)
    return starts


def convert_entity(entry: V1Entry, tr: Tracker, ctx: Context, host: str) -> dict[str, Value]:
    tr.wait("agreed")
    data = common(tr, ctx)
    starts = transitions_of(entry, tr, ctx, host)
    facts = facts_of(entry, tr, ctx, host)
    states = states_of(entry, tr, ctx, host, starts)
    if facts:
        data["facts"] = facts
    if states:
        data["states"] = states
    return data
