"""The lints of `tracked`, the parent read and `followed_by`, in two kinds: a declaration that is wrong is a load problem (an error
at once); one that is missing is work left, listed by `ogy work` under the kind file (`owed`), because the kind files are filled in
a later slice and error-first (principle error-first) prefers a work item to a silent pass or a warning, which this tool has none of.

Built here: decision software/ontology/decision/which-kinds-need-proof, answered every-kind-says-how-it-is-tracked.
Built here: decision software/ontology/decision/links-read-unless-reasoned, answered read-unless-reasoned.
"""

lazy from collections.abc import Mapping

from ogy.hops import BACK
from ogy.kindinput import PARENT_INPUT, Input, Record, Track
from ogy.kinds import ANY, LINKING, Kind
lazy from ogy.declared import Declared


def reads_parent(kind: Kind) -> bool:
    """A part that reads its parent (`input: {"^": content}`): a row its step, a step its workflow."""
    return PARENT_INPUT in kind.input


def declared_problems(kinds: Mapping[str, Kind], declared: Declared, name: str, kind: Kind) -> list[str]:
    """What a kind file declares wrongly: a parent read on a kind that is no part, of anything but `content`, or that its parent
    reads back; `followed_by` on a kind that is not a `reason`, or naming no backward link field that leads to the kind; a kind
    that needs proof tracked as carried, reason or record, which have no built line; proof or place with no `needs_proof`."""
    found: list[str] = []
    if reads_parent(kind):
        if kind.shape.value != "inline":
            found.append(f"{name}.input.{PARENT_INPUT}: only a part reads its parent")
        if kind.input[PARENT_INPUT] is not Input.CONTENT:
            found.append(f"{name}.input.{PARENT_INPUT}: a part reads its parent's content")
    if reads_parent(kind) and _cycle(kinds, name):
        found.append(f"{name}.input.{PARENT_INPUT}: its parent reads its content back, a cycle the build hash cuts by visit order")
    if kind.followed_by and kind.tracked is not Track.REASON:
        found.append(f"{name}: followed_by belongs to a kind tracked as a reason")
    found += [
        f"{name}.followed_by: {hop!r} names no link field that leads to {name} (`<-field`)"
        for hop in kind.followed_by
        if not _follows(kinds, declared, name, hop)
    ]
    if kind.proves and (isinstance(kind.tracked, Record) or kind.tracked in (Track.CARRIED, Track.REASON)):
        found.append(f"{name}: needs proof, so it is tracked as proof or place, not as {_how(kind)}")
    if kind.tracked in (Track.PROOF, Track.PLACE) and not kind.proves:
        found.append(f"{name}: tracked as {kind.tracked}, so its entries need proof (`needs_proof`)")
    return found


def _cycle(kinds: Mapping[str, Kind], name: str) -> bool:
    """Whether the content of `name` is read back through its parent: along the parent reads (`^`) and the whole reads of parts
    (`attribute: content`), never a read by address. A cycle through content links of other fields is outside it: the build
    hash cuts it at the entry asked first and memoises nothing computed across a cut, so no hash depends on the order of asking
    (decision software/ontology/decision/links-read-unless-reasoned)."""
    seen: set[str] = set()
    todo = [parent for parent in kinds[name].part_of if parent in kinds]
    while todo:
        at = todo.pop()
        if at == name:
            return True
        if at in seen:
            continue
        seen.add(at)
        todo += [key for key, given in kinds[at].input.items() if given is Input.CONTENT and key in kinds and kinds[key].is_part(at)]
        todo += [parent for parent in kinds[at].part_of if reads_parent(kinds[at]) and parent in kinds]
    return False


def _how(kind: Kind) -> str:
    return "record" if isinstance(kind.tracked, Record) else str(kind.tracked)


def _follows(kinds: Mapping[str, Kind], declared: Declared, name: str, hop: str) -> bool:
    """`<-field`: some kind's link field, or a common one, may name this kind."""
    if not hop.startswith(BACK):
        return False
    field = hop[len(BACK) :]
    specs = [declared.common.get(field), *(kind.fields.get(field) for kind in kinds.values())]
    return any(spec is not None and spec.type in LINKING and {name, ANY} & set(spec.to) for spec in specs)


def _links(declared: Declared, kind: Kind) -> dict[str, object]:
    """Each link field of the kind, the common ones too, with the input the kind gives it (None: it gives none)."""
    specs = {**declared.common, **kind.fields}
    return {field: kind.input.get(field, spec.input) for field, spec in specs.items() if spec.type in LINKING}


def owed(kinds: Mapping[str, Kind], declared: Declared) -> list[tuple[str, str]]:
    """The declarations a kind file lacks, each kind with what it owes in one line: its `tracked`, the `input` of each link field
    of a tracked kind (a kind that needs proof counts), the reason of each `none`, the `followed_by` of a reason kind."""
    out: list[tuple[str, str]] = []
    for name, kind in sorted(kinds.items()):
        gaps: list[str] = []
        if kind.tracked is None:
            gaps.append("says nothing about how a change to it is noticed: `tracked: proof|place|carried|reason|{record: <why>}`")
        if (kind.tracked is not None and not isinstance(kind.tracked, Record)) or (kind.tracked is None and kind.proves):
            links = _links(declared, kind)
            gaps += [
                f"{field}: a link with no input: `content`, picked fields or parts, or `{{none: <why>}}`"
                for field in links
                if links[field] is None
            ]
            gaps += [f"{field}: input none needs a reason: `input: {{none: <why>}}`" for field in links if links[field] is Input.NONE]
        if kind.tracked is Track.REASON and not kind.followed_by:
            gaps.append("a reason names what follows from it: `followed_by: [<-because]`")
        if gaps:
            out.append((name, "; ".join(gaps)))
    return out
