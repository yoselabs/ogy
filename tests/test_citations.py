"""An answered decision whose answer sets no entry is work until something cites it (decision
software/cli/decision/answered-uncited-is-work, answered computed): a kind file, an entry's `because`, or code, the text
"decision <address>" in a file `ogy.yml` lists in `cites`, read as plain text (decision
software/cli/decision/citations-outside-python, answered entry-or-declared-file)."""

from collections.abc import Callable, Mapping

import pytest
from tests.conftest import Kb

from ogy.citations import cited_in, uncited
from ogy.config import ConfigError, parse
from ogy.ontology import OntologyError, fitted, packaged
from ogy.receipts import _uncited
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


def test_an_unanswered_decision_is_no_citation_work(kb: Make) -> None:
    made = kb({"product/app/decision/how.yml": DECISION.split("answers:", 1)[0]})
    assert uncited(made.snapshot, set()) == []


def test_any_language_cites_a_decision_in_plain_text() -> None:
    texts = {"a.py": f'"""Reads it (decision {ASKED})."""\n', "b.js": "// decision product/app/decision/other\n", "c.md": "No citation."}
    assert cited_in(texts) == {ASKED, "product/app/decision/other"}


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
