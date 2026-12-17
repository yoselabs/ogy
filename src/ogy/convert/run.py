"""The dry run: read v1, plan identities, convert, carry the ledgers, validate with v3. Nothing is written."""

from __future__ import annotations

lazy from pathlib import Path

from ogy.convert.answers import emit_answers
from ogy.convert.build import build
from ogy.convert.coerce import words
from ogy.convert.interfaces import place_goal, place_interface
from ogy.convert.links import Context
from ogy.convert.model import CONVERTED, LOST, MERGED, OPEN, REFUSED, Conversion, FieldRow, Gate, IdentityRow, Loss, Note, V1History
from ogy.convert.plan import Plan, identity_rows, plan_identities, v3_area
from ogy.convert.reader import V1Entry, read_v1
from ogy.convert.removed import convert_ledgers
from ogy.convert.rows import cut_row
from ogy.convert.sentinels import sentinel_losses, strip
from ogy.convert.sweep import sweep_value
from ogy.convert.tracker import Sink, Tracker, show
from ogy.v3.history import History, read_content, validate_history
from ogy.v3.history_events import read_event
from ogy.v3.model import Record, validate_entry
lazy from ogy.v3.values import Value

ORDER = {"entity": 0, "decision": 1, "rule": 1, "principle": 1, "workflow": 2, "capability": 2}


def goal_pains(entries: list[V1Entry], plan: Plan) -> dict[str, str]:
    """Which converted pain each goal belongs to, read from the goal's `for` (or its pain `because`)."""
    found: dict[str, str] = {}
    hosted: set[str] = set()
    for entry in entries:
        if entry.kind != "goal":
            continue
        links = [*words(entry.data.get("for")), *words(entry.data.get("because"))]
        for link in links:
            target = plan.v3(link)
            if target and target.startswith("pain/") and target not in hosted:
                found[entry.address] = target
                hosted.add(target)
                break
    return found


def under(address: str, failed: set[str]) -> bool:
    return any(address == f or address.startswith(f + "/") for f in failed)


def fail(out: Conversion, ctx: Context, entry: V1Entry, partners: dict[str, list[V1Entry]], error: Exception) -> None:
    """A build that raised: the entry, and the entries merged into it, are refused and listed whole; whatever the half-built mapper
    reported for them is taken back, so neither stays `merged` and no row points into a destination that was never written."""
    plan = ctx.plan
    members = [entry, *partners.get(entry.address, [])]
    why = f"could not be read: {error}"
    failed = {member.address for member in members}
    for member in members:
        plan.accepted.pop(member.address, None)
        plan.merged.pop(member.address, None)
        plan.refused[member.address] = why
    out.unread.append((entry.address, why))
    ctx.rows[:] = [row for row in ctx.rows if not under(row.v1, failed)]
    ctx.sink.losses[:] = [loss for loss in ctx.sink.losses if not under(loss.v1, failed)]
    ctx.sink.notes[:] = [note for note in ctx.sink.notes if not under(note.v1, failed)]
    ctx.sink.fields[:] = [row for row in ctx.sink.fields if not under(row.v1, failed)]
    out.identity_map[:] = [row for row in out.identity_map if not under(row.v1, failed)]
    out.identity_map.extend(IdentityRow(address, None, REFUSED, why) for address in sorted(failed))


def account_unconverted(entry: V1Entry, ctx: Context, plan: Plan, out: Conversion) -> None:
    """Entries with no entry of their own: refused ones are listed whole; cut ones lose each field by name."""
    if entry.address in plan.refused:
        reason = plan.refused[entry.address]
        out.fields.extend(FieldRow(entry.address, name, REFUSED) for name in entry.data)
        ctx.sink.losses.append(
            Loss(
                entry.address,
                "",
                f"id clash refused (coordinator decision 2026-12-15): {reason}",
                show(entry.data.get("says") or entry.data.get("question")),
            )
        )
        return
    tr = Tracker(entry.data, entry.address, entry.kind, ctx.sink)
    tr.wait("agreed")
    tr.finish(top=True)
    ctx.sink.losses.append(Loss(entry.address, "", cut_row(entry.kind, ""), show(entry.data.get("says"))))
    out.identity_map.append(IdentityRow(entry.address, None, LOST, "no v3 entry"))


def account_folded(entry: V1Entry, ctx: Context) -> None:
    """An area of one name in both layers is one v3 area: the second layer's text has no field of its own."""
    ctx.sink.notes.append(
        Note(entry.address, "area of the same name in the other layer folded into one v3 area (the layers principle is open)")
    )
    tr = Tracker(entry.data, entry.address, "area", ctx.sink)
    tr.finish(top=True)


def validate(out: Conversion) -> None:
    """v3 reads every entry and the whole history: a dangling reference, a reused id or a malformed event is listed."""
    entries: dict[str, Record] = {}
    owners = {row.v3.partition("#")[0]: row.v1 for row in reversed(out.identity_map) if row.v3 and row.status in {CONVERTED, MERGED}}
    for address, data in out.entries.items():
        try:
            entries[address] = validate_entry(strip(data), address)
            out.losses.extend(sentinel_losses(owners.get(address, address), str(data["kind"]), data))
        except ValueError as error:
            out.invalid.append((address, str(error)))
        out.entries[address] = strip(data)  # type: ignore[assignment]
    try:
        events = {key: read_event(key, event) for key, event in out.events.items()}
        content = {key: read_content(key, data) for key, data in out.content.items()}
        validate_history(History(events, content), entries)
    except ValueError as error:
        out.invalid.append(("history", str(error)))


def convert_kb(root: Path, gate: Gate = OPEN, history: V1History | None = None) -> Conversion:
    read = read_v1(root)
    plan = plan_identities(read.entries)
    sink = Sink()
    ctx = Context(plan, sink, goal_pains(read.entries, plan))
    ctx.entries = read.entries
    ctx.gate = gate
    out = Conversion(built_files=read.built_files, built_lines=read.built_lines, unread=read.unread, merged_pairs=plan.pairs)
    out.identity_map.extend(identity_rows(read.entries, plan))
    by_address = {e.address: e for e in read.entries}
    partners: dict[str, list[V1Entry]] = {}
    for other, host in plan.hosted_by.items():
        partners.setdefault(host, []).append(by_address[other])
    hosted = [e for e in read.entries if e.address in plan.accepted]
    for entry in sorted(hosted, key=lambda e: ORDER.get(e.kind, 0)):
        try:
            out.entries[plan.accepted[entry.address]] = build(entry, ctx, plan.accepted[entry.address], partners.get(entry.address, []))
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError) as error:
            fail(out, ctx, entry, partners, error)
    for entry in read.entries:
        if entry.address in plan.refused:
            account_unconverted(entry, ctx, plan, out)
        elif entry.kind == "goal":
            tr = Tracker(entry.data, entry.address, "goal", sink)
            tr.take("id")
            place_goal(entry, tr, ctx, out)
            tr.finish(top=True)
        elif entry.kind == "interface":
            tr = Tracker(entry.data, entry.address, "interface", sink)
            tr.take("id")
            place_interface(entry, tr, ctx, out)
            tr.finish(top=True)
        elif entry.address in plan.folded:
            account_folded(entry, ctx)
        elif entry.address not in plan.merged and entry.address not in plan.accepted:
            account_unconverted(entry, ctx, plan, out)
    finish(out, ctx, read.removed)
    emit_answers(out, read.entries, plan, history)
    validate(out)
    out.losses.sort(key=lambda row: (row.v1, row.name))
    out.merged_pairs = len({v3 for v3 in plan.merged.values() if v3 in out.entries})
    return out


def add_constitution_area(out: Conversion) -> None:
    """v3 names the area its constitution lives in (`area/principles`); v1 had a layer folder and no area entry, so this one entry is
    the converter's own, with a row in the identity map. It is written only when a converted entry sits in that area."""
    area = v3_area("constitution")
    if f"area/{area}" in out.entries or not any(data.get("area") == area for data in out.entries.values()):
        return
    says = "The principles every decision is judged against."
    out.entries[f"area/{area}"] = {"id": area, "kind": "area", "area": area, "says": says}
    note = "the v1 layer folder; v3 names its constitution area"
    out.identity_map.append(IdentityRow("constitution", f"area/{area}", CONVERTED, note))


def finish(out: Conversion, ctx: Context, removed: list[tuple[str, dict[str, Value]]]) -> None:
    for address, (_, target) in ctx.transitions.items():
        performed = ctx.performed.get(address) in ctx.plan.accepted  # a refused workflow performs nothing
        status = MERGED if performed else LOST
        out.identity_map.append(
            IdentityRow(address, target if performed else None, status, "moves on the outcomes that perform it", "transitions")
        )
        if not performed:
            why = (
                "Only a creation performs it, and a v3 Move needs a prior state; the initial state stays."
                if address in ctx.created
                else "No converted outcome performs it, so no Move names it."
            )
            ctx.sink.losses.append(Loss(address, "", cut_row("transition", "", why), show(target)))
            owner = address.split("/transition/")[0]
            ctx.sink.fields[:] = [
                FieldRow(row.v1, row.name, "partial") if (row.v1, row.name, row.status) == (owner, "transitions", "converted") else row
                for row in ctx.sink.fields
            ]
    convert_ledgers(out, ctx, removed)
    for entry in ctx.entries:
        sweep_value(entry.address, entry.data, entry.census, ctx.sink, top_fields=True)
    add_constitution_area(out)
    out.identity_map.extend(ctx.rows)
    out.losses.extend(ctx.sink.losses)
    out.notes.extend(ctx.sink.notes)
    out.fields.extend(ctx.sink.fields)
    out.refusals.extend(ctx.plan.refusals)
