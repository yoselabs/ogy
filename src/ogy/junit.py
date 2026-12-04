"""A JUnit XML report read for what each test did, so any language's test runner can prove an entry (decision
software/ontology/decision/stamping-across-languages, answered junit-report). No test framework is imported: pytest, vitest, jest and
cargo nextest write the same elements (`testcase` with a `classname`, a `name`, and a `failure`, `error` or `skipped` child), and
this module reads those and nothing else.

A proof item names a test as `<path>::<name>` (`<path>::<Class>::<name>` in Python). The report is searched for it, never the other
way round: a proof item looks for the test cases that can carry its id under the spellings the runners use, and a case no proof item
names is ignored. A parameterised test (`name[1]`) is every case with that base name, and the item is green only when all of them are."""

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from ogy.verdict import UnusableError

if TYPE_CHECKING:
    from collections.abc import Iterable

__all__ = ["Case", "Outcome", "Report", "ReportError", "outcome", "parse"]

_PARAMETERS = re.compile(r"\[.*\]$", re.DOTALL)
_XFAIL = "xfail"  # an expected failure is `<skipped type="pytest.xfail">`: not a skip, so it needs no reason, and it proves nothing


class ReportError(UnusableError):
    """The report is not a JUnit XML file."""


class Outcome(StrEnum):
    GREEN = "green"  # every case the item names passed
    RED = "red"  # one of them failed or errored (a failed setup or teardown is an error)
    SKIPPED = "skipped"  # one was skipped or expected to fail, and none failed: proves nothing, breaks nothing
    MISSING = "missing"  # the report holds no case for it: a partial run


@dataclass(frozen=True)
class Case:
    classname: str
    name: str
    file: str  # the `file` attribute some runners write; empty otherwise
    outcome: Outcome
    reasonless: bool = False  # skipped with neither a message nor a text


@dataclass(frozen=True)
class Report:
    cases: tuple[Case, ...]

    def __len__(self) -> int:
        return len(self.cases)


def _case(element: ET.Element) -> Case:
    result, reasonless = Outcome.GREEN, False
    for child in element:
        if child.tag in ("failure", "error"):
            return Case(element.get("classname", ""), element.get("name", ""), element.get("file", ""), Outcome.RED)
        if child.tag == "skipped":
            reason = (child.get("message") or "").strip() or (child.text or "").strip()
            result = Outcome.SKIPPED
            reasonless = not reason and not (child.get("type") or "").endswith(_XFAIL)
    return Case(element.get("classname", ""), element.get("name", ""), element.get("file", ""), result, reasonless)


def parse(text: str) -> Report:
    """The cases of a JUnit XML report (`testsuites` or one `testsuite`). Raises ReportError for text that is not XML or holds no case."""
    try:
        root = ET.fromstring(text)  # noqa: S314 -- see the import
    except ET.ParseError as error:
        msg = f"the report is not XML: {error}"
        raise ReportError(msg) from error
    if root.tag not in ("testsuites", "testsuite"):
        msg = f"the report is not JUnit XML: its root is <{root.tag}>, not <testsuites> or <testsuite>"
        raise ReportError(msg)
    cases = tuple(_case(element) for element in root.iter("testcase"))
    if not cases:
        msg = "the report holds no test case: nothing ran, so nothing is proved"
        raise ReportError(msg)
    return Report(cases)


def _candidates(item: str) -> tuple[set[str], set[str], str]:
    """The `classname` spellings, the `name` spellings and the path of the test a proof item names. A Python test is
    `classname="tests.test_a.TestK"`, `name="test_in"`; a TypeScript one `classname="src/a.test.ts"`, `name="suite > test"`."""
    path, _, rest = item.partition("::")
    parts = rest.split("::") if rest else []
    stem = path.rsplit(".", 1)[0] if "." in path.rsplit("/", 1)[-1] else path
    dotted = stem.replace("/", ".")
    classes = ".".join(parts[:-1])
    classnames = {path, stem, dotted + (f".{classes}" if classes else "")}
    names = {parts[-1], "::".join(parts)} if parts else set()
    return classnames, names, path


def matching(item: str, cases: Iterable[Case]) -> list[Case]:
    """The cases that carry the test a proof item names: its path (as the `file`, or in the `classname`) and its name, parameters aside."""
    classnames, names, path = _candidates(item)
    return [
        case
        for case in cases
        if (case.name in names or _PARAMETERS.sub("", case.name) in names) and (case.file == path or case.classname in classnames)
    ]


def outcome(item: str, report: Report) -> tuple[Outcome, list[Case]]:
    """What the report says of one proof item, and the cases it found: red beats skipped beats green; no case is `missing`."""
    found = matching(item, report.cases)
    kinds = {case.outcome for case in found}
    for rank in (Outcome.RED, Outcome.SKIPPED):
        if rank in kinds:
            return rank, found
    return (Outcome.GREEN if found else Outcome.MISSING), found
