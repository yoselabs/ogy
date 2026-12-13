"""Resolve typed references in base and option-produced snapshots."""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Literal

from ogy.v3.candidates import candidate_options, candidate_projections, decision_body, invalid_selections, option_snapshot
from ogy.v3.identities import collision_key, validate_identity
from ogy.v3.model import COMMON, KINDS, SHAPES, Record, ShapeError, reference_form, same_literal, text_matches, validate_entry
from ogy.v3.rules import Rule
from ogy.v3.snapshot import Context
from ogy.v3.values import is_known
lazy from ogy.v3.snapshot import Snapshot

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator


type Category = Literal["structure", "observation", "approval", "verification", "hint", "integrity"]


@dataclass(frozen=True, eq=False)
class Finding:
    variant: Rule
    subject: str
    text: str
    accepted_by: str = ""
    addresses: tuple[str, ...] = ()
    field_path: str = ""
    obligation: str = ""
    result: str = ""
    occurrence: tuple[str | int, ...] = ()
    snapshot: Context = field(default_factory=Context, compare=False)
    obligation_subject: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.variant, Rule):
            message = "finding requires a registered rule variant"
            raise TypeError(message)
        object.__setattr__(self, "addresses", tuple(dict.fromkeys((self.subject, *self.addresses, *references(self.accepted_by)))))
        object.__setattr__(self, "obligation_subject", self.obligation_subject or self.subject)
        if not self.occurrence and self.field_path:
            parts = re.finditer(r"\[(\d+)\]|([^./\[\]]+)", self.field_path)
            object.__setattr__(self, "occurrence", tuple(int(part[1]) if part[1] is not None else part[2] for part in parts))

    @property
    def check(self) -> str:
        return self.variant.check

    @property
    def hint(self) -> bool:
        return not self.variant.blocking

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Finding) and self.identity == other.identity

    def __hash__(self) -> int:
        return hash(self.identity)

    def __lt__(self, other: Finding) -> bool:
        return self.identity < other.identity

    def line(self) -> str:
        status = f"accepted gap ({self.accepted_by}) " if self.accepted_by else ""
        return f"{self.check} {self.subject} {status}{self.text}"

    @property
    def responsible_party(self) -> Literal["agent", "owner"]:
        if self.check in {"R1", "R2"} or self.variant == Rule.PROTECTION_RECORD:
            return "agent"
        # Only meaning-preserving repairs need no answer; no effective grants exist yet.
        structural = self.check in {"R1", "R2", "C1", "C1a", "C1c", "C2b", "C3a", "C4a", "C4b", "C4c"}
        selection = self.field_path == "answer" or self.field_path.startswith("answer.")
        return (
            "agent"
            if self.check == "V1a" or self.variant == Rule.CONTRACT_SUCCESS or (structural and not (selection or self.accepted_by))
            else "owner"
        )

    @property
    def category(self) -> Category:
        if self.hint:
            return "hint"
        if self.check in {"R1", "R2", "R3"}:
            return "integrity"
        if self.check == "C1c":
            return "observation"
        if self.check in {"C9d", "C10a"}:
            return "approval"
        if self.check in {"V1a", "V1b"}:
            return "verification"
        return "structure"

    @property
    def next_action(self) -> str:
        if self.responsible_party == "owner":
            if self.check == "R3":
                decision = next((address for address in self.addresses if address.startswith("decision/")), self.subject)
                return f"ask: {decision}"
            target = self.accepted_by or self.subject
            if self.accepted_by:
                return f"ask: Should {target}'s accepted limitation be retained or replaced?"
            if self.field_path == "answer" or self.field_path.startswith("answer."):
                return f"ask: Which option should {target} choose?"
            if self.check == "C6a":
                return f"ask: What exact value and unit should {target} use?"
            fact = "/".join(filter(None, (self.field_path or self.obligation or self.check, self.result)))
            return f"ask: What choice should govern {target} ({fact})?"
        actions = {
            "R1": "Correct the invalid format, shape or identity.",
            "R2": "Show the changed targets again before retrying.",
            "R3": "Preserve approved meaning and obtain valid authority.",
            "C1": "Repair the typed reference or local selection.",
            "C1a": "Repair the typed reference or local selection.",
            "C1c": "Supply an inspectable source location and revision.",
            "C2b": "Compare the competing definitions.",
            "C3a": "Use the canonical term in context.",
            "C4a": "Recover the reason; propose any remaining choice.",
            "C4b": "Trace the reason to a pain or settled constitution decision.",
            "C4c": "Justify the modeled data through its consuming behavior.",
            "C5a": "Connect the flow and its steps to a valid start.",
            "C5b": "Declare outcome selection and explain its guards.",
            "C5c": "Declare an action and explicit onward responsibility.",
            "C5d": "Declare result descriptions and handling for each call obligation.",
            "C5f": "Recover timing; propose any unknown duration for owner review.",
            "C5g": "Repair the state lifecycle and its reachable moves.",
            "C5h": "Describe the route and its participants.",
            "C6a": "Supply the exact parameter value and unit.",
            "C6b": "Identify the parameter's consumer.",
            "C6c": "Identify a writer, provider or grounded derivation.",
            "C7a": "Link a response, proposal or deferral to the pain.",
            "C8a": "Provide distinct alternatives or a typed fill-in.",
            "C9d": "Resolve overlapping assignments with explicit supersession.",
            "C10a": "Compare the claimed meaning with the effective answer.",
            "V1a": "Rerun the selected contract with current host, inputs, runner and code snapshot.",
            "V1b": "Request a passing run of the selected contract.",
        }
        return actions[self.check]

    def details(self) -> str:
        requested = f" | requested revision: {self.snapshot.requested_revision}" if self.snapshot.requested_revision != "." else ""
        return (
            f" | category: {self.category} | snapshot: {self.snapshot.revision or 'none'}"
            f" | responsible: {self.responsible_party} | next: {self.next_action}"
            f"{requested}"
        )

    @property
    def identity(self) -> tuple[str, Rule, str, tuple[tuple[str, str], ...], tuple[str, ...]]:
        path = tuple((type(part).__name__, str(part)) for part in self.occurrence)
        return self.check, self.variant, self.subject, path, tuple(sorted(self.addresses))


@dataclass(frozen=True)
class Link:
    target: str
    kinds: tuple[str, ...]
    part: str = ""
    parent: str = ""
    patch_target: bool = False
    implicit_area: bool = False
    field_path: str = ""
    occurrence: tuple[str | int, ...] = ()


def references(value: str | list[str]) -> Iterator[str]:
    """Select addresses from explicit diagnostic fields, never from entry text."""
    if isinstance(value, str):
        base, _, part = value.partition("#")
        kind, slash, identity = base.partition("/")
        parts_valid = all(text_matches(piece, "id") for piece in part.split("/")) if "#" in value else True
        if kind in KINDS and slash and text_matches(identity, "id") and parts_valid:
            yield value
    elif isinstance(value, list):
        for item in value:
            yield from references(item)


def field_link(record: Record, shape: str, key: str, form: str, target: str, *, owner: str) -> Link:
    pieces = form.split(":")
    kinds = tuple(pieces[1].split("|")) if len(pieces) > 1 else KINDS
    part = pieces[2] if len(pieces) > 2 else ""
    if form == "reason":
        kinds = ("pain", "decision")
    if shape == "Entry" and key == "source":
        entry_kind = record.text("kind")
        kinds = {"start": ("actor",), "interaction": ("actor",), "event": ("flow", "term"), "schedule": ("parameter",)}[entry_kind]
        part = "outcomes|states" if entry_kind == "event" else ""
    parent = owner if (shape, key) in {("Entry", "to"), ("Destination", "step")} else ""
    return Link(target, kinds, part, parent)


def field_links(record: Record, shape: str, key: str, form: str, owner: str, *, historical: bool) -> Iterator[Link]:
    multiple = form.startswith("links") or form == "reason"
    value = record.value(key)
    targets = value if multiple and isinstance(value, list) else [value]
    for index, target in enumerate(targets):
        if not isinstance(target, str) or not target or ("-or:" in form and target in form.split(":")[1].split("|")):
            continue
        path = f"{key}[{index}]" if form.startswith("links") or form == "reason" else key
        link = Link(target, KINDS) if historical or "-or:" in form else field_link(record, shape, key, form, target, owner=owner)
        yield replace(link, field_path=path, occurrence=(key, index) if form.startswith("links") or form == "reason" else (key,))


def walk(
    record: Record,
    shape: str,
    owner: str,
    subject: str,
    *,
    historical: bool = False,
    path: str = "",
    occurrence: tuple[str | int, ...] = (),
) -> Iterator[tuple[str, Link]]:
    """Extract declared references, preserving each occurrence and its patch role."""
    fields = {**COMMON, **SHAPES[shape]} if shape in KINDS else SHAPES[shape]
    for key, form in fields.items():
        value = record.sets() if shape == "Option" and key == "sets" else record.value(key)
        if key not in record.data or value is None or (not isinstance(value, (list, dict)) and not is_known(value)):
            continue
        if key == "area" and shape in KINDS:
            yield (
                subject,
                Link(f"area/{record.text(key)}", ("area",), implicit_area=True, field_path=f"{path}{key}", occurrence=(*occurrence, key)),
            )
        elif reference_form(form):
            yield from (
                (subject, replace(link, field_path=f"{path}{link.field_path}", occurrence=(*occurrence, *link.occurrence)))
                for link in field_links(record, shape, key, form, owner, historical=historical)
            )
        elif form.startswith("list:"):
            for index, part in enumerate(record.records(key)):
                identity = part.text("id")
                local = f"{subject}/{key}/{identity}" if "#" in subject else f"{owner}#{key}/{identity}"
                if key == "outcomes" and not historical:
                    local = f"{owner}#outcomes/{record.text('id')}/{identity}"
                field_path = f"{key}/{identity}" if "id" in part.data else f"{key}[{index}]"
                yield from walk(
                    part,
                    form.split(":")[1],
                    owner,
                    local,
                    historical=historical,
                    path=f"{path}{field_path}.",
                    occurrence=(*occurrence, key, identity if "id" in part.data else index),
                )
        elif form.startswith("map:"):
            for identity, part in record.mapping(key).items():
                yield from walk(
                    part,
                    form.split(":")[1],
                    owner,
                    f"{owner}#{key}/{identity}",
                    historical=historical,
                    path=f"{path}{key}/{identity}.",
                    occurrence=(*occurrence, key, identity),
                )
        elif form in SHAPES:
            # Evidence keeps resolvable addresses without imposing today's typed constraints.
            yield from walk(
                record.child(key),
                form,
                owner,
                subject,
                historical=historical or key == "reviewed",
                path=f"{path}{key}.",
                occurrence=(*occurrence, key),
            )
        elif form == "patches":
            yield from patch_links(record.child(key), subject, path=f"{path}{key}.", occurrence=(*occurrence, key))


def patch_links(patches: Record, subject: str, *, path: str = "", occurrence: tuple[str | int, ...] = ()) -> Iterator[tuple[str, Link]]:
    for target, patch in patches.data.items():
        yield subject, Link(target, KINDS, patch_target=True, field_path=f"{path}{target}", occurrence=(*occurrence, target))
        if isinstance(patch, dict) and target.split("/")[0] in KINDS:
            yield from walk(Record(patch), target.split("/")[0], target, subject, path=f"{path}{target}.", occurrence=(*occurrence, target))


def valid_link(snapshot: Snapshot, link: Link) -> bool:
    base, _, part = link.target.partition("#")
    if link.target not in snapshot.subjects or base.split("/")[0] not in link.kinds:
        return False
    if link.part and part.split("/")[0] not in link.part.split("|"):
        return False
    if not link.part and part and link.kinds != KINDS:
        return False
    return not link.parent or base == link.parent


def entry_findings(snapshot: Snapshot) -> list[Finding]:
    findings = [Finding(Rule.SUBJECT_ID, error.subject, error.text, field_path=error.field_path) for error in snapshot.errors]
    identities: dict[str, str] = {}
    for owner, entry in snapshot.entries.items():
        identity = collision_key(entry.text("id"))
        try:
            validate_identity(entry.text("id"), identities, snapshot.reserved_ids)
        except ShapeError as error:
            previous = identities.get(identity)
            findings.append(Finding(Rule.ENTRY_ID, owner, str(error), addresses=(previous,) if previous else (), field_path="id"))
        identities[identity] = owner
        try:
            validate_entry(entry.data, owner)
        except ValueError as error:
            path = error.field_path if isinstance(error, ShapeError) else ""
            findings.append(Finding(Rule.ENTRY_SHAPE, owner, str(error), field_path=path))
            continue
        active = decision_body(entry) if entry.text("kind") == "decision" else entry
        for subject, link in walk(active, entry.text("kind"), owner, owner):
            if not valid_link(snapshot, link):
                findings.append(
                    Finding(
                        Rule.ENTRY_LINK,
                        subject,
                        f"target {link.target} must resolve to {'/'.join(link.kinds)} {link.part}",
                        addresses=(link.target,),
                        field_path=link.field_path,
                        occurrence=link.occurrence,
                    )
                )
        if entry.text("kind") == "decision":
            for field, chose in invalid_selections(entry):
                variant = {"proposal": Rule.PROPOSAL_OPTION, "answer": Rule.ANSWER_OPTION}[field]
                findings.append(Finding(variant, owner, f"{field} picks missing option {chose}", field_path=f"{field}.chose"))
            for option in candidate_options(entry):
                findings.extend(option_findings(snapshot, owner, option))
    return findings


def option_findings(snapshot: Snapshot, owner: str, option: Record) -> list[Finding]:
    findings = []
    subject = f"{owner}#options/{option.text('id')}"
    projected = option_snapshot(snapshot, option)
    active = Record({key: value for key, value in option.data.items() if key != "sets"})
    for local, link in walk(
        active, "Option", owner, subject, path=f"options/{option.text('id')}.", occurrence=("options", option.text("id"))
    ):
        if not valid_link(projected, link):
            findings.append(
                Finding(
                    Rule.OPTION_LINK,
                    local,
                    f"target {link.target} must resolve to {'/'.join(link.kinds)} {link.part}",
                    addresses=(link.target,),
                    field_path=link.field_path,
                    occurrence=link.occurrence,
                )
            )
    findings.extend(
        Finding(Rule.PATCH_TARGET, subject, f"invalid patch target {target}", addresses=(target,))
        for effects in (option.sets(),)
        if isinstance(effects, dict)
        for target in effects
        if not list(references(target)) or "#" in target
    )
    return findings


def check_links(
    snapshot: Snapshot,
    plain_check: Callable[[Snapshot], list[Finding]],
    path: tuple[tuple[str, Record], ...] = (),
    parent: Snapshot | None = None,
    *,
    projection_options: Callable[[Snapshot], Iterator[tuple[str, Record]]] = candidate_projections,
) -> list[Finding]:
    """Diff changed option contents against their parent, with a bounded projection depth."""
    findings = []
    baseline = {finding.identity for finding in plain_check(snapshot)}
    previous = {(owner, option.text("id")): option.data for owner, option in projection_options(parent)} if parent else {}
    for owner, option in projection_options(snapshot):
        key = (owner, option.text("id"))
        repeated = any(address == owner and earlier == option for address, earlier in path)
        if repeated or not option.sets() or (parent is not None and same_literal(previous.get(key), option.data)):
            continue
        applied = (*path, (owner, option))
        subjects = tuple(f"{address}#options/{earlier.text('id')}" for address, earlier in applied)
        subject = "/".join(subjects)
        if len(path) >= 32:
            findings.append(
                Finding(
                    Rule.OPTION_DEPTH,
                    subject,
                    "option snapshot recursion limit exceeded",
                    addresses=subjects,
                    snapshot=snapshot.context,
                )
            )
            continue
        projected = option_snapshot(snapshot, option)
        findings.extend(
            replace(finding, subject=f"{subject}/{finding.subject}", addresses=(*finding.addresses, *subjects))
            for finding in plain_check(projected)
            if finding.identity not in baseline
        )
        findings.extend(check_links(projected, plain_check, applied, snapshot, projection_options=projection_options))
    return findings
