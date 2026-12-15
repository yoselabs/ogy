"""interface -> an Entry on the flow it serves; goal -> pain.wanted. Both host their content in another entry."""

from __future__ import annotations

from ogy.convert.coerce import value, words
from ogy.convert.model import CONVERTED, MERGED, Conversion, IdentityRow, Loss
from ogy.convert.rows import cut_row
from ogy.convert.sentinels import UNKNOWN
from ogy.convert.tracker import Tracker, show
lazy from ogy.convert.links import Context
lazy from ogy.convert.reader import V1Entry
lazy from ogy.v3.values import Value


def place_interface(entry: V1Entry, tr: Tracker, ctx: Context, out: Conversion) -> None:
    """Each served step gets an interaction entry on its flow, under the interface's own id; a second one on the same flow
    would need an invented id, so it is a listed gap. An interface that serves no converted step is lost whole."""
    tr.wait("agreed")
    via = tr.take("invoked_as")
    placed = 0
    unplaced: list[str] = []
    for link in words(tr.take("serves")):
        target = ctx.ref(link)
        flow, _, part = (target or "").partition("#steps/")
        if flow not in out.entries or not part:
            unplaced.append(link)
            continue
        entries = out.entries[flow].setdefault("entries", [])
        if entry.ident in {item["id"] for item in entries}:  # type: ignore[union-attr]
            unplaced.append(link)
            ctx.sink.losses.append(
                Loss(
                    entry.address,
                    "serves",
                    cut_row("interface", "serves", "The flow already has an entry with this id; no id is invented for a second one."),
                    link,
                )
            )
            continue
        who = next((step.get("who") for step in out.entries[flow].get("steps", []) if step.get("id") == part), None)  # type: ignore[union-attr]
        source = who if isinstance(who, str) and who.startswith("actor/") else UNKNOWN
        body: dict[str, Value] = {"id": entry.ident, "kind": "interaction", "source": source, "to": target}
        if isinstance(via, str):
            body["via"] = via
        entries.append(body)  # type: ignore[union-attr]
        ctx.rows.append(IdentityRow(entry.address, f"{flow}#entries/{entry.ident}", MERGED, f"interaction entry on {target}", "entries"))
        placed += 1
    if not placed:
        why = "It serves no converted step, so no flow can hold its entry."
        ctx.sink.losses.append(Loss(entry.address, "", cut_row("interface", "", why), show(entry.data.get("says"))))
        ctx.rows.append(IdentityRow(entry.address, None, "lost", "serves no converted step"))
    elif unplaced:
        tr.partial("serves", value(unplaced), "These served steps have no converted step or no free entry id.")


def place_goal(entry: V1Entry, tr: Tracker, ctx: Context, out: Conversion) -> None:
    """The goal sentence becomes `wanted` on its pain. A pain keeps one `wanted`; a second goal is lost by name."""
    tr.wait("agreed")
    pain = ctx.goal_pain.get(entry.address)
    says = tr.take("says")
    others = {name: [link for link in words(entry.data.get(name)) if ctx.ref(link) != pain] for name in ("for", "because")}
    tr.take("for")
    tr.take("because")
    if pain is None or pain not in out.entries:
        ctx.sink.losses.append(Loss(entry.address, "", cut_row("goal", "", "No converted pain hosts this goal's `wanted`."), show(says)))
        ctx.rows.append(IdentityRow(entry.address, None, "lost", "no pain to host wanted"))
        for name in ("says", "for", "because"):
            tr.lose(name, "No converted pain hosts this goal.")
        return
    if "wanted" in out.entries[pain]:
        ctx.sink.losses.append(
            Loss(entry.address, "says", cut_row("goal", "", "The pain already has a `wanted`; v3 holds one."), show(says))
        )
        ctx.rows.append(IdentityRow(entry.address, pain, "lost", "second goal of one pain"))
        tr.taken["says"] = "lost"
        return
    out.entries[pain]["wanted"] = says
    for name, links in others.items():
        tr.partial(name, value(links), "A goal's `wanted` sits on one pain; its other pains have no home.")
    ctx.rows.append(IdentityRow(entry.address, f"{pain}", CONVERTED, "pain.wanted", "wanted"))
