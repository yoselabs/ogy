"""The `src` of every entry: items of the ontology's evidence schemes that exist (E2, E3, E6); an entry whose kind needs its own
evidence has it (E1, E4): a src, a decision settling it, a person's yes to it, or a `because` that reaches one; `proof` items
are `path::function` naming a test that exists, or `code:<path>#<symbol>` naming a place in code (E5).
The common fields are read in the roles `ontology.yml` gives them.

A `because` to a decision is evidence only when that decision is answered or one of its options sets the entry, and the
no-evidence finding names one remedy, chosen by the entry's state. `because: [unknown]` is accepted and names nothing: it
marks a relayed reason owed, which is no evidence; the answered starter card that sets the entry is.

Built here: decision product/inspection/decision/because-as-evidence.
Built here: decision software/ontology/decision/value-names-its-place, answered place-in-proof.
Built here: decision product/inspection/decision/relayed-why.
"""

import re
from dataclasses import dataclass
lazy from collections.abc import Callable

from ogy.astgrep import TONGUES, definitions, language_of
from ogy.evidence import Read, check_items, is_place, symbol_hash
from ogy.kindinput import Track
from ogy.kinds import Evidence
from ogy.links import UNKNOWN, link_items, resolve
from ogy.model import Address, Entry, Finding, Problem, link_values
from ogy.settle import Decision, decisions, settles, settling_of
lazy from ogy.declared import Declared
lazy from ogy.snapshot import Snapshot
lazy from ogy.source import Source


def _proofs(declared: Declared, entry: Entry, read: Read, *, place: bool = False) -> list[Finding]:
    """E5: each proof item is `<repo path><suffix>::<function>`, a suffix of the ontology's `proof.files`, and names a test that
    exists: the file is in the repository and defines the function (`Class::method` for a method) (decision built-line-writer)."""
    name, suffixes = declared.roles.proof, declared.proof.files
    if not suffixes and entry.fields.get(name):  # the repository names them (principle technology-agnostic)
        return [Finding(Problem.MISSING_PROOF, entry.path, f"ogy.yml names no file suffix for {name} (proof: [<suffix>])", entry.address)]
    form = re.compile(rf"^[\w./-]+(?:{'|'.join(map(re.escape, suffixes))})(::[A-Za-z_]\w*)+$")
    raw = entry.fields.get(name)
    items: list[object] = raw if isinstance(raw, list) else [] if raw is None else [raw]
    found: list[Finding] = []
    for item in items:
        if isinstance(item, str) and is_place(item, declared.evidence) and not place:
            found.append(
                Finding(
                    Problem.MISSING_PROOF,
                    entry.path,
                    f"{name} {item!r} is a place in code: only a kind tracked as place takes one",
                    entry.address,
                )
            )
        elif isinstance(item, str) and is_place(item, declared.evidence):  # a place in code, `code:<path>#<symbol>`
            found += [
                Finding(problem.code, entry.path, f"{name} {item!r} names no place: {problem.detail}", entry.address)
                for problem in check_items([item], read, declared.evidence)
            ]
        elif not isinstance(item, str) or not form.match(item) or item.startswith("/") or ".." in item.split("/"):
            found.append(
                Finding(Problem.MISSING_PROOF, entry.path, f"{name} {item!r} is not <path>{'|'.join(suffixes)}::<function>", entry.address)
            )
        elif (why := _absent(item, read)) is not None:
            found.append(Finding(Problem.MISSING_PROOF, entry.path, f"{name} {item!r} names no test: {why}", entry.address))
    return found


_TEST_ATTRIBUTE = re.compile(r"#\[\s*(?:\w+::)*\w*test\w*\b")  # `#[test]`, `#[tokio::test]`, `#[test_case(..)]`


def _rust_test(text: str, qualified: str) -> bool:
    """A rust test id names a function (its path through modules, `tests::it_works` is `tests.it_works`) that has a test attribute."""
    found = next((place for place in definitions(text, "rust") if place.name == qualified), None)
    if found is None:
        return False
    attributes: list[str] = []
    for line in reversed(
        text.splitlines()[: found.start]
    ):  # the attributes and comments just above the function, up to the first other line
        if not line.strip().startswith(("#[", "//")):
            break
        attributes.append(line)
    return any(_TEST_ATTRIBUTE.search(line) for line in attributes)


def _js_test(text: str, name: str) -> bool:
    """A ts/js test id names a function, or the string a `test(..)` or `it(..)` call takes (as a whole, not a part of another)."""
    called = re.compile(rf"\b(?:it|test)(?:\.\w+)?\(\s*([\"'`]){re.escape(name)}\1")
    return symbol_hash(text, name, "typescript") is not None or called.search(text) is not None


def _absent(item: str, read: Callable[[str], str | None]) -> str | None:
    """Why a test id `<path>::<name>` names no test, else None. Python, rust, ts/js and tsx: the file defines the test (a rust one has
    a test attribute); any other language ast-grep has no symbol table for: only that the file exists is checked."""
    path, *names = item.split("::")
    text = read(path)
    if text is None:
        return f"{path} is not in the repository"
    language = "python" if path.endswith(".py") else language_of(path)
    if language not in TONGUES:
        return None
    if language == "python":
        name = ".".join(names)
        return None if symbol_hash(text, name, "python") is not None else f"{path} defines no {name}"
    if language == "rust":
        name = ".".join(names)
        return None if _rust_test(text, name) else f"{path} defines no test {'::'.join(names)} (a function with a #[test] attribute)"
    name = names[-1].rpartition(" > ")[2] if names else ""
    return None if _js_test(text, name) else f"{path} defines no test {name} (a function, or the name a test(..) or it(..) call takes)"


@dataclass(frozen=True)
class _Settled:
    """The decisions by address, and every address some option of one sets."""

    by: dict[Address, Decision]
    sets: set[str]

    def counts(self, decision: Decision, address: Address) -> bool:
        """A decision a `because` cites is evidence only when it is answered or one of its options sets the entry
        (product/inspection/decision/because-as-evidence, answered answered-or-sets)."""
        force = decision.in_force
        return (force is not None and force.by_answer) or str(address) in settles(decision)[0]


def _cited(snapshot: Snapshot, address: Address) -> list[Address]:
    """The entries the entry's `because` names, in order."""
    because = snapshot.ontology.roles.because
    items = [item for item in link_items(snapshot.ontology, snapshot.entries[address]) if item.field == because]
    targets = (resolve(snapshot.ontology, snapshot.entries, address, item).target for item in items)
    return [target for target in targets if target is not None]


def _grounded(snapshot: Snapshot, settled: _Settled, address: Address, seen: set[Address]) -> bool:
    """E1/E4: the entry has `src`, is settled by a decision, a person agreed to it, or a `because` of it is grounded; a
    decision it cites grounds it only when answered or when one of its options sets the entry."""
    if address in seen:
        return False
    seen.add(address)
    entry, kind = snapshot.entries[address], snapshot.kind_of(address)
    if kind.evidence_mode is Evidence.NONE:
        return True
    if kind.evidence_mode is Evidence.INHERIT:
        parent = address.parent()
        return parent is None or parent not in snapshot.entries or _grounded(snapshot, settled, parent, seen)
    roles = snapshot.ontology.roles
    if link_values(entry.fields.get(roles.src)) or str(address) in settled.sets or isinstance(entry.fields.get(roles.agreed), dict):
        return True
    for found in _cited(snapshot, address):
        decision = settled.by.get(found)
        if settled.counts(decision, address) if decision is not None else _grounded(snapshot, settled, found, seen):
            return True
    return False


def _remedy(snapshot: Snapshot, settled: _Settled, address: Address) -> str:
    """The state of an entry with no evidence and the one remedy for it."""
    roles, names = snapshot.ontology.roles, settling_of(snapshot)
    schemes = [name for name, scheme in snapshot.ontology.declared.evidence.items() if scheme.files]  # those a src may name now
    sets = f"`{names.sets}`" if names else "`sets`"
    for found in _cited(snapshot, address):
        if (decision := settled.by.get(found)) is not None and not settled.counts(decision, address):
            move = f"move this entry from `{roles.because}` to an option's {sets} of the decision that heard it"
            return f"{found} is unanswered and does not set this entry: {move}"
    if UNKNOWN in link_values(snapshot.entries[address].fields.get(roles.because)):
        owed = f"`{roles.because}: [{UNKNOWN}]` is a relayed reason owed, not evidence"
        return f"{owed}: put it as an option's {sets} of the card that heard it"
    if schemes:
        return f"no {roles.src}: give it a {roles.src} ({' or '.join(f'{name}:...' for name in schemes)})"
    return f"no {roles.src}: put it as an option's {sets} of a decision for the owner"


def _no_evidence(snapshot: Snapshot) -> list[Finding]:
    found = decisions(snapshot)
    settled = _Settled({decision.address: decision for decision in found}, {text for decision in found for text in settles(decision)[0]})
    out: list[Finding] = []
    for address, entry in snapshot.entries.items():
        kind = snapshot.kind_of(address)
        if kind.evidence_mode is not Evidence.OWN or _grounded(snapshot, settled, address, set()):
            continue
        detail = f"{kind.kind} needs evidence of its own: {_remedy(snapshot, settled, address)}"
        out.append(Finding(Problem.NO_EVIDENCE, entry.path, detail, address))
    return out


def check_evidence(snapshot: Snapshot, source: Source) -> list[Finding]:
    found: list[Finding] = _no_evidence(snapshot)
    declared = snapshot.ontology.declared
    for entry in snapshot.entries.values():
        found += _proofs(declared, entry, source.repo_file, place=snapshot.kind_of(entry.address).tracked is Track.PLACE)
        items = link_values(entry.fields.get(declared.roles.src))
        found += [
            Finding(problem.code, entry.path, f"{problem.address}: {problem.detail}", entry.address)
            for problem in check_items(list(items), source.repo_file, declared.evidence)
        ]
    return found
