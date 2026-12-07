"""Decisions settle entries: which entries and fields, the option in force, and the fixed checks D2, D4 to D6 and D10.

Pure functions over a snapshot. The names read (option, answer, proposal, sets, chose, said, at, where, note, delegated,
heard) come from the settling kind's `Settling`; the key its answers are kept under is the answer kind's `key`.

Built here: decision software/ontology/decision/delegated-reason.
Built here: decision software/ontology/decision/reason-one-home.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import cast

from ogy.model import Address, Entry, Finding, Problem, parse_address
lazy from ogy.kinds import Settling
lazy from ogy.snapshot import Snapshot
lazy from ogy.source import Source

type Sets = Mapping[str, object]  # {address text: {field: value} | None}


@dataclass(frozen=True)
class Answer:
    """One answer: ogy keeps no message and no quote, only the paraphrase `said`, who (computed), when and where."""

    chose: str
    said: str
    who: str  # human, or ai under `delegated`
    at: datetime | None
    where: str = ""
    note: str | None = None  # the person's hedge or condition; outside the fingerprint
    delegated: Address | None = None  # an agent's answer: the decision whose human answer let the agent decide
    follow: str | None = None  # the decision the note promises, which may not exist yet (decision note-follow-up)


@dataclass(frozen=True)
class Force:
    """What is in force: its `sets`, whether an answer or the proposal put it there, and the option chosen."""

    sets: Sets
    by_answer: bool
    option: str
    note: str | None = None  # the newest answer's hedge or condition
    delegated: bool = False  # the newest answer was an agent's, under a person's delegation


@dataclass
class Decision:
    address: Address
    entry: Entry
    names: Settling
    options: dict[str, Sets] = field(default_factory=dict)
    answers: list[Answer] = field(default_factory=list)
    proposal: Entry | None = None

    @property
    def heard(self) -> str | None:
        """What the owner said that the proposal rests on, paraphrased: the proposal's `heard` field."""
        value = self.proposal.fields.get(self.names.heard) if self.proposal else None
        return value if isinstance(value, str) and value.strip() else None

    @property
    def newest(self) -> Answer | None:
        """The answer with the newest `at`, None when none is dated."""
        dated = [(answer.at, answer) for answer in self.answers if answer.at is not None]
        return max(dated, key=lambda item: item[0])[1] if dated else None

    @property
    def proposed_at(self) -> datetime | None:
        """When the proposal was written to an answered decision: ogy stamps it, never a hand."""
        return moment(self.proposal.fields.get(self.names.at)) if self.proposal else None

    @property
    def asked_again(self) -> bool:
        """An answered decision whose proposal is newer than its newest answer: a question again, the answer staying in force
        (software/ontology/decision/re-ask-conditions)."""
        newest, at = self.newest, self.proposed_at
        return newest is not None and newest.at is not None and at is not None and at > newest.at

    @property
    def in_force(self) -> Force | None:
        """The answer with the newest `at`; with no answer, the proposal."""
        dated = [(answer.at, answer) for answer in self.answers if answer.at is not None]
        if dated and (newest := max(dated, key=lambda item: item[0])[1]) and newest.chose in self.options:
            return Force(self.options[newest.chose], by_answer=True, option=newest.chose, note=newest.note, delegated=newest.who != "human")
        if self.proposal is None:
            return None
        chose = self.proposal.fields.get(self.names.chose)
        return Force(self.options.get(chose, {}), by_answer=False, option=chose) if isinstance(chose, str) else None

    def sets_all(self) -> list[Sets]:
        """Every `sets` of the decision: its options' (a proposal only chooses one, software/ontology/decision/unused-values)."""
        return list(self.options.values())


def resolve(snapshot: Snapshot, origin: Address, text: object, kind: str) -> Address | None:
    """A full address, or a local key of a part of `origin`, when it names an entry."""
    if not isinstance(text, str):
        return None
    found = parse_address(text, snapshot.ontology) if "/" in text else origin.part(kind, text)
    return found if found in snapshot.entries else None


def moment(value: object) -> datetime | None:
    """A time as YAML reads it, or as ISO text."""
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def settling_of(snapshot: Snapshot) -> Settling | None:
    kind = snapshot.ontology.settling_kind()
    return kind.settling if kind else None


def answers_key(snapshot: Snapshot) -> str:
    """The key the settling kind keeps its answers under: the answer kind's."""
    kind = snapshot.ontology.settling_kind()
    answer = snapshot.ontology.get(kind.settling.answer) if kind and kind.settling else None
    return answer.key or "" if answer else ""


def decisions(snapshot: Snapshot) -> list[Decision]:
    """Every decision, in address order; built once per snapshot (a snapshot never changes), so `status` stays linear."""
    if snapshot._decisions is None:  # noqa: SLF001
        snapshot._decisions = _decisions(snapshot)  # noqa: SLF001
    return list(cast("list[Decision]", snapshot._decisions))  # noqa: SLF001


def _decisions(snapshot: Snapshot) -> list[Decision]:
    kind = snapshot.ontology.settling_kind()
    if kind is None or kind.settling is None:
        return []
    names, key = kind.settling, answers_key(snapshot)
    found: list[Decision] = []
    for address, entry in sorted(snapshot.entries.items()):
        if address.kind != kind.kind:
            continue
        decision = Decision(address, entry, names, proposal=snapshot.entries.get(address.part(names.proposal)))
        for part in snapshot.links.parts(address, names.option):
            sets = snapshot.entries[part].fields.get(names.sets)
            decision.options[part.key] = sets if isinstance(sets, dict) else {}
        given = entry.fields.get(key)
        items: list[object] = given if isinstance(given, list) else []
        decision.answers += [_answer(snapshot, address, names, item) for item in items if isinstance(item, dict)]
        found.append(decision)
    return found


def _text(item: Mapping[str, object], name: str) -> str | None:
    value = item.get(name)
    return value if isinstance(value, str) else None


def _answer(snapshot: Snapshot, decision: Address, names: Settling, item: Mapping[str, object]) -> Answer:
    who = "ai" if item.get(names.delegated) is not None else "human"  # computed: an answer with `delegated` is an agent's
    return Answer(
        str(item.get(names.chose)),
        _text(item, names.said) or "",
        who,
        moment(item.get(names.at)),
        _text(item, names.where) or "",
        _text(item, names.note),
        resolve(snapshot, decision, item.get(names.delegated), decision.kind),
        _text(item, names.follow) if names.follow else None,
    )


def settles(decision: Decision) -> tuple[dict[str, set[str]], set[str]]:
    """The fields each address of the decision is given under some option or the proposal, and the addresses some option sets absent."""
    fields: dict[str, set[str]] = {}
    absent: set[str] = set()
    for sets in decision.sets_all():
        for address, given in sets.items():
            fields.setdefault(address, set())
            if isinstance(given, dict):
                fields[address] |= set(given)
            else:
                absent.add(address)
    return fields, absent


def said_no(found: list[Decision]) -> dict[str, Address]:
    """Each address an option in force says no to (`null` in its `sets`), with the decision that says so."""
    return {text: d.address for d in found if (force := d.in_force) for text, given in force.sets.items() if given is None}


def answered(found: list[Decision]) -> tuple[set[Address], set[str]]:
    """The decisions with an answer in force (a person's, or an agent's under delegation), and each address such an answer
    writes (not `null`). A proposal is never an answer."""
    forces = [(d.address, force) for d in found if (force := d.in_force) and force.by_answer]
    return {address for address, _ in forces}, {text for _, force in forces for text, given in force.sets.items() if given is not None}


def slot_index(found: list[Decision]) -> dict[tuple[str, str | None], list[Address]]:
    """(address, field) -> the decisions that set it; (address, None) is an address a decision may set absent."""
    index: dict[tuple[str, str | None], list[Address]] = {}
    for decision in found:
        fields, absent = settles(decision)
        for address, names in fields.items():
            for name in names:
                index.setdefault((address, name), []).append(decision.address)
        for address in absent:
            index.setdefault((address, None), []).append(decision.address)
    return index


def decision_of(found: list[Decision], address: Address) -> Decision | None:
    """The decision that settles an entry (the first, in address order, when a broken base has two)."""
    return next((decision for decision in found if str(address) in settles(decision)[0]), None)


def decisions_of(found: list[Decision], address: Address) -> list[Decision]:
    """Every decision that settles an entry, in address order (an entry may be set by several, each for its own field)."""
    return [decision for decision in found if str(address) in settles(decision)[0]]


def decided(snapshot: Snapshot, address: Address) -> tuple[Address, str | None] | None:
    """For an answered decision, the option its answer in force chose and that option's `decided` line (None when unwritten);
    None for any other entry (decision product/inspection/decision/decision-statement, answered stated)."""
    names = settling_of(snapshot)
    found = next((item for item in decisions(snapshot) if item.address == address), None) if names and names.decided else None
    force = found.in_force if found else None
    if names is None or names.decided is None or force is None or not force.by_answer:
        return None
    option = address.part(names.option, force.option)
    entry = snapshot.entries.get(option)
    return option, entry.text(names.decided) if entry else None


def decided_line(snapshot: Snapshot, address: Address) -> str | None:
    """The one line a reader outside review gets of an answered decision, when written."""
    return found[1] if (found := decided(snapshot, address)) else None


def _finding(decision: Decision, problem: Problem, detail: str) -> Finding:
    return Finding(problem, decision.entry.path, detail, decision.address)


def _uneven(decision: Decision) -> list[Finding]:
    """D2: every option names the same addresses and, where two give fields, the same fields."""
    named = [set(sets) for sets in decision.options.values()]
    uneven: list[str] = sorted(set.union(*named) - set.intersection(*named)) if named else []
    found = [_finding(decision, Problem.UNEVEN_OPTIONS, f"options name {uneven} unevenly")] if uneven else []
    for address in sorted(set.union(*named) if named else set()):
        given = [set(value) for sets in decision.options.values() if isinstance(value := sets.get(address), dict)]
        if any(item != given[0] for item in given):
            found.append(_finding(decision, Problem.UNEVEN_OPTIONS, f"{address}: options give different fields"))
    return found


def _two_homes(found: list[Decision]) -> list[Finding]:
    """D4: no slot is set by two decisions; no address is null in one decision and named by another."""
    by_address: dict[str, dict[Address, set[str | None]]] = {}
    for decision in found:
        fields, absent = settles(decision)
        for address in fields:
            owned: set[str | None] = set(fields[address])
            if address in absent:
                owned.add(None)
            by_address.setdefault(address, {})[decision.address] = owned
    problems: list[Finding] = []
    for address, owners in sorted(by_address.items()):
        for number, (one, names) in enumerate(owners.items()):
            for other, more in list(owners.items())[number + 1 :]:
                if (names & more) or None in names or None in more:
                    problems.append(
                        _finding(
                            next(item for item in found if item.address == other), Problem.TWO_HOMES, f"{address} is also settled by {one}"
                        )
                    )
    return problems


def _times(decision: Decision) -> list[Finding]:
    """D5: two answers with equal `at`."""
    stamps = [answer.at for answer in decision.answers if answer.at is not None]
    return [_finding(decision, Problem.EQUAL_AT, "two answers have the same time")] if len(stamps) != len(set(stamps)) else []


def _in_force(snapshot: Snapshot, decision: Decision) -> list[Finding]:
    """D6: the settled entries equal the sets of the option in force."""
    force = decision.in_force
    problems: list[Finding] = []
    for text, given in sorted((force.sets if force else {}).items()):
        address = parse_address(text, snapshot.ontology)
        entry = snapshot.entries.get(address) if address else None
        if given is None and entry is not None:
            problems.append(_finding(decision, Problem.NOT_IN_FORCE, f"{text} exists but the option in force says no"))
        elif isinstance(given, dict) and entry is None:
            problems.append(_finding(decision, Problem.NOT_IN_FORCE, f"{text} is absent but the option in force gives it fields"))
        elif isinstance(given, dict) and entry is not None:
            problems += [
                _finding(decision, Problem.NOT_IN_FORCE, f"{text}.{name} is {entry.fields.get(name)!r}, in force: {value!r}")
                for name, value in given.items()
                if entry.fields.get(name) != value
            ]
    return problems


def _delegation(found: list[Decision], decision: Decision, answer: Answer) -> list[Finding]:
    """D10: an agent's answer (one with `delegated`) names a decision whose answer in force is a person's."""
    if answer.who == "human":
        problems: list[str] = []
    else:
        given = next((d for d in found if d.address == answer.delegated), None)
        newest = given.newest if given else None
        problems = (
            []
            if newest is not None and newest.who == "human"
            else ["an agent's answer names in delegated the decision whose answer in force is the person's that let it decide"]
        )
    return [_finding(decision, Problem.BAD_DELEGATION, detail) for detail in problems]


def _reason_twice(snapshot: Snapshot, found: list[Decision]) -> list[Finding]:
    """An entry an answered option sets has its reason there: a `because` that also names a decision gives it a second home
    (software/ontology/decision/reason-one-home, answered computed). A principle or a pain it cites is no second home."""
    named = {decision.address for decision in found}
    because, setters = snapshot.ontology.roles.because, dict[str, list[Address]]()
    for decision in found:
        if (force := decision.in_force) is not None and force.by_answer:
            for text, given in force.sets.items():  # a `because` the answer itself writes is the owner's: asked again, not dropped
                if isinstance(given, dict) and because not in given:
                    setters.setdefault(text, []).append(decision.address)
    problems: list[Finding] = []
    for text, by in sorted(setters.items()):
        address = snapshot.resolve(text)
        if address is None or address not in snapshot.entries:
            continue
        if cited := sorted(str(item) for item in snapshot.links.forward(address, because) if item in named):
            detail = f"set by {', '.join(map(str, by))}; drop {', '.join(cited)} from {because}: the answer that sets it is its reason"
            problems.append(Finding(Problem.REASON_TWICE, snapshot.entries[address].path, detail, address))
    return problems + _cites_its_setter(snapshot, found, {item.address for item in problems})


def _cites_its_setter(snapshot: Snapshot, found: list[Decision], reported: set[Address | None]) -> list[Finding]:
    """An entry whose `because` names a decision an option of which sets it, answered or not: refused at once, so the owner's
    answer is never refused later (software/ontology/decision/reason-one-home, answered computed; ogy-t1jb). A `because` the
    option itself writes is the owner's and stays."""
    because, problems = snapshot.ontology.roles.because, list[Finding]()
    for decision in found:
        texts = {text for sets in decision.sets_all() for text, given in sets.items() if isinstance(given, dict) and because not in given}
        for text in sorted(texts):
            address = snapshot.resolve(text)
            if address is None or address not in snapshot.entries or address in reported:
                continue
            if decision.address in snapshot.links.forward(address, because):
                detail = f"drop {decision.address} from {because}: the option that sets this entry is its reason"
                problems.append(Finding(Problem.REASON_TWICE, snapshot.entries[address].path, detail, address))
    return problems


def check_decisions(snapshot: Snapshot, _source: Source) -> list[Finding]:
    """D2, D4 to D6, D10 as a check: `(Snapshot, Source) -> list[Finding]`. Not registered in `CHECKS` here."""
    found = decisions(snapshot)
    problems = _two_homes(found) + _reason_twice(snapshot, found)
    for decision in found:
        problems += [
            *_uneven(decision),
            *_times(decision),
            *_in_force(snapshot, decision),
            *(item for answer in decision.answers for item in _delegation(found, decision, answer)),
        ]
        if not decision.answers and decision.proposal is None and decision.options:  # no options: a bare question, asked as it is
            problems.append(_finding(decision, Problem.NO_PROPOSAL, "a decision with options and no answer needs a proposal"))
    return problems
