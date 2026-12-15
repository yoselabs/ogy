"""`code:<path>#<fragment>`: a symbol or an ast-grep pattern, looked up by ast-grep in every language (rule
software/ontology/rule/code-citation-pattern), and the earlier symbol reader's hashes kept to the character."""

import json
import re
from functools import lru_cache
from pathlib import Path

import py_symbols
import pytest
from tests.test_writes import w
from tests.v1_fixtures import ogy, python

from ogy import astgrep, built, cli, evidence
from ogy.snapshot import load
from ogy.source import WorktreeSource

ROOT = Path(__file__).parent.parent
pytestmark = pytest.mark.usefixtures("cached_yaml")
PY = """\
FEE = 3
type Days = int


@decorated
def late_fee(days):
    return days * FEE  # per day


class Loan:
    state: str = "open"

    def close(self):
        return self._shut("now", 1)

    @property
    def open(self):
        return self._shut("later", 2)


def run(loan):
    loan.close()
    loan.close()
"""
TS = """\
export const fee = 3;
export function lateFee(days: number): number { return days * fee; }
class Loan { close(): void { shut("now"); } }
type Days = number;
"""
RS = """\
const FEE: u32 = 3;
fn late_fee(days: u32) -> u32 { days * FEE }
struct Loan;
impl Loan { fn close(&self) { shut("now"); } }
"""


@pytest.mark.parametrize(
    ("fragment", "text"),
    [
        ("FEE", "FEE = 3"),
        ("Days", "type Days = int"),
        ("late_fee", "@decorated\ndef late_fee(days):\n    return days * FEE  # per day"),
        ("Loan.state", 'state: str = "open"'),
        ("Loan.close", 'def close(self):\n        return self._shut("now", 1)'),
        ("Loan.open", '@property\ndef open(self):\n    return self._shut("later", 2)'),
    ],
)
def test_a_symbol_is_the_text_of_its_definition(fragment: str, text: str) -> None:
    found = evidence.lookup(PY, "app.py", fragment)
    assert found.place is not None, found.why
    assert found.place.text == text


def test_a_pattern_names_the_one_place_it_matches() -> None:
    found = evidence.lookup(PY, "app.py", 'self._shut("later", $N)')
    assert found.place is not None and found.place.text == 'self._shut("later", 2)'


def test_a_fragment_matching_no_place_or_several_is_no_place() -> None:
    assert evidence.lookup(PY, "app.py", "nothing_here").why == "does not define nothing_here"
    assert "has no place matching" in evidence.lookup(PY, "app.py", "nothing($X)").why
    several = evidence.lookup(PY, "app.py", "loan.close()")
    assert several.place is None and "has 2 places matching loan.close(), at lines 22, 23" in several.why


def test_the_same_lookup_reads_typescript_and_rust() -> None:
    assert evidence.lookup(TS, "app.ts", "lateFee").place is not None
    assert evidence.lookup(TS, "app.ts", "fee").place is not None
    assert evidence.lookup(TS, "app.ts", "Loan.close").place is not None
    assert evidence.lookup(TS, "app.ts", "shut($S)").place is not None
    assert evidence.lookup(RS, "lib.rs", "late_fee").place is not None
    assert evidence.lookup(RS, "lib.rs", "FEE").place is not None
    assert evidence.lookup(RS, "lib.rs", "Loan.close").place is not None
    assert evidence.lookup(RS, "lib.rs", "shut($S)").place is not None
    assert evidence.lookup("x", "app.zzz", "x").place is None


def _hash(text: str, path: str, fragment: str) -> str | None:
    """The hash the receipt path stores for a citation: `evidence.receipt` reads exactly this."""
    return evidence.body_hash(evidence.lookup(text, path, fragment).place)


def test_a_place_in_python_is_hashed_as_the_old_reader_did() -> None:
    for name in ("FEE", "Days", "late_fee", "Loan", "Loan.close", "Loan.open", "run"):
        assert _hash(PY, "app.py", name) == py_symbols.symbol_hash(PY, name, length=12), name


SHADOWS = """\
import logging
logger = logging.getLogger("x")
logger.propagate = False
TABLE = {}
TABLE["a"] = 1
x: int
x = 3
(a, (b, *c)) = 1, (2, 3)


class Loan:
    @property
    def open(self):
        return 1

    @open.setter
    def open(self, value):
        pass
"""


def test_only_a_name_an_assignment_binds_is_a_symbol_and_a_name_defined_twice_is_one_symbol() -> None:
    names = [place.name for place in astgrep.definitions(SHADOWS, "python")]
    assert names.count("logger") == 1 and names.count("TABLE") == 1  # `logger.propagate = ...` and `TABLE["a"] = ...` bind no name
    assert {"a", "b", "c", "x", "Loan.open"} <= set(names)
    for name in ("x", "Loan.open", "logger", "TABLE", "b"):
        found = evidence.lookup(SHADOWS, "app.py", name)
        assert found.place is not None and not found.several, (name, found.why)
        assert evidence.body_hash(found.place) == py_symbols.symbol_hash(SHADOWS, name, length=12), name
    assert evidence.lookup(SHADOWS, "app.py", "x").place.text == "x: int"  # type: ignore[union-attr]
    assert evidence.lookup(SHADOWS, "app.py", "Loan.open").place.text.startswith("@property")  # type: ignore[union-attr]


def _citations() -> list[str]:
    """Every `code:<path>#<symbol>` written in the knowledge base: an entry's `src` and `proof`, and a built line's receipts."""
    items: list[str] = []
    for path in sorted((ROOT / "docs/kb").rglob("*.yml")):
        items += re.findall(r"""code:[^\s'",\]}]+#[A-Za-z_][\w.]*""", path.read_text())
    return items


@pytest.fixture
def parsed_code(monkeypatch):
    # Both readers still resolve and hash every symbol. Only their immutable parse
    # trees are reused while scanning one file; the next file evicts the last.
    monkeypatch.setattr(astgrep, "_root", lru_cache(maxsize=1)(astgrep._root))
    monkeypatch.setattr(py_symbols, "_parse", lru_cache(maxsize=1)(py_symbols._parse))


@pytest.mark.usefixtures("parsed_code")
def test_every_code_citation_of_this_knowledge_base_hashes_as_before() -> None:
    """The stored `sourced` hashes must not move with the reader: old and new agree on every symbol the base cites."""
    items = _citations()
    assert len(items) > 300
    unresolved: list[str] = []
    for item in items:
        path, _, symbol = item.removeprefix("code:").partition("#")
        text = (ROOT / path).read_text() if (ROOT / path).is_file() else ""
        old = py_symbols.symbol_hash(text, symbol, length=12)
        new = _hash(text, path, symbol)
        assert old == new, item
        if old is None:
            unresolved.append(item)
    assert len(unresolved) <= 7  # the historical ones (they were already `code changed since captured`)


@pytest.mark.usefixtures("parsed_code")
def test_every_symbol_of_every_python_file_and_every_stored_receipt_hashes_as_before() -> None:
    record = built.read_all(ROOT / "docs/kb")
    seen = 0
    for line in record.values():
        for key in (*line.sourced, *line.proofs):
            path, sep, symbol = key.removeprefix("code:").partition("#" if key.startswith("code:") else "::")
            if not sep or not path.endswith(".py") or not (ROOT / path).is_file():
                continue
            text = (ROOT / path).read_text()
            symbol = symbol.replace("::", ".")
            assert _hash(text, path, symbol) == py_symbols.symbol_hash(text, symbol, length=12), key
            seen += 1
    assert seen > 200
    for path in [*(ROOT / "src").rglob("*.py"), *(ROOT / "tests").rglob("*.py")]:
        text = path.read_text()
        for place in astgrep.definitions(text, "python"):
            found = evidence.lookup(text, str(path), place.name).place  # the receipt path: a name defined twice is its first definition
            assert found is not None and found.text == getattr(py_symbols.find(text, place.name), "text", None), (path, place.name)


def test_the_knowledge_base_reads_the_same_with_the_new_reader() -> None:
    snapshot = load(WorktreeSource(ROOT, "docs/kb"), python())
    assert snapshot.entries


def test_a_pattern_citation_is_put_stamped_and_read_back_as_written(repo: Path) -> None:
    """A pattern holds spaces, quotes, commas and `$`: it goes through the put, the built line (flow YAML) and the work rows whole."""
    (repo / "app.py").write_text('def lend():\n    return fee("late", 3)\n')
    pattern = 'fee("late", $N)'
    link = f"code:app.py#{pattern}"
    rule = {
        "address": "product/app/rule/late",
        "says": "A late loan costs a fee.",
        "src": [link],
        "proof": ["tests/test_rules.py::test_holds"],
    }
    (repo / "tests").mkdir()
    (repo / "tests/test_rules.py").write_text("def test_holds():\n    assert True\n")
    code, lines = w(repo, "put", json.dumps(rule))
    assert code == cli.OK, lines
    report = '<testsuites><testsuite><testcase classname="tests.test_rules" name="test_holds" /></testsuite></testsuites>'
    (repo / "r.xml").write_text(report)
    code, lines = w(repo, "stamp", "--report", "r.xml")
    assert code == cli.OK, lines
    line = built.read_all(repo / "docs/kb")["product/app/rule/late"]
    assert line.sourced == {link: evidence.body_hash(evidence.lookup((repo / "app.py").read_text(), "app.py", pattern).place)}
    assert ogy(repo, "check")[0] == cli.OK
    (repo / "app.py").write_text('def lend():\n    return fee("late", 4)\n')
    _, rows = ogy(repo, "work")
    assert any(row.startswith("code changed since captured: product/app/rule/late") and link in row for row in rows), rows
