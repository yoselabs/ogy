"""Resolve typed references in base and option-produced snapshots."""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from functools import cached_property, partial
from typing import TYPE_CHECKING, Literal

from ogy.effective.candidates import (
    OptionProjection,
    decision_body,
    option_snapshot,
    patched_entries,
    projection_steps,
    proposal_options,
)
from ogy.entries.check_scope import per_record
from ogy.entries.identities import collision_key, refuse_reuse
from ogy.entries.model import KINDS, Record, ShapeError, Value, literal_data, record_data, validate_entry
from ogy.entries.qualified_ids import aligned_inheritance
from ogy.entries.records import thaw_value
from ogy.entries.reference_walk import Link, references, walk
from ogy.entries.rules import Category, Rule
from ogy.storage.snapshot import Context, subject_items
lazy from ogy.events.history import History
lazy from ogy.storage.snapshot import Snapshot

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator


@dataclass(frozen=True, eq=False)
class Finding:
    variant: Rule
    subject: str
    text: str
    accepted_by: str = ""
    accepted_answers: tuple[tuple[str, str], ...] = field(default=(), kw_only=True)
    addresses: tuple[str, ...] = ()
    field_path: str = ""
    obligation: str = ""
    result: str = ""
    occurrence: tuple[str | int, ...] = ()
    snapshot: Context = field(kw_only=True, compare=False)
    obligation_subject: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.variant, Rule):
            message = "finding requires a registered rule variant"
            raise TypeError(message)
        if not isinstance(self.snapshot, Context):
            message = "finding requires snapshot context"
            raise TypeError(message)
        _ = self.variant.policy
        evidence = tuple(sorted(set(self.accepted_answers)))
        object.__setattr__(self, "accepted_answers", evidence)
        object.__setattr__(
            self,
            "addresses",
            tuple(dict.fromkeys((self.subject, *self.addresses, *references(self.accepted_by), *(decision for _, decision in evidence)))),
        )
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
        decisions = sorted({decision for _, decision in self.accepted_answers})
        attributed = ", ".join(decisions) if decisions else self.accepted_by
        status = f"accepted gap ({attributed}) " if self.accepted_by else ""
        return f"{self.check} {self.subject} {status}{self.text}"

    @property
    def responsible_party(self) -> Literal["agent", "owner"]:
        if self.variant == Rule.HISTORY_FORK:
            return "owner"
        if self.check in {"R1", "R2"} or self.variant == Rule.PROTECTION_RECORD:
            return "agent"
        # Meaning-preserving repairs need no answer; accepted limitations need the owner.
        return "agent" if self.variant.policy.party == "agent" and not self.accepted_by else "owner"

    @property
    def category(self) -> Category:
        return self.variant.policy.category

    @property
    def next_action(self) -> str:
        if self.responsible_party == "owner" and self.variant != Rule.HISTORY_FORK:
            if self.check == "R3":
                decision = next((address for address in self.addresses if address.startswith("decision/")), self.subject)
                return f"ask: {decision}"
            target = self.accepted_by or self.subject
            if self.accepted_by:
                decisions = sorted({decision for _, decision in self.accepted_answers})
                if len(decisions) > 1:
                    return f"ask: Which accepted limitations should be retained or replaced: {', '.join(decisions)}?"
                return f"ask: Should {target}'s accepted limitation be retained or replaced?"
            if self.check == "C6a":
                return f"ask: What exact value and unit should {target} use?"
            fact = "/".join(filter(None, (self.field_path or self.obligation or self.check, self.result)))
            return f"ask: What choice should govern {target} ({fact})?"
        return self.variant.policy.action

    def details(self) -> str:
        requested = f" | requested revision: {self.snapshot.requested_revision}" if self.snapshot.requested_revision != "." else ""
        return (
            f" | category: {self.category} | snapshot: {self.snapshot.revision or 'none'}"
            f" | responsible: {self.responsible_party} | next: {self.next_action}"
            f"{requested}"
        )

    @cached_property  # compared, hashed and sorted many times; a finding never changes (ogy-e9kc)
    def identity(self) -> tuple[str, Rule, str, tuple[tuple[str, str], ...], tuple[str, ...]]:
        path = tuple((type(part).__name__, str(part)) for part in self.occurrence)
        return self.check, self.variant, self.subject, path, tuple(sorted(self.addresses))


def walked(
    snapshot: Snapshot,
    record: Record,
    shape: str,
    owner: str,
    subject: str,
    *,
    path: str = "",
    occurrence: tuple[str | int, ...] = (),
    body: bool = False,
    child: str = "",
) -> list[tuple[str, Link]]:
    """Extract references once for these exact traversal arguments, leaving resolution to each snapshot."""

    def compute() -> list[tuple[str, Link]]:
        active = record.child(child) if child else record
        if body:
            active = decision_body(active)
        return list(walk(active, shape, owner, subject, path=path, occurrence=occurrence))

    return per_record(snapshot, record, ("walk", shape, owner, subject, path, occurrence, body, child), compute)


def valid_link(snapshot: Snapshot, link: Link) -> bool:
    base, _, part = link.target.partition("#")
    if link.target not in snapshot.subjects or base.split("/")[0] not in link.kinds:
        return False
    if link.part and part.split("/")[0] not in link.part.split("|"):
        return False
    if not link.part and part and link.kinds != KINDS:
        return False
    return not link.parent or base == link.parent


def reuse_message(identity: str, *, taken: bool) -> str:
    """The refusal `validate_identity` would raise for a taken identity, or nothing."""
    if not taken:
        return ""
    try:
        refuse_reuse(identity)
    except ShapeError as error:
        return str(error)
    return ""


def validated_data(entry: Record, owner: str) -> tuple[dict[str, Value], tuple[str, str] | None]:
    data = record_data(entry)
    try:
        validate_entry(data, owner)
    except ValueError as error:
        return data, (str(error), error.field_path if isinstance(error, ShapeError) else "")
    return data, None


def shape_finding(snapshot: Snapshot, owner: str, error: tuple[str, str]) -> Finding:
    return Finding(Rule.ENTRY_SHAPE, owner, error[0], field_path=error[1], snapshot=snapshot.context)


def entry_findings(
    snapshot: Snapshot, *, stored: bool = False, inherited: Snapshot | None = None, creation_history: History | None = None
) -> list[Finding]:
    findings = [
        Finding(Rule.SUBJECT_ID, error.subject, error.text, field_path=error.field_path, snapshot=snapshot.context)
        for error in snapshot.errors
    ]
    if any(error.subject_collision for error in snapshot.errors):
        return findings
    identity_errors: list[tuple[str, str, tuple[str, ...]]] = [(error.subject, error.text, ()) for error in snapshot.reused_parts()]
    identities: dict[str, str] = {}
    reserved = {collision_key(name) for name in snapshot.reserved_ids}  # looked up, not scanned, for each entry (ogy-e9kc)
    for owner, entry in snapshot.entries.items():
        identity = collision_key(entry.text("id"))
        # While an entry is open its file is whichever side Git kept: the choice, not the file, says whether the id is back.
        if message := reuse_message(
            entry.text("id"), taken=identity in identities or (owner not in snapshot.forks and identity in reserved)
        ):
            previous = identities.get(identity)
            identity_errors.append((owner, message, (previous,) if previous else ()))
        identities[identity] = owner
        data, error = per_record(snapshot, entry, ("validate", owner), partial(validated_data, entry, owner))
        if error is not None:
            findings.append(shape_finding(snapshot, owner, error))
            continue
        try:
            if stored:
                previous = (
                    aligned_inheritance(data, record_data(inherited.entries[owner]), entry.text("kind"), owner)
                    if inherited and owner in inherited.entries
                    else {}
                )
                validate_entry(literal_data(data, inherited=previous), owner)
        except ValueError as error:
            path = error.field_path if isinstance(error, ShapeError) else ""
            findings.append(shape_finding(snapshot, owner, (str(error), path)))
        for subject, link in walked(snapshot, entry, entry.text("kind"), owner, owner, body=entry.text("kind") == "decision"):
            if not valid_link(snapshot, link):
                findings.append(
                    Finding(
                        Rule.ENTRY_LINK,
                        subject,
                        f"target {link.target} must resolve to {'/'.join(link.kinds)} {link.part}",
                        addresses=(link.target,),
                        field_path=link.field_path,
                        occurrence=link.occurrence,
                        snapshot=snapshot.context,
                    )
                )
        if entry.text("kind") == "decision":
            if entry.has("proposal") and not proposal_options(entry):
                chose = entry.child("proposal").text("chose")
                findings.append(
                    Finding(
                        Rule.PROPOSAL_OPTION,
                        owner,
                        f"proposal picks missing option {chose}",
                        field_path="proposal.chose",
                        snapshot=snapshot.context,
                    )
                )
            for option in entry.options():
                findings.extend(option_findings(snapshot, owner, option, creation_history=creation_history))
    findings.extend(
        Finding(Rule.ENTRY_ID, owner, text, addresses=addresses, field_path="id", snapshot=snapshot.context)
        for owner, text, addresses in identity_errors
    )
    return findings


def option_resolution(
    snapshot: Snapshot,
    option: Record,
    links: list[tuple[str, Link]],
    effects: Value,
    *,
    owner: str = "",
    creation_history: History | None = None,
) -> tuple[bool, ...]:
    """Resolve only when patched entry identities or relevant subject membership change within this check."""

    if not links:
        return ()

    def compute() -> tuple[bool, ...]:
        projected = (
            option_snapshot(snapshot, option, owner, creation_history=creation_history)
            if owner or creation_history is not None
            else option_snapshot(snapshot, option)
        )
        return tuple(valid_link(projected, link) for _, link in links)

    if owner or creation_history is not None:
        return compute()  # placement depends on the creating event, beyond the entry/subject signature
    if not isinstance(effects, dict) or any(not isinstance(target, str) or not target for target in effects):
        return compute()
    deps = tuple((target, id(snapshot.entries.get(target))) for target in effects)

    def touched() -> tuple[tuple[str, ...], frozenset[str], tuple[str, ...], tuple[Record, ...]]:
        names = {link.target for _, link in links}
        old: set[str] = set()
        new: list[str] = []
        retained = []
        for target, baseline, produced in patched_entries(snapshot, effects):
            # Retain baselines as well as names so their identity cannot be recycled within the scope.
            retained.append(baseline)
            if target in snapshot.entries:
                old.update(subject for subject, _ in subject_items(target, baseline))
            if produced is not None:
                new.extend(subject for subject, _ in subject_items(target, produced))
        return tuple(sorted(names | old | set(new))), frozenset(old), tuple(new), tuple(retained)

    names, old, new, _ = per_record(snapshot, option, ("touched", deps), touched)
    if len(new) != len(set(new)) or any(name in snapshot.subjects and name not in old for name in new):
        return compute()  # a produced subject is taken: which entry `derive` keeps depends on their order, which no signature holds
    signature = deps, tuple(name in snapshot.subjects for name in names)
    return per_record(snapshot, option, ("resolve", signature), compute)


def option_findings(snapshot: Snapshot, owner: str, option: Record, *, creation_history: History | None = None) -> list[Finding]:
    findings = []
    subject = f"{owner}#options/{option.text('id')}"
    effects = per_record(snapshot, option, ("effects",), lambda: thaw_value(option.sets()))
    links = walked(
        snapshot,
        option,
        "Option",
        owner,
        subject,
        path=f"options/{option.text('id')}.",
        occurrence=("options", option.text("id")),
        body=True,
    )
    resolved = option_resolution(snapshot, option, links, effects, owner=owner, creation_history=creation_history)
    for (local, link), valid in zip(links, resolved, strict=True):
        if not valid:
            findings.append(
                Finding(
                    Rule.OPTION_LINK,
                    local,
                    f"target {link.target} must resolve to {'/'.join(link.kinds)} {link.part}",
                    addresses=(link.target,),
                    field_path=link.field_path,
                    occurrence=link.occurrence,
                    snapshot=snapshot.context,
                )
            )
    findings.extend(
        Finding(Rule.PATCH_TARGET, subject, f"invalid patch target {target}", addresses=(target,), snapshot=snapshot.context)
        for target in (effects if isinstance(effects, dict) else ())
        if not list(references(target)) or "#" in target
    )
    return findings


def once_per_snapshot(check_one: Callable[[Snapshot], list[Finding]]) -> Callable[[Snapshot], list[Finding]]:
    """`check_one` memoised on the snapshot object (kept alive so its id is not reused); callers only read the findings.

    A projected state is checked once as a projection and again as the baseline of its own projections (ogy-e9kc)."""
    seen: dict[int, tuple[Snapshot, list[Finding]]] = {}

    def run(snapshot: Snapshot) -> list[Finding]:
        if id(snapshot) not in seen:
            seen[id(snapshot)] = (snapshot, check_one(snapshot))
        return seen[id(snapshot)][1]

    return run


def collateral_hole(finding: Finding, applied: tuple[OptionProjection, ...], unpicked: Callable[[OptionProjection], bool]) -> bool:
    written: set[str] = set()
    for step in applied:
        effects = thaw_value(step.option.sets())
        if isinstance(effects, dict):
            written.update(effects)
    return finding.category == "structure" and any(unpicked(step) for step in applied) and finding.subject.partition("#")[0] not in written


def check_links(
    snapshot: Snapshot,
    plain_check: Callable[[Snapshot], list[Finding]],
    path: tuple[OptionProjection, ...] = (),
    parent: Snapshot | None = None,
    *,
    projection_options: Callable[[Snapshot], Iterator[OptionProjection]],
    creation_history: History | None = None,
    unpicked: Callable[[OptionProjection], bool] = lambda _item: False,
) -> list[Finding]:
    """Diff changed option contents against their parent, with a bounded projection depth.

    A hole an unpicked option causes in an entry it does not itself write (a citer of what it nulls) is dropped: that
    world exists only if the owner picks the option, and then the citer is checked in the base."""
    findings = []
    baseline = {finding.identity for finding in plain_check(snapshot)}
    for item, projected in projection_steps(
        snapshot, projection_options, parent=parent, applied=path[-1] if path else None, creation_history=creation_history
    ):
        if projected is snapshot:
            continue
        applied = (*path, item)
        subjects = tuple(f"{earlier.owner}#options/{earlier.option.text('id')}" for earlier in applied)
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
        findings.extend(
            replace(finding, subject=f"{subject}/{finding.subject}", addresses=(*finding.addresses, *subjects))
            for finding in plain_check(projected)
            if finding.identity not in baseline and not collateral_hole(finding, applied, unpicked)
        )
        findings.extend(
            check_links(
                projected,
                plain_check,
                applied,
                snapshot,
                projection_options=projection_options,
                creation_history=creation_history,
                unpicked=unpicked,
            )
        )
    return findings
