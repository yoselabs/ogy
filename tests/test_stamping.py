"""A test report writes the built lines (decisions software/ontology/decision/built-line-writer, answered pairs-or-statement, and
stamping-across-languages, answered junit-report): `ogy stamp --report`. An entry whose every proof passed gets its line; a failed
proof deletes it; a skipped or missing one leaves it; a changed entry is written only when its own test or place moved with it;
a report that names no proof, or a skip with no reason, writes nothing. Reports here are written by hand, so no runner is needed."""

import json
from typing import TYPE_CHECKING

from tests.conftest import CODE, SOURCE, commit
from tests.test_writes import w

from ogy import built, cli, ops
from ogy.target import Target

if TYPE_CHECKING:
    from pathlib import Path

    import pytest

    from ogy.model import Address

pytest_plugins = ["pytester"]

FILE = "tests/test_rules.py"
HELD, BROKEN, SKIPPED, HALF, MAYBE = (f"product/app/rule/{name}" for name in ("held", "broken", "skipped", "half", "maybe"))
TESTS = "def test_holds():\n    assert True\n\n\ndef test_breaks():\n    assert False\n\n\ndef test_later():\n    pass\n"
CASES = {
    "holds": '<testcase classname="tests.test_rules" name="test_holds" />',
    "breaks": '<testcase classname="tests.test_rules" name="test_breaks"><failure message="assert False" /></testcase>',
    "later": '<testcase classname="tests.test_rules" name="test_later"><skipped type="pytest.skip" message="not yet" /></testcase>',
    "half": '<testcase classname="tests.test_rules" name="test_half[1]" /><testcase classname="tests.test_rules" name="test_half[2]">'
    '<failure message="x" /></testcase>',
    "maybe": '<testcase classname="tests.test_rules" name="test_maybe[1]" /><testcase classname="tests.test_rules" name="test_maybe[2]">'
    '<skipped type="pytest.skip" message="later" /></testcase>',
    "bare": '<testcase classname="tests.test_rules" name="test_later"><skipped type="pytest.skip" message="" /></testcase>',
}


def _report(*names: str) -> str:
    return f'<?xml version="1.0"?><testsuites><testsuite name="pytest">{"".join(CASES[name] for name in names)}</testsuite></testsuites>'


def _stamp(repo: Path, report: str, *flags: str) -> tuple[int, list[str]]:
    (repo / ".report.xml").write_text(report)
    return w(repo, "stamp", "--report", ".report.xml", *flags)


def _rules(repo: Path) -> None:
    (repo / "tests").mkdir()
    (repo / FILE).write_text(TESTS + "\n\ndef test_half(): ...\n\n\ndef test_maybe(): ...\n")
    rules = [
        {"address": HELD, "says": "It holds.", "src": [SOURCE], "proof": [f"{FILE}::test_holds"]},
        {"address": BROKEN, "says": "It breaks.", "src": [SOURCE], "proof": [f"{FILE}::test_holds", f"{FILE}::test_breaks"]},
        {"address": SKIPPED, "says": "It waits.", "src": [SOURCE], "proof": [f"{FILE}::test_later"]},
        {"address": HALF, "says": "It holds once.", "src": [SOURCE], "proof": [f"{FILE}::test_half"]},
        {"address": MAYBE, "says": "It may hold.", "src": [SOURCE], "proof": [f"{FILE}::test_maybe"]},
    ]
    code, lines = w(repo, "put", json.dumps(rules))
    assert code == cli.OK, lines


def _record(repo: Path) -> dict[str, built.Line]:
    return built.read_all(repo / "docs/kb")


def _unbuilt(repo: Path) -> set[str]:
    return {item.address for item in ops.run_work(Target(repo), "product").value if str(item.status) == "unbuilt"}


def _changed(repo: Path) -> set[str]:
    return {item.address for item in ops.run_work(Target(repo), "product").value if str(item.status) == "changed"}


def test_a_report_writes_a_line_only_for_an_entry_whose_proofs_all_passed(repo: Path) -> None:
    _rules(repo)
    assert {HELD, BROKEN, SKIPPED} <= _unbuilt(repo)
    code, lines = _stamp(repo, _report("holds", "breaks", "later", "half", "maybe"))
    assert code == cli.OK, lines
    record = _record(repo)
    assert set(record) == {HELD}  # one failing proof, a skipped one, one parameter failing or skipped: unbuilt
    _, snapshot = Target(repo).read()
    address = next(a for a in snapshot.entries if str(a) == HELD)
    assert record[HELD].how == built.RUN and not built.moved(record[HELD], snapshot.parts(address))
    assert SOURCE in record[HELD].sourced  # the src receipts, so a changed symbol is work again
    assert HELD not in _unbuilt(repo)
    assert {BROKEN, SKIPPED, HALF, MAYBE} <= _unbuilt(repo)


def test_a_partial_report_keeps_the_lines_and_a_failed_proof_deletes_its_line(repo: Path) -> None:
    _rules(repo)
    _stamp(repo, _report("holds"))
    assert set(_record(repo)) == {HELD}
    _stamp(repo, _report("later"))  # test_holds is not in this report: HELD keeps its line
    assert set(_record(repo)) == {HELD}
    code, lines = _stamp(
        repo, _report("holds", "breaks").replace('name="test_holds" />', 'name="test_holds"><failure message="x" /></testcase>')
    )
    assert code == cli.FINDINGS, lines  # a red proof is reported as findings
    assert _record(repo) == {}  # a red test never leaves its entry built
    assert HELD in _unbuilt(repo)


def test_a_report_naming_no_proof_is_refused_and_writes_nothing(repo: Path) -> None:
    _rules(repo)
    other = '<testsuites><testsuite><testcase classname="tests.test_other" name="test_holds" /></testsuite></testsuites>'
    code, lines = _stamp(repo, other)
    assert code == cli.REFUSED and "names no test that a proof item names" in "\n".join(lines)
    assert _record(repo) == {}


def test_a_skip_with_no_reason_refuses_the_whole_report(repo: Path) -> None:
    _rules(repo)
    code, lines = _stamp(repo, _report("holds", "bare"))
    assert code == cli.REFUSED and f"{FILE}::test_later is skipped with no reason" in "\n".join(lines)
    assert _record(repo) == {}  # the green entry is not written either: nothing is


def test_text_that_is_not_a_report_and_a_file_outside_the_repository_are_usage_errors(
    repo: Path, tmp_path_factory: pytest.TempPathFactory
) -> None:
    _rules(repo)
    assert _stamp(repo, "not xml")[0] == cli.USAGE
    outside = tmp_path_factory.mktemp("outside") / "r.xml"
    outside.write_text(_report("holds"))
    assert w(repo, "stamp", "--report", str(outside))[0] == cli.USAGE
    assert w(repo, "stamp")[0] == cli.USAGE  # neither a report nor an address
    assert _record(repo) == {}


def _edit_says(repo: Path, address: str, says: str) -> None:
    code, lines = w(repo, "put", json.dumps({"address": address, "says": says, "seen": _seen(repo, address)}))
    assert code == cli.OK, lines


def _seen(repo: Path, address: str) -> str:
    from tests.conftest import seen  # noqa: PLC0415

    return seen(repo, address)


def test_a_changed_entry_is_written_only_when_its_own_test_moved_with_it(repo: Path) -> None:
    _rules(repo)
    _stamp(repo, _report("holds"))
    first = _record(repo)[HELD]
    _edit_says(repo, HELD, "It holds, and says so.")
    assert HELD in _changed(repo)
    code, lines = _stamp(repo, _report("holds"))  # a green rerun clears nothing: neither the entry's test nor its code moved
    text = "\n".join(lines)
    assert code == cli.OK and f"changed, no test moved with it: {HELD}" in text, lines
    assert _record(repo)[HELD] == first and HELD in _changed(repo)
    (repo / FILE).write_text((repo / FILE).read_text().replace("def test_holds():\n    assert True", "def test_holds():\n    assert 1"))
    code, lines = _stamp(repo, _report("holds"))  # the test was edited under the same id: the entry and its witness moved together
    assert code == cli.OK and HELD not in _changed(repo), lines
    assert _record(repo)[HELD].proofs != first.proofs


def test_a_code_receipt_that_moved_alone_is_not_written(repo: Path) -> None:
    _rules(repo)
    _stamp(repo, _report("holds"))
    old = _record(repo)[HELD].sourced
    (repo / "app.py").write_text(CODE.replace("True", "False"))  # the symbol the entry cites moved, the entry did not
    _stamp(repo, _report("holds"))
    assert _record(repo)[HELD].sourced == old  # a green run never takes the new receipt: that is `code changed` work, cleared by hand
    assert built.sourced_changes(_record(repo), {HELD: {SOURCE: "other"}}) == {HELD: [SOURCE]}


def test_a_statement_clears_a_change_and_is_listed_to_the_owner(repo: Path) -> None:
    _rules(repo)
    _stamp(repo, _report("holds"))
    _edit_says(repo, HELD, "It holds, and says so.")
    _, lines = _stamp(repo, _report("holds"))
    hash_ = next(line for line in lines if line.startswith("changed")).split("--seen ")[1].split(" ")[0]
    sure = ("--seen", hash_, "--where", "ai:claude/1")
    assert w(repo, "stamp", HELD, *sure, "--did", "reworded")[0] == cli.REFUSED  # a proved entry's change is `nothing`, or its test moves
    assert w(repo, "stamp", HELD, "--seen", "0" * 12, "--where", "ai:claude/1", "--nothing", "wording only")[0] == cli.REFUSED  # stale hash
    code, lines = w(repo, "stamp", HELD, *sure, "--nothing", "wording only; no behaviour moved")
    assert code == cli.OK, lines
    line = _record(repo)[HELD]
    assert line.how == built.STATED and line.stated["flag"] == "nothing" and line.stated["said"] == "wording only; no behaviour moved"
    assert HELD not in _changed(repo)
    code, listed = cli.run(["--repo", str(repo), "dropped"])
    assert any(HELD in text and "wording only" in text and "no checked fact" in text for text in listed), listed
    _stamp(repo, _report("holds"))  # a green run that finds nothing moved leaves the statement as it was
    assert _record(repo)[HELD].how == built.STATED


def test_a_statement_never_clears_an_unbuilt_entry_a_recheck_or_a_change_that_is_not_there(repo: Path) -> None:
    _rules(repo)
    sure = ("--seen", "0" * 12, "--where", "ai:claude/1", "--nothing", "x")
    code, lines = w(repo, "stamp", BROKEN, *sure)
    assert code == cli.REFUSED and "unbuilt" in "\n".join(lines)
    _stamp(repo, _report("holds"))
    _, snapshot = Target(repo).read()
    hash_ = snapshot.build_hash(next(a for a in snapshot.entries if str(a) == HELD))
    code, lines = w(repo, "stamp", HELD, "--seen", hash_, "--where", "ai:claude/1", "--nothing", "x")
    assert code == cli.REFUSED and "no change of its own" in "\n".join(lines)  # nothing moved: nothing to state
    assert w(repo, "stamp", "product/app/rule/nope", *sure)[0] == cli.NOT_FOUND


def test_a_recheck_waits_for_the_entry_it_reads_and_clears_in_the_run_that_clears_it(repo: Path) -> None:
    _rules(repo)
    fee, rule = "product/app/quantity/fee", "product/app/rule/fee-is-two"
    constrains = {"address": rule, "says": "The fee is two.", "constrains": [fee], "src": [SOURCE], "proof": [f"{FILE}::test_holds"]}
    code, lines = w(repo, "put", json.dumps([{"address": fee, "proof": [SOURCE], "seen": _seen(repo, fee)}, constrains]))
    assert code == cli.OK, lines
    _stamp(repo, _report("holds"))
    assert {fee, rule} <= set(_record(repo))  # the quantity is witnessed by its place, the rule by its test
    code, lines = w(repo, "put", json.dumps({"address": fee, "is": 3, "seen": _seen(repo, fee)}))
    assert code == cli.OK, lines
    before = _record(repo)[rule]
    _, lines = _stamp(repo, _report("holds"))
    assert f"changed, no test moved with it: {fee}" in "\n".join(lines) and f"recheck waits for {fee}: {rule}" in "\n".join(lines)
    assert _record(repo)[rule] == before  # the origin is not cleared, so the recheck is not
    (repo / "app.py").write_text(CODE.replace("True", "False"))  # the place moved with the quantity
    _, lines = _stamp(repo, _report("holds"))
    assert fee in _record(repo) and not built.moved(_record(repo)[rule], Target(repo).read()[1].parts(_address(repo, rule))), lines
    assert fee not in _changed(repo) and rule not in _changed(repo)


def _address(repo: Path, text: str) -> Address:
    _, snapshot = Target(repo).read()
    return next(a for a in snapshot.entries if str(a) == text)


def test_a_real_pytest_report_stamps_the_same_way(pytester: pytest.Pytester, repo: Path) -> None:
    """The report any runner writes, here pytest's own `--junitxml`: the stamping logic reads XML and imports no test framework."""
    _rules(repo)
    commit(repo, "rules")
    report = repo / "real.xml"
    pytester.runpytest_inprocess(
        str(repo / "tests"), f"--rootdir={repo}", "--import-mode=importlib", "-p", "no:cacheprovider", f"--junitxml={report}"
    )
    code, lines = w(repo, "stamp", "--report", "real.xml")
    assert code == cli.OK and HELD in _record(repo), lines  # test_breaks fails: its entry is not built
    assert BROKEN in _unbuilt(repo)


def test_a_moved_code_receipt_is_written_with_the_entry_and_its_test_moving_together(repo: Path) -> None:
    _rules(repo)
    _stamp(repo, _report("holds"))
    old = _record(repo)[HELD].sourced
    (repo / "app.py").write_text(CODE.replace("True", "False"))
    _edit_says(repo, HELD, "It holds, and lends.")
    (repo / FILE).write_text((repo / FILE).read_text().replace("def test_holds():\n    assert True", "def test_holds():\n    assert 1"))
    _stamp(repo, _report("holds"))
    assert _record(repo)[HELD].sourced != old and HELD not in _changed(repo)
