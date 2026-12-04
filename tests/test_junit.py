"""A JUnit XML report read for what each test did: any runner's spelling, a proof item looked up in it (`ogy.junit`)."""

import pytest

from ogy import junit
from ogy.junit import Outcome
from ogy.verdict import UnusableError

PYTEST = """<?xml version="1.0" encoding="utf-8"?><testsuites><testsuite name="pytest">
<testcase classname="tests.test_a.TestK" name="test_in" />
<testcase classname="tests.test_a" name="test_p[1]" />
<testcase classname="tests.test_a" name="test_p[2]"><failure message="assert 2 == 1">trace</failure></testcase>
<testcase classname="tests.test_a" name="test_s"><skipped type="pytest.skip" message="r">tests/test_a.py:6: r</skipped></testcase>
<testcase classname="tests.test_a" name="test_s2"><skipped type="pytest.skip" message="" /></testcase>
<testcase classname="tests.test_a" name="test_e"><error message="failed on setup">trace</error></testcase>
<testcase classname="tests.test_a" name="test_x"><skipped type="pytest.xfail" message="" /></testcase>
</testsuite></testsuites>"""
VITEST = """<testsuites><testsuite name="bands">
<testcase classname="src/engine/bands.test.ts" name="bands &gt; zoom &gt; picks a band" />
<testcase classname="src/engine/bands.test.ts" name="bands &gt; zoom &gt; breaks"><failure message="x" /></testcase>
</testsuite></testsuites>"""
NEXTEST = """<testsuites><testsuite name="my-crate">
<testcase name="tests::it_works" classname="my-crate" file="src/lib.rs" />
</testsuite></testsuites>"""


@pytest.mark.parametrize(
    ("xml", "item", "expected"),
    [
        (PYTEST, "tests/test_a.py::TestK::test_in", Outcome.GREEN),  # a class: its name is in the classname
        (PYTEST, "tests/test_a.py::test_p", Outcome.RED),  # one parameter failing fails the item
        (PYTEST, "tests/test_a.py::test_s", Outcome.SKIPPED),
        (PYTEST, "tests/test_a.py::test_e", Outcome.RED),  # a failed setup is an error
        (PYTEST, "tests/test_a.py::test_x", Outcome.SKIPPED),  # expected to fail: proves nothing
        (PYTEST, "tests/test_a.py::test_never_ran", Outcome.MISSING),
        (PYTEST, "tests/test_b.py::test_in", Outcome.MISSING),  # the same name in another file is another test
        (VITEST, "src/engine/bands.test.ts::bands > zoom > picks a band", Outcome.GREEN),  # a path as the classname
        (VITEST, "src/engine/bands.test.ts::bands > zoom > breaks", Outcome.RED),
        (NEXTEST, "src/lib.rs::tests::it_works", Outcome.GREEN),  # the `file` attribute, the name with its `::`
    ],
)
def test_a_proof_item_finds_its_test_under_the_runners_spellings(xml: str, item: str, expected: Outcome) -> None:
    assert junit.outcome(item, junit.parse(xml))[0] is expected


def test_only_a_skip_with_no_reason_is_reasonless_and_an_expected_failure_is_not_one() -> None:
    report = junit.parse(PYTEST)
    assert [case.name for case in report.cases if case.reasonless] == ["test_s2"]


@pytest.mark.parametrize(
    "text",
    ["not xml at all", "<html></html>", "<testsuites></testsuites>", '<testsuite name="x"></testsuite>'],
    ids=["text", "root", "empty", "no-case"],
)
def test_text_that_is_not_a_report_with_a_test_is_refused(text: str) -> None:
    with pytest.raises(UnusableError):
        junit.parse(text)
