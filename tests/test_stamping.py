"""A test report writes the built lines (decisions software/ontology/decision/built-line-writer, answered pairs-or-statement, and
stamping-across-languages, answered junit-report): `ogy stamp --report`. An entry whose every proof passed gets its line; a failed
proof deletes it; a skipped or missing one leaves it; a changed entry is written only when its own test or place moved with it;
a report that names no proof, or a skip with no reason, writes nothing. Reports here are written by hand, so no runner is needed."""

import json
from typing import TYPE_CHECKING

from tests.conftest import CODE, SOURCE, commit
from tests.test_writes import w

from ogy import built, cli, ops
from ogy.marks import waits_for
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


def test_a_proof_that_names_no_test_is_a_finding(repo: Path) -> None:
    _rules(repo)
    gone = {"address": HELD, "proof": ["tests/test_rules.py::test_vanished", "tests/test_none.py::test_holds"]}
    code, lines = w(repo, "put", json.dumps([gone]))
    assert code == cli.REFUSED, lines
    text = "\n".join(lines)
    assert "names no test: tests/test_rules.py defines no test_vanished" in text
    assert "names no test: tests/test_none.py is not in the repository" in text


MEMBER, ASK = "product/app/actor/member", "product/app/workflow/borrow/step/ask"
GO = f"{ASK}/choice/go"  # a row of the step: it reads the step, and the member through its effect


def _baselined(repo: Path) -> None:
    """The rules built, and the carried entries given their baseline lines: the member (an actor) and the step that reads it."""
    _rules(repo)
    assert w(repo, "migrate")[0] == cli.OK
    commit(repo, "baseline")
    _stamp(repo, _report("holds"))


def _change_member(repo: Path) -> str:
    """The member's own words change: it is `changed`, and the step that reads it moved in its input. Returns the hash to `--seen`."""
    code, lines = w(repo, "put", json.dumps({"address": MEMBER, "says": "Someone.", "seen": _seen(repo, MEMBER)}))
    assert code == cli.OK, lines
    _, snapshot = Target(repo).read()
    return snapshot.build_hash(_address(repo, MEMBER))


def test_a_reader_waits_for_the_change_it_reaches_through_a_carried_entry(repo: Path) -> None:
    _baselined(repo)
    _change_member(repo)
    _, snapshot = Target(repo).read()
    # the step moved only in its input, and its origin (the member) is pending: whatever reads the step waits for the member too
    reader = _address(repo, GO)
    assert waits_for(snapshot, _record(repo), reader, [f"input.performs {ASK}"]) == MEMBER
    assert waits_for(snapshot, _record(repo), reader, [f"input.performs {MEMBER}"]) == MEMBER
    assert waits_for(snapshot, _record(repo), reader, [f"input.performs {HELD}"]) is None


def test_a_cycle_of_readers_does_not_loop(repo: Path) -> None:
    _baselined(repo)
    _change_member(repo)
    _, snapshot = Target(repo).read()
    assert waits_for(snapshot, _record(repo), _address(repo, GO), [f"input.a {ASK}", f"input.b {ASK}"]) == MEMBER


def test_a_statement_with_did_clears_a_carried_entry_and_its_reader_is_refreshed_in_the_next_run(repo: Path) -> None:
    _baselined(repo)
    hash_ = _change_member(repo)
    _, lines = _stamp(repo, _report("holds"))
    assert f"recheck waits for {MEMBER}: {ASK}" in "\n".join(lines)
    assert w(repo, "stamp", MEMBER, "--seen", hash_, "--where", "ai:claude/1", "--did", "reworded the actor")[0] == cli.OK
    assert _record(repo)[MEMBER].how == built.STATED and _record(repo)[MEMBER].stated["flag"] == "did"
    before = _record(repo)[ASK]
    _, lines = _stamp(repo, _report("holds"))  # the origin is cleared, so the reader is refreshed, and the lines name it
    assert f"wrote: {ASK}" in "\n".join(lines), lines
    assert _record(repo)[ASK] != before and _record(repo)[ASK].how == before.how  # how it came to be is kept
    assert not built.moved(_record(repo)[ASK], Target(repo).read()[1].parts(_address(repo, ASK)))


def test_a_red_run_blocks_the_refresh_of_a_carried_entry(repo: Path) -> None:
    _baselined(repo)
    hash_ = _change_member(repo)
    assert w(repo, "stamp", MEMBER, "--seen", hash_, "--where", "ai:claude/1", "--did", "reworded the actor")[0] == cli.OK
    before = _record(repo)[ASK]
    _stamp(repo, _report("holds", "breaks"))  # a proof failed: no carried entry is rewritten in a run with a red proof
    assert _record(repo)[ASK] == before
    _stamp(repo, _report("holds"))
    assert _record(repo)[ASK] != before


def test_via_is_accepted_when_the_builder_reads_the_entry_and_its_test_moved_and_refused_otherwise(repo: Path) -> None:
    _baselined(repo)
    assert w(repo, "put", json.dumps({"address": GO, "proof": [f"{FILE}::test_holds"], "seen": _seen(repo, GO)}))[0] == cli.OK
    _stamp(repo, _report("holds"))  # the row has its own test now, and a line
    hash_ = _change_member(repo)
    sure = ("--seen", hash_, "--where", "ai:claude/1", "--did", "wired the actor")
    code, lines = w(repo, "stamp", MEMBER, *sure, "--via", HELD)  # a rule that reads nothing of the member is no builder of it
    assert code == cli.REFUSED and "does not read" in "\n".join(lines) and GO in "\n".join(lines), lines
    code, lines = w(repo, "stamp", MEMBER, *sure, "--via", GO)  # it reads the member; its test and place have not moved since its line
    assert code == cli.REFUSED and "have not moved" in "\n".join(lines), lines
    assert w(repo, "stamp", MEMBER, *sure, "--via", MEMBER)[0] == cli.NOT_FOUND  # itself is no other entry
    assert w(repo, "stamp", MEMBER, *sure, "--via", "product/app/rule/nope")[0] == cli.NOT_FOUND
    assert w(repo, "stamp", MEMBER, *sure, "--via", ASK)[0] == cli.REFUSED  # a carried entry has no test or place of its own
    (repo / FILE).write_text((repo / FILE).read_text().replace("def test_holds():\n    assert True", "def test_holds():\n    assert 1"))
    code, lines = w(repo, "stamp", MEMBER, *sure, "--via", GO)
    assert code == cli.OK, lines
    assert _record(repo)[MEMBER].stated["via"] == GO
    assert any(MEMBER in text and f"via {GO}" in text for text in cli.run(["--repo", str(repo), "dropped"])[1])


def test_via_is_refused_on_an_entry_that_has_its_own_witness(repo: Path) -> None:
    _rules(repo)
    _stamp(repo, _report("holds"))
    _edit_says(repo, HELD, "It holds, and says so.")
    code, lines = w(repo, "stamp", HELD, "--seen", _seen(repo, HELD), "--where", "ai:claude/1", "--nothing", "x", "--via", BROKEN)
    assert code == cli.REFUSED and "names the builder of a carried entry" in "\n".join(lines), lines


def test_a_statement_on_an_entry_that_needs_a_proof_and_names_none_is_refused(repo: Path) -> None:
    bare = "product/app/interface/bare"
    code, lines = w(repo, "put", json.dumps({"address": bare, "says": "No test.", "form": "web", "serves": [ASK], "src": [SOURCE]}))
    assert code == cli.OK, lines
    code, lines = w(
        repo, "stamp", bare, "--seen", Target(repo).read()[1].build_hash(_address(repo, bare)), "--where", "ai:claude/1", "--nothing", "x"
    )
    assert code == cli.REFUSED and "needs a proof and names none" in "\n".join(lines), lines


def _statuses(repo: Path, address: str) -> set[str]:
    return {str(item.status) for item in ops.run_work(Target(repo), "product").value if item.address == address}


def test_a_test_that_moved_alone_is_a_recheck_and_a_place_that_moved_alone_is_code_changed_for_hands(repo: Path) -> None:
    """Change-detection-design 3.3 and 3.4: a test moved under the same id is rechecked by running it; code moved under an entry is
    never cleared by a green run (a place is a witness that only hands accept)."""
    _rules(repo)
    fee = "product/app/quantity/fee"
    assert w(repo, "put", json.dumps({"address": fee, "proof": [SOURCE], "seen": _seen(repo, fee)}))[0] == cli.OK
    _stamp(repo, _report("holds"))
    old_fee, old_held = _record(repo)[fee], _record(repo)[HELD]
    (repo / FILE).write_text((repo / FILE).read_text().replace("def test_holds():\n    assert True", "def test_holds():\n    assert 1"))
    assert _statuses(repo, HELD) == {"recheck"} and _statuses(repo, fee) == set()  # the test moved: a recheck, the place did not
    _stamp(repo, _report("holds"))
    assert _statuses(repo, HELD) == set() and _record(repo)[HELD].proofs != old_held.proofs  # a green run clears it
    (repo / "app.py").write_text(CODE.replace("True", "False"))  # the place moved, the entry did not
    assert "recheck" not in _statuses(repo, fee) and "code changed since captured" in _statuses(repo, fee)
    _stamp(repo, _report("holds"))
    assert _record(repo)[fee].proofs == old_fee.proofs  # a green run never takes the place's new receipt
    assert "code changed since captured" in _statuses(repo, fee) and "recheck" not in _statuses(repo, fee)


def test_a_citation_added_after_the_stamp_is_work_until_a_stamp_writes_its_receipt(repo: Path) -> None:
    """The line holds a receipt for every `src` citation: one added later has none, which is work, and a green run writes it."""
    _rules(repo)
    assert _stamp(repo, _report("holds"))[0] == cli.OK
    later = "code:tests/test_rules.py#test_later"
    code, lines = w(repo, "put", json.dumps([{"address": HELD, "src": [SOURCE, later]}]))
    assert code == cli.OK, lines
    rows = [(item.address, str(item.status), item.note) for item in ops.run_work(Target(repo), "product").value]
    assert (HELD, "code changed since captured", later) in rows, rows
    assert _stamp(repo, _report("holds"))[0] == cli.OK
    assert set(_record(repo)[HELD].sourced) == {SOURCE, later}
    assert not [row for row in ops.run_work(Target(repo), "product").value if row.address == HELD and "code changed" in str(row.status)]
