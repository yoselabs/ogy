"""Work left: what the built record says is still to do (loader-changes section 5, B1 to B3).

An entry of a kind that `needs_proof` is work until its built line matches it now; an address with a line and no entry is
removal work until the line is deleted; an entry whose evidence (a symbol, a document section) changed since it was captured is
listed.

Built here: decision software/ontology/decision/archive-instead-of-remove.
"""

import dataclasses
from dataclasses import dataclass
from enum import StrEnum
lazy from collections.abc import Collection, Mapping, Sequence

from ogy import built, changed, confirmed, delegation, evidence, inbox, proofreceipt, removed
from ogy.citations import rebuilt, uncited
from ogy.declared import Reader
from ogy.flowcheck import unoffered
from ogy.kindinput import Track
from ogy.kinds import KINDS_DIR
from ogy.kindtracked import owed as kinds_owed
from ogy.links import link_items
from ogy.marks import caused, reach
from ogy.marks import waits_for as reach_waits
from ogy.optionpairs import standing
from ogy.optionput import reasons_owed
from ogy.proposalwork import owed as proposal_owed
from ogy.requires import unmet
from ogy.settle import decided, decisions, said_no
from ogy.termuse import unused_terms
from ogy.textwork import text_work
lazy from ogy.built import Line
lazy from ogy.model import Address
lazy from ogy.snapshot import Snapshot


class Status(StrEnum):
    """Where one piece of work stands."""

    UNBUILT = "unbuilt"  # never built
    CHANGED = "changed"  # built, then a field of its own moved: the one hand item of a change
    RECHECK = (
        "recheck"  # built, then only what it reads (or the set of its proofs) moved: a green run clears it once its origin is in order
    )
    REMOVED = "removed"  # the entry is gone and its built line is not yet deleted
    CODE_CHANGED = "code changed since captured"  # the cited place is there, with another body
    CODE_GONE = "cited code gone"  # the cited place is not there: ogy searches where it went (`ogy.movedwork`)
    CODE_MOVED = "cited code moved"  # the search found a place for it: an exact move `ogy stamp` applies, or a proposal to confirm
    CODE_SEVERAL = "cited code names several places"  # the citation matches more than one place: it is not gone, name the one
    DOC_CHANGED = "document changed since captured"
    NOT_RECORDED = "citation not recorded"  # the entry cites a place its built line holds no receipt for: `ogy stamp --confirm` records it
    UNCITED_RECEIPT = "receipt of an uncited place"  # the line holds a receipt of a place the entry no longer cites: the confirm drops it
    UNOFFERED = "unoffered"  # a serving interface lists `offers` and leaves out a choice of the step
    SAID_NO = "links to an entry said no to"  # an answer took the target away: re-point the link or remove the entry
    UNCITED = "uncited"  # an answered decision that sets no entry and that no kind file, entry or code cites
    REBUILD = "answered since built"  # code cites the decision, and its newer answer chose an option no citation names
    UNSTATED = "unstated"  # an answered decision whose chosen option has no `decided` line
    CHANGED_BY = "changed by a later decision"  # a decision a later one links with `changes`, no proposal asks it again
    CITES_CHANGED = "cites a changed decision"  # an entry citing in `because` a decision a later one changes
    UNCAPTURED = "uncaptured"  # the repository has code and no entry of the touched area cites any (`ogy.capture`)
    UNDECLARED = "kind undeclared"  # a kind file lacks `tracked`, the `input` of a link or its reason (`ogy.kindtracked`)


# What an answer that changes what should be true sets, in a later layer (decision tech-change-sets): never a bare decision.
CHANGE = (
    "a change of what should be true sets its entries: a technology change sets the toolchain `dependency` and a `rule` "
    "the dependency `satisfies`, whose proof checks the rewrite"
)


@dataclass(frozen=True)
class Work:
    """One thing still to do. `address` is text: a removed entry has none to resolve."""

    address: str
    status: Status | str  # a requirement that is work names its own status in YAML (`requires: [{work: true, status: ...}]`)
    build_hash: str  # what the built line is compared with: the meaning, proofs and what the kind reaches
    built: str | None
    note: str = ""
    owed_by: str = ""  # the later layer that owes it (`ogy.owing`); empty: the entry's own layer
    link: str = ""  # the citation a code row is about (the note may say more after it): never read back out of the note


SEPARATOR = " | "  # a code row's note: the citation, then what is said of it (the row's `link` is the citation: never cut out of the note)


def link_of(item: Work) -> str:
    """The citation a code row is about."""
    return item.link or item.note


def what(item: Work) -> str:
    """What a code row says about its citation besides the citation (empty when it says nothing more)."""
    return item.note.removeprefix(link_of(item)).removeprefix(SEPARATOR)


def _marks(snapshot: Snapshot, record: Mapping[str, Line], address: Address) -> str:
    """What a change to the entry has marked (`ogy.marks`), listed under the change (decision product/inspection/decision/
    recheck-is-a-task, answered inside-the-change-task): the rechecks it caused now and the builders among them; for a reason, what a
    mind re-reads; nothing when it caused none (a recheck that went red is gone from here, its entry an unbuilt item of its own)."""
    if snapshot.kind_of(address).tracked is Track.REASON:
        followers = reach(snapshot, address).followers
        return f"re-read what follows ({len(followers)}): {_some(followers)}" if followers else ""
    found = caused(snapshot, record, address)
    if not found.rechecks:
        return ""
    plural = "" if len(found.rechecks) == 1 else "s"
    listed = ", ".join(str(item.address) for item in found.rechecks)
    return f"marks {len(found.rechecks)} recheck{plural}: {listed}; {len(found.builders)} with a test or place of their own"


def _some(addresses: Sequence[Address], limit: int = 3) -> str:
    return ", ".join([*map(str, addresses[:limit]), *([f"and {len(addresses) - limit} more"] if len(addresses) > limit else [])]) or "-"


def _how(snapshot: Snapshot, record: Mapping[str, Line], address: Address, status: str, names: list[str]) -> str:
    """The note of an item of the built record: what moved, then for a change what it marks, for a recheck what it waits for, and for an
    entry with no line what writes it."""
    if status == "unbuilt":
        return "" if snapshot.needs_proof(address) else "no baseline: run `ogy migrate`"
    moved = f"moved: {', '.join(names)}"
    if status == "changed":
        return "; ".join(part for part in (moved, _marks(snapshot, record, address)) if part)
    waits = reach_waits(snapshot, record, address, names)
    return f"{moved}; " + (f"waits for {waits} (its change is not cleared)" if waits else "a green run clears it (`just stamp`)")


def _tracked(snapshot: Snapshot, record: Mapping[str, Line]) -> list[Work]:
    """Every entry that needs a proof, and every other tracked entry that has a line, against its built line: no line is `unbuilt`, a field
    of its own that moved is `changed`, only what it reads or the set of its proofs is a `recheck` (change-detection-design 3.3). A
    carried or reason entry with no line is `unbuilt` too, and says what writes its first line: `ogy migrate` (a baseline). A tracked
    entry with no line is never silent."""
    current = {str(a): snapshot.parts(a) for a in sorted(snapshot.entries) if snapshot.tracked(a)}
    found: list[Work] = []
    for text, why in built.work_left(record, current).items():
        address, line = snapshot.resolve(text), record.get(text)
        names = built.moved(line, current[text]) if line else []
        note = _how(snapshot, record, address, why, names) if address is not None else ""
        found.append(Work(text, Status(why), current[text].digest(), line.digest(proved=current[text].proved) if line else None, note))
    return found


def _tracked_and_retested(snapshot: Snapshot, record: Mapping[str, Line], read: evidence.Read) -> list[Work]:
    """Every tracked entry's work from its line: what moved in it, then what its tests moved under it."""
    found = _tracked(snapshot, record)
    return [*found, *_retested(snapshot, record, read, {item.address for item in found})]


def _retested(snapshot: Snapshot, record: Mapping[str, Line], read: evidence.Read, held: Collection[str]) -> list[Work]:
    """A recheck for an entry whose test is not the one its line was built with: a test item that is still named and whose
    receipt differs under the same id (change-detection-design 3.3). A place that moved alone is `code changed`, for hands: never a
    recheck. An entry that already has its own change or recheck says so there."""
    schemes, found = snapshot.ontology.declared.evidence, list[Work]()
    for address in sorted(snapshot.entries):
        line = record.get(str(address))
        if line is None or line.legacy or str(address) in held or not snapshot.tracked(address):
            continue
        parts = snapshot.parts(address)
        both = line.proofs.keys() & set(parts.proofs)
        tests = {item for item in both if not evidence.is_place(item, schemes)}  # a place is `code changed`, not rechecked
        now = {item: proofreceipt.receipt(item, read, schemes) for item in tests}
        moved = sorted(item for item, receipt in now.items() if receipt != proofreceipt.UNREAD and receipt != line.proofs[item])
        if moved:
            note = f"moved: its test, {', '.join(moved)}; a green run clears it (`just stamp`)"
            found.append(Work(str(address), Status.RECHECK, parts.digest(), line.digest(proved=parts.proved), note))
    return found


def _unmet(snapshot: Snapshot) -> list[Work]:
    """A requirement that is work and that an entry does not meet yet (an actor step nothing serves): under the status it names,
    its error the note, owed by the later layer its path goes back to (`ogy.owing`) or by the entry's own."""
    return [
        Work(str(address), need.status or "", "", None, need.error, snapshot.ontology.owed_by(address.kind, need, address.layer) or "")
        for address in sorted(snapshot.entries)
        for need in unmet(snapshot, address, work=True)
    ]


def _gone(record: Mapping[str, Line], snapshot: Snapshot, ledger: Mapping[str, removed.Item]) -> list[Work]:
    """B2: the `why` of the ledger item is printed beside the work. A line on a live entry that is not tracked (its kind is a record,
    or says nothing about how it is tracked) is removal work too: `ogy migrate` deletes it."""
    found = [
        Work(str(address), Status.REMOVED, "", record[str(address)].digest(), "is not tracked: `ogy migrate` deletes the line")
        for address in sorted(snapshot.entries)
        if str(address) in record and not snapshot.tracked(address)
    ]
    for text in built.removal_work(record, (str(a) for a in snapshot.entries)):
        item = next((ledger[i] for i in sorted(ledger, key=len, reverse=True) if text == i or text.startswith(i + "/")), None)
        found.append(Work(text, Status.REMOVED, "", record[text].digest(), f"why: {item.why}" if item else "no ledger item"))
    return found


def _reads(snapshot: Snapshot, item: str) -> Reader | None:
    scheme = snapshot.ontology.declared.scheme_of(item)
    return scheme.reads if scheme else None


def _status(snapshot: Snapshot, link: str, now: str, read: evidence.Read) -> tuple[Status, str]:
    """A section that moved is `document changed`; a code place that is not there is `cited code gone` (not so one that names several
    places: it is not gone, it is ambiguous), one that changed `code changed`. The second part is what a row says besides the link."""
    if _reads(snapshot, link) is Reader.SECTION:
        return Status.DOC_CHANGED, ""
    if now:
        return Status.CODE_CHANGED, ""
    found = evidence.lookup_of(link, read, snapshot.ontology.declared.evidence)
    if found is not None and found.several:
        return Status.CODE_SEVERAL, found.why
    return Status.CODE_GONE, ""


def _sourced(record: Mapping[str, Line], snapshot: Snapshot, read: evidence.Read) -> list[Work]:
    """B3: the symbol or the document section now is not the one the entry was captured from; and a citation with no receipt, a receipt
    of a place the entry no longer cites (a run writes neither: `ogy stamp --confirm` is the route of each)."""
    at = {str(a): a for a in snapshot.entries}
    schemes = snapshot.ontology.declared.evidence
    cites = {text: set(confirmed.evidence_links(snapshot, at[text])) for text in record if text in at and not record[text].legacy}
    held = {
        text: dataclasses.replace(line, sourced={link: hash_ for link, hash_ in line.sourced.items() if link in cites.get(text, {link})})
        for text, line in record.items()
    }
    now = {text: {link: evidence.receipt(link, read, schemes) or "" for link in line.sourced} for text, line in held.items() if text in at}
    found: list[Work] = []
    for text, links in built.sourced_changes(held, now).items():
        for link in links:
            status, why = _status(snapshot, link, now[text][link], read)
            found.append(Work(text, status, "", record[text].digest(), f"{link}{SEPARATOR}{why}" if why else link, link=link))
    for text, cited in sorted(cites.items()):
        line = record[text]
        found += [Work(text, Status.NOT_RECORDED, "", line.digest(), link, link=link) for link in sorted(cited - set(line.sourced))]
        for link in sorted(set(line.sourced) - cited):
            moved = evidence.receipt(link, read, schemes) != line.sourced[link]
            note = f"{link}{SEPARATOR}the place it was captured from has changed since" if moved else link
            found.append(Work(text, Status.UNCITED_RECEIPT, "", line.digest(), note, link=link))
    return found


sourced = _sourced  # the public name: the agent hook reads the same rows `ogy work` does (the old name is cited by a decision's option)


def _unoffered(snapshot: Snapshot) -> list[Work]:
    """A choice of a served step that no serving interface offers: work on the interfaces that list `offers`."""
    return [
        Work(str(server), Status.UNOFFERED, "", None, f"{step} offers none of {missing}") for server, step, missing in unoffered(snapshot)
    ]


def _said_no(snapshot: Snapshot) -> list[Work]:
    """An entry that still links to one an answer said no to: work until re-pointed or removed (decision
    software/writes/decision/answer-that-removes-used-entries)."""
    gone = said_no(decisions(snapshot))
    return [
        Work(str(address), Status.SAID_NO, "", None, f"{item.field}: {item.text} (no in {gone[item.text]})")
        for address in sorted(snapshot.entries)
        for item in link_items(snapshot.ontology, snapshot.entries[address])
        if item.text in gone and snapshot.resolve(item.text) is None
    ]


def _uncited(snapshot: Snapshot, code: Collection[str]) -> list[Work]:
    """An answer built where nothing names it: cite the decision from the kind file, entry or code that carries it. A no is a
    boundary of one of three classes (decision software/cli/decision/answer-that-builds-nothing, answered boundary). In a later
    layer the note leads with what a change of what should be true sets, so a technology change (Python to Rust) never stays a
    bare decision (decision product/inspection/decision/tech-change-sets, answered dependency-rule).

    Built here: decision product/inspection/decision/tech-change-sets.
    """
    note = (
        'built: cite it (`because` in a kind file or an entry, or "decision <address>" in a file ogy.yml lists in `cites`); '
        "a no is a boundary: its option sets the declined entry to null, or sets a rule its proof holds, "
        "or a judgement is cited with `because` from the kind file or principle it leaves as is"
    )
    first = snapshot.ontology.layers[0] if snapshot.ontology.layers else ""
    return [
        Work(str(address), Status.UNCITED, "", None, note if address.layer in ("", first) else f"{CHANGE}; else {note}")
        for address in uncited(snapshot, code)
    ]


def _rebuild(snapshot: Snapshot, code: Mapping[str, Collection[str]]) -> list[Work]:
    """A decision code cites whose answer in force is newer than the build: build the option and name it in the citation."""
    return [
        Work(
            str(address),
            Status.REBUILD,
            "",
            None,
            f"answered {option}; code cites {', '.join(named) or 'no option'}: build {option}, then cite "
            f'"decision {address}, answered {option}"',
        )
        for address, option, named in rebuilt(snapshot, code)
    ]


def _unstated(snapshot: Snapshot) -> list[Work]:
    """An answered decision whose chosen option has no `decided` line: write it (decision
    product/inspection/decision/decision-statement, answered stated)."""
    note = "write `decided` on {}: one line under the kind's word limit, the question and the answer fused"
    return [
        Work(str(decision.address), Status.UNSTATED, "", None, note.format(found[0]))
        for decision in decisions(snapshot)
        if (found := decided(snapshot, decision.address)) and not found[1]
    ]


def _changed(snapshot: Snapshot) -> list[Work]:
    """A decision a later one changes (decision software/ontology/decision/changed-by-is-shown, new-decision-meets-its-neighbours)."""
    return [
        Work(address, Status.CHANGED_BY if itself else Status.CITES_CHANGED, "", None, note)
        for address, itself, note in changed.work(snapshot)
    ]


def work_left(
    snapshot: Snapshot,
    record: Mapping[str, Line],
    read: evidence.Read,
    ledger: Mapping[str, removed.Item] | None = None,
    code: Mapping[str, Collection[str]] | None = None,
) -> list[Work]:
    """Unbuilt and changed entries, unmet requirements that are work, links to an entry said no to, removal work, sources that
    changed since capture, proposed decisions that owe their entries (`ogy.proposalwork`), answered decisions nothing
    cites or cites as built under an older answer (`code`: the decisions the source files cite, with the options each citation
    names), and the gaps in the sentences (`ogy.textwork`)."""
    code = code or {}
    return [
        *(Work(address, status, "", None, note) for address, status, note in [*proposal_owed(snapshot, code), *reasons_owed(snapshot)]),
        *_uncited(snapshot, code),
        *_rebuild(snapshot, code),
        *_unstated(snapshot),
        *_changed(snapshot),
        *_tracked_and_retested(snapshot, record, read),
        *_unmet(snapshot),
        *_unoffered(snapshot),
        *(
            Work(f"{KINDS_DIR}/{name}", Status.UNDECLARED, "", None, note)
            for name, note in kinds_owed(snapshot.ontology.kinds, snapshot.ontology.declared)
        ),
        *_said_no(snapshot),
        *(
            Work(address, status, "", None, note)
            for address, status, note in [*delegation.unscoped(snapshot), *inbox.left(snapshot), *standing(snapshot)]
        ),
        *_gone(record, snapshot, ledger or {}),
        *_sourced(record, snapshot, read),
        *(
            Work(text, status, "", None, note)
            for text, status, note in [*text_work(snapshot, (ledger or {}).keys()), *unused_terms(snapshot)]
        ),
    ]
