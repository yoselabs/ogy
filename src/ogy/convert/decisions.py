"""decision, rule and principle: one v3 decision each; owner answers are not converted (they wait for phase 4b)."""

from __future__ import annotations

from ogy.convert.coerce import mapping, value, words
from ogy.convert.common import common, reasons, sources
from ogy.convert.model import CONVERTED, IdentityRow, Loss, Note
from ogy.convert.rows import cut_row
from ogy.convert.tracker import Tracker, show
lazy from ogy.convert.links import Context
lazy from ogy.convert.reader import V1Entry
lazy from ogy.v3.values import Value

PATCH_FIELDS = {
    "quantity": {"says": "says", "is": "value", "unit": "unit", "src": "src"},
    "enum": {"says": "says", "members": "value", "src": "src"},
    "actor": {"says": "says", "nature": "nature", "src": "src"},
    "term": {"says": "says", "avoid": "avoid", "src": "src"},
    "pain": {"says": "says", "src": "src"},
    "goal": {"says": "wanted"},
    "decision": {"question": "says", "src": "src"},
    "rule": {"says": "says", "src": "src"},
    "principle": {"says": "says", "src": "src"},
    "capability": {"says": "says", "src": "src"},
    "workflow": {"says": "says", "src": "src"},
}


def kind_of(address: str) -> str:
    parts = address.split("/")
    return parts[1] if parts[0] == "constitution" else parts[2] if len(parts) > 2 else ""


def value_of(name: str, raw: Value) -> Value:
    if name == "src":
        return value(sources(raw))
    return value(words(raw)) if name in {"members", "avoid"} else raw


def patch_of(tr: Tracker, ctx: Context, option: str, address: str, patch: Value) -> Value:
    """One sparse patch of an option, its v1 field names read as v3 fields; fields with no v3 name are losses."""
    where = f"options.{option}.sets.{address}"
    if patch is None:
        return None
    fields = PATCH_FIELDS.get(kind_of(address), {})
    result: dict[str, Value] = {}
    for name, raw in mapping(patch).items():
        if name in fields:
            result[fields[name]] = value_of(name, raw)
        else:
            why = "A patch field with no v3 name; the v1 option's effect on it cannot be restated."
            ctx.sink.losses.append(Loss(tr.address, f"{where}.{name}", cut_row(kind_of(address), name, why), show(raw)))
    return result


def join(first: Value, second: Value) -> Value:
    """Two patches on one target merge when both are field maps with no field in common; otherwise None."""
    if isinstance(first, dict) and isinstance(second, dict) and not set(first) & set(second):
        return {**first, **second}
    return None


def sets_of(tr: Tracker, ctx: Context, option: str, raw: Value) -> dict[str, Value]:
    """An option's effects as v3 patches. An effect with no faithful v3 form is a listed loss, never a changed meaning."""
    sets: dict[str, Value] = {}
    for address, patch in mapping(raw).items():
        where = f"options.{option}.sets.{address}"
        kind = kind_of(address)
        target = ctx.ref(address)
        why = ""
        if target is None or "#" in target:
            why = "The target has no v3 entry: it is cut, merged, refused or a part with no qualified key."
        elif kind == "rule" and address in ctx.plan.merged:
            why = "The rule merged into a decision, whose says is the question: an effect on the rule sentence has no v3 form."
        elif kind == "goal" and patch is None:
            why = "A goal became the `wanted` of its pain; removing it alone is not a v3 patch."
        if why or target is None:
            ctx.sink.losses.append(Loss(tr.address, where, cut_row(kind, "", why), show(patch)))
            continue
        made = patch_of(tr, ctx, option, address, patch)
        if target in sets:
            joined = join(sets[target], made)
            if joined is None:
                why = "Two v1 targets became one v3 entry and their effects overlap; the later effect is not restated."
                ctx.sink.losses.append(Loss(tr.address, where, cut_row(kind, "", why), show(patch)))
                continue
            made = joined
        sets[target] = made
    return sets


def options_of(tr: Tracker, ctx: Context, host: str) -> list[dict[str, Value]]:
    found: list[dict[str, Value]] = []
    raw = tr.take("options")
    if raw and not isinstance(raw, dict):
        tr.lose("options", "The options are not a mapping of option id to option, so none could be read.")
    for key, body in mapping(raw).items():
        sub = Tracker(mapping(body), tr.address, "option", ctx.sink, f"options.{key}.")
        option: dict[str, Value] = {"id": key}
        ctx.rows.append(IdentityRow(f"{tr.address}/option/{key}", f"{host}#options/{key}", CONVERTED, part="options"))
        if sub.has("label"):
            option["label"] = sub.take("label")
        if sub.has("sets"):
            sets = sets_of(tr, ctx, key, sub.take("sets"))
            if sets:
                option["sets"] = sets
        sub.wait("decided", "decided_of")
        sub.finish()
        found.append(option)
    return found


def proposal_of(tr: Tracker) -> dict[str, Value] | None:
    if not tr.has("proposal"):
        return None
    sub = tr.sub("proposal", "proposal")
    found = {name: sub.take(name) for name in ("chose", "why", "heard") if sub.has(name)}
    sub.finish()
    return found


def constrained(tr: Tracker, ctx: Context) -> tuple[list[str], list[str]]:
    """The references a rule's `constrains` resolves to, and the links with no v3 entry."""
    kept: list[str] = []
    dropped: list[str] = []
    for link in words(tr.take("constrains")):
        ref = ctx.ref(link)
        if ref is None:
            dropped.append(link)
        else:
            kept.append(ref)
    return kept, dropped


def convert_decision(tr: Tracker, ctx: Context, host: str, rule: V1Entry | None = None, rule_tr: Tracker | None = None) -> dict[str, Value]:
    """The decision of a v1 decision entry; a rule of the same id lends its applies_to, sources and reasons."""
    tr.wait("agreed", "answers")
    data: dict[str, Value] = {}
    says = tr.take("question")
    if isinstance(says, str):
        data["says"] = says
    because = reasons(tr, ctx, "because")
    src = sources(tr.take("src"))
    applies: list[str] = []
    if rule is not None and rule_tr is not None:
        rule_tr.wait("agreed")
        because += reasons(rule_tr, ctx, "because")
        src += sources(rule_tr.take("src"))
        applies, dropped = constrained(rule_tr, ctx)
        rule_tr.partial("constrains", value(dropped), "A rule constrains entries; these have no converted v3 entry to apply to.")
    if because:
        data["because"] = value(list(dict.fromkeys(because)))
    if src:
        data["src"] = value(src)
    options = options_of(tr, ctx, host)
    if options:
        data["options"] = value(options)
    proposal = proposal_of(tr)
    if proposal:
        data["proposal"] = proposal
    if applies:
        data["applies_to"] = value(applies)
    return data


def convert_rule(entry: V1Entry, tr: Tracker, ctx: Context) -> dict[str, Value]:
    """A rule with no decision of its id: its sentence becomes the decision's `says`, with no options. Reviewed in 4b."""
    tr.wait("agreed")
    data = common(tr, ctx)
    applies, dropped = constrained(tr, ctx)
    tr.partial("constrains", value(dropped), "A rule constrains entries; these have no converted v3 entry to apply to.")
    if applies:
        data["applies_to"] = value(applies)
    ctx.sink.notes.append(
        Note(entry.address, "rule became a decision whose says is the rule sentence; it has no options yet", show(data.get("says", "")))
    )
    return data


def convert_principle(tr: Tracker, ctx: Context) -> dict[str, Value]:
    """A principle is a settled decision in the constitution area; its `why` is a reason only when it names a pain or decision."""
    tr.wait("agreed")
    data = common(tr, ctx)
    why = tr.take("why")
    target = ctx.ref(why) if isinstance(why, str) else None
    if target is not None and target.split("/")[0] in {"pain", "decision"} and "because" not in data:
        data["because"] = [target]
    elif why:
        tr.lose("why", "A principle's why is text, or a reference beside its `because`; v3 `because` keeps the references of `because`.")
    return data
