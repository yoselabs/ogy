"""An answered decision whose answer sets no entry is work until something cites it (decision
software/cli/decision/answered-uncited-is-work, answered computed): a kind file, an entry's `because`, or code, the text
"decision <address>" in a file `ogy.yml` lists in `cites`, read as plain text (decision
software/cli/decision/citations-outside-python, answered entry-or-declared-file)."""

import json
from collections.abc import Callable, Mapping
lazy from pathlib import Path

import pytest
from tests.v1_fixtures import REASON, Kb, ogy, write

from ogy import cli
from ogy.citations import built_as, cited_in, rebuilt, uncited
from ogy.config import ConfigError, parse
from ogy.ontology import OntologyError, fitted, packaged
from ogy.proposalwork import owed as proposal_owed
from ogy.receipts import CHANGE, _uncited
from ogy.source import listed

type Make = Callable[[Mapping[str, str | None] | None], Kb]

ASKED = "product/app/decision/how"
DECISION = """\
question: How?
options:
  quick: {label: Quickly}
proposal: {chose: quick, why: Fast.}
answers: [{chose: quick, said: Quickly, at: '2026-11-12T10:05:00+01:00', where: 'ai:x'}]
"""


def test_an_answer_that_sets_nothing_is_work_until_cited(kb: Make) -> None:
    made = kb({"product/app/decision/how.yml": DECISION})
    assert [str(item) for item in uncited(made.snapshot, set())] == [ASKED]
    assert uncited(made.snapshot, {ASKED}) == []  # code cites it
    cited = kb({"product/app/decision/how.yml": DECISION, "product/app/pains.yml": f"- {{id: slow, says: Slow., because: [{ASKED}]}}\n"})
    assert uncited(cited.snapshot, set()) == []  # an entry cites it


NO = """\
question: A fish aisle?
options:
  no: {label: No fish aisle, sets: {product/app/rule/fish-aisle: null}}
proposal: {chose: no, why: Small shop.}
answers: [{chose: no, said: No, at: '2026-11-12T10:05:00+01:00', where: 'ai:x'}]
"""


def test_a_no_that_sets_the_declined_entry_to_null_is_a_boundary_and_no_work(kb: Make) -> None:
    """Decision software/cli/decision/answer-that-builds-nothing, answered boundary: the absent entry is the boundary ogy checks,
    so the answer needs no citation; the work note names the three classes for the no that sets nothing."""
    made = kb({"product/app/decision/fish.yml": NO})
    assert uncited(made.snapshot, set()) == []
    note = _uncited(kb({"product/app/decision/how.yml": DECISION}).snapshot, set())[0].note
    assert "null" in note and "a rule its proof holds" in note and "judgement" in note


RUST = "software/app/decision/rust"
TOOLCHAIN = "software/app/dependency/rust-toolchain"
BUILT_WITH_RUST = "software/app/rule/built-with-rust"
ANSWER = "answers: [{chose: rust, said: Rust, at: '2026-11-12T10:05:00+01:00', where: 'ai:x'}]\n"
BARE = f"""\
question: Rewrite it in Rust?
options:
  rust: {{label: Rust}}
  python: {{label: Keep Python}}
proposal: {{chose: rust, why: Speed.}}
{ANSWER}"""
SETS = f"""\
question: Rewrite it in Rust?
options:
  rust:
    label: Rust
    sets:
      {TOOLCHAIN}: {{says: Builds the service., pin: rustc 1.90, satisfies: [{BUILT_WITH_RUST}]}}
      {BUILT_WITH_RUST}: {{says: The service is built from Rust.}}
  python: {{label: Keep Python, sets: {{{TOOLCHAIN}: null, {BUILT_WITH_RUST}: null}}}}
proposal: {{chose: rust, why: Speed.}}
{ANSWER}"""


def test_a_technology_change_sets_a_toolchain_dependency_and_a_rule_its_proof_holds(kb: Make) -> None:
    """Decision product/inspection/decision/tech-change-sets: answered as a bare software decision it is work whose note leads
    with what it must set; once its option sets the dependency and the rule (the docs/guidance.md example), it is no citation
    work and the rule waits on its proof."""
    bare = _uncited(kb({f"{RUST}.yml": BARE}).snapshot, set())
    assert [item.address for item in bare] == [RUST] and bare[0].note.startswith(CHANGE)
    product = _uncited(kb({"product/app/decision/how.yml": DECISION}).snapshot, set())[0].note
    assert not product.startswith(CHANGE)  # the first layer's answers keep the plain note
    sets = {
        f"{RUST}.yml": SETS,
        f"{TOOLCHAIN}.yml": f"says: Builds the service.\npin: rustc 1.90\nsatisfies: [{BUILT_WITH_RUST}]\n",
        f"{BUILT_WITH_RUST}.yml": "says: The service is built from Rust.\n",
    }
    made = kb(sets)
    assert RUST not in {str(address) for address in uncited(made.snapshot, set())}  # the fixture keeps how.yml from above
    rule = made.snapshot.resolve(BUILT_WITH_RUST)
    assert rule is not None and made.snapshot.needs_proof(rule)
    assert made.findings() == set()  # the guidance example is a valid knowledge base


def test_an_agent_follows_the_note_on_an_answered_technology_change(repo: Path) -> None:
    """Through the command line: the bare decision answered is work naming what it sets; putting the sets on its options
    afterwards clears it, and the rule waits on its proof."""
    options = {"rust": {"label": "Rust", "decided": "Rust"}, "python": {"label": "Keep Python", "decided": "Keep Python"}}
    bare = {
        "address": RUST,
        "because": [REASON],
        "question": "Rewrite it in Rust?",
        "options": options,
        "proposal": {"chose": "rust", "why": "Speed."},
    }
    assert write(repo, "--rev", ".", "put", json.dumps([bare]))[0] == cli.OK
    said = ("--said", "Rust", "--where", "ai:test/1", "--decided", "The service is rewritten in Rust.")
    assert write(repo, "--rev", ".", "answer", RUST, "rust", *said)[0] == cli.OK
    lines = ogy(repo, "--rev", ".", "work")[1]
    assert any(line.startswith(f"uncited: {RUST} ") and CHANGE in line for line in lines), lines
    rule = {"says": "The service is built from Rust."}
    toolchain = {"says": "Builds the service.", "pin": "rustc 1.90", "satisfies": [BUILT_WITH_RUST]}
    sets = {
        "rust": {"label": "Rust", "decided": "Rust", "sets": {TOOLCHAIN: toolchain, BUILT_WITH_RUST: rule}},
        "python": {"label": "Keep Python", "decided": "Keep Python", "sets": {TOOLCHAIN: None, BUILT_WITH_RUST: None}},
    }
    records = [{"address": RUST, "options": sets}, {"address": TOOLCHAIN, **toolchain}, {"address": BUILT_WITH_RUST, **rule}]
    code, lines = write(repo, "--rev", ".", "put", json.dumps(records))
    assert code == cli.OK, lines
    assert ogy(repo, "--rev", ".", "check")[0] == cli.OK
    lines = ogy(repo, "--rev", ".", "work")[1]
    assert not any(line.startswith(f"uncited: {RUST}") for line in lines), lines
    assert any(line.startswith(f"unbuilt: {BUILT_WITH_RUST} ") for line in lines), lines


def test_an_unanswered_decision_is_no_citation_work(kb: Make) -> None:
    made = kb({"product/app/decision/how.yml": DECISION.split("answers:", 1)[0]})
    assert uncited(made.snapshot, set()) == []


def test_any_language_cites_a_decision_in_plain_text() -> None:
    other = "product/app/decision/other"  # built from parts: this file is read for citations, and no decision of ogy has this address
    texts = {"a.py": f'"""Reads it (decision {ASKED})."""\n', "b.js": f"// decision {other}\n", "c.md": "No citation."}
    assert cited_in(texts) == {ASKED, other}


def test_ogy_yml_lists_the_paths_read_for_citations() -> None:
    assert parse("land: main\ncites: [src/, justfile]\n").cites == ("src/", "justfile")
    assert parse("land: main\n").cites == ()
    assert listed("src/app/x.js", ("src/", "justfile")) and listed("justfile", ("src/", "justfile"))
    assert not listed("docs/research/audit.md", ("src/", "justfile")) and not listed("srcx/y", ("src/",))
    with pytest.raises(ConfigError, match="cites"):
        parse("cites: src/\n")


def test_a_repository_declares_its_own_file_suffixes() -> None:
    """Principle constitution/principle/technology-agnostic: the shipped ontology names no language; ogy.yml gives the suffixes
    each evidence scheme and a proof name, and a scheme the ontology does not have is refused."""
    found = parse("land: main\nevidence: {code: [.ts, .tsx]}\nproof: [.test.ts]\n")
    assert found.evidence == {"code": (".ts", ".tsx")} and found.proof == (".test.ts",)
    assert packaged().declared.evidence["code"].files == () and packaged().declared.proof.files == ()
    fit = fitted(packaged(), found.evidence, found.proof)
    assert fit.declared.evidence["code"].files == (".ts", ".tsx") and fit.declared.proof.files == (".test.ts",)
    with pytest.raises(OntologyError, match="evidence names java"):
        fitted(packaged(), {"java": (".java",)}, ())
    with pytest.raises(ConfigError):
        parse("land: main\nevidence: {code: .py}\n")


PROPOSED = """\
question: Should the late fee be 20% of the price, charged after 3 days?
options:
  yes: {label: 'Yes, a fee', sets: {}}
  "no": {label: 'No fee', sets: {}}
proposal: {chose: "yes", why: Members return tools sooner; see `ogy work` and commit 447cc15a of 2026-11-27.}
"""


def test_a_proposed_decision_that_sets_nothing_or_holds_a_number_is_agent_work_while_proposed(kb: Make) -> None:
    """Decision software/cli/decision/proposal-sets-nothing (answered at-proposal): before the owner answers, not after."""
    made = kb({"product/app/decision/how.yml": PROPOSED}).snapshot
    found = {(address, status, note.split(":")[0]) for address, status, note in proposal_owed(made, set())}
    assert found == {(ASKED, "sets nothing", "its options set nothing"), (ASKED, "number in text", "20%, 3 days")}  # no date or hash
    assert [status for _, status, _ in proposal_owed(made, {ASKED})] == ["number in text"]  # code cites why it sets none
    answered = PROPOSED + "answers: [{chose: 'no', said: No, at: '2026-11-12T10:05:00+01:00', where: 'ai:x'}]\n"
    assert proposal_owed(kb({"product/app/decision/how.yml": answered}).snapshot, set()) == []  # answered: never rewritten


TWICE = DECISION.replace("  quick: {label: Quickly}", "  quick: {label: Quickly}\n  slow: {label: Slowly}").replace(
    "where: 'ai:x'}]", "where: 'ai:x'}, {chose: slow, said: Slowly, at: '2026-11-13T10:05:00+01:00', where: 'ai:x'}]"
)


def test_a_newer_answer_of_a_decision_code_cites_is_work_until_a_citation_names_it(kb: Make) -> None:
    """A decision cited in code whose answer in force chose an option no citation names, after its answers chose another, is
    work: the code was built for the older answer. A citation names its option as "decision <address>, answered <option>"."""
    assert built_as({"a.py": f"Built here: decision {ASKED}, answered slow.\n", "b.py": f"(decision {ASKED})"}) == {ASKED: {"slow"}}
    made = kb({"product/app/decision/how.yml": TWICE})
    assert rebuilt(made.snapshot, {ASKED: frozenset()}) == [(made.snapshot.resolve(ASKED), "slow", [])]
    assert rebuilt(made.snapshot, {ASKED: frozenset({"quick"})}) == [(made.snapshot.resolve(ASKED), "slow", ["quick"])]
    assert rebuilt(made.snapshot, {ASKED: frozenset({"slow"})}) == []
    once = kb({"product/app/decision/how.yml": DECISION})
    assert rebuilt(once.snapshot, {ASKED: frozenset()}) == []  # one answer: the code built it
