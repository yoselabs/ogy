"""The `changes` link of a decision: who changed it is derived and shown, what cites it is work, and a put that adds the link is
refused when the linking decision was answered before the answer in force."""

import json
from pathlib import Path

from tests.v1_fixtures import REASON, entry, python, quiet, write

from ogy import cli
from ogy.base import read_ledgers
from ogy.built import read_source
from ogy.changed import work
from ogy.receipts import Status, work_left
from ogy.show import show
from ogy.snapshot import Snapshot, load
from ogy.source import WorktreeSource

OLD, NEW = "2026-11-12T10:05:00+01:00", "2026-11-20T10:05:00+01:00"
A, B, C = "product/app/decision/fee-amount", "product/app/decision/fee-grace", "product/app/decision/fee-notice"
OPTIONS = {"yes": {"label": "Yes", "decided": "Yes"}, "no": {"label": "No", "decided": "No"}}


def w(repo: Path, *argv: str) -> tuple[int, list[str]]:
    return quiet(write(repo, "--rev", ".", *argv))


def decide(repo: Path, address: str, at: str | None = None, **fields: object) -> None:
    record = {
        "address": address,
        "because": [REASON],
        "question": "Is it so?",
        "options": OPTIONS,
        "proposal": {"chose": "yes", "why": "a guess"},
        **fields,
    }
    code, lines = w(repo, "put", json.dumps(record))
    assert code == cli.OK, lines
    if at:
        said = ("--said", "Yes", "--where", "ai:claude/1", "--at", at, "--decided", "It is so")
        code, lines = w(repo, "answer", address, "yes", *said)
        assert code == cli.OK, lines


def read(repo: Path) -> Snapshot:
    return load(WorktreeSource(repo, "docs/kb"), python())


def rows(repo: Path) -> set[tuple[str, Status | str]]:
    source = WorktreeSource(repo, "docs/kb")
    ledger = {item.id: item for ledger in read_ledgers(source)[0].values() for item in ledger.items}
    found = work_left(read(repo), read_source(source)[0], source.repo_file, ledger)
    return {(item.address, item.status) for item in found if item.status in (Status.CHANGED_BY, Status.CITES_CHANGED)}


def test_a_changed_decision_is_shown_changed_by_and_what_cites_it_is_work(repo: Path) -> None:
    decide(repo, A, OLD)
    decide(repo, C, because=[A])
    decide(repo, B, NEW, changes=[A])
    snapshot = read(repo)
    assert show(snapshot, entry(snapshot, A), {}, []).changed_by == (B,)
    assert show(snapshot, entry(snapshot, B), {}, []).changed_by == ()
    assert rows(repo) == {(A, Status.CHANGED_BY), (C, Status.CITES_CHANGED)}


def test_a_proposal_asks_it_again_and_an_answer_after_the_change_ends_the_work(repo: Path) -> None:
    decide(repo, A, OLD)
    decide(repo, C, because=[A])
    decide(repo, B, NEW, changes=[A])
    seen = {"chose": "no", "why": f"{B} changed what it decided"}
    code, lines = w(repo, "put", json.dumps({"address": f"{A}/proposal", **seen}))
    assert code == cli.OK, lines
    assert rows(repo) == {(C, Status.CITES_CHANGED)}  # asked again on its own card; the citing entry still owes a look
    said = ("--said", "No", "--where", "ai:claude/1", "--at", "2099-01-01T10:00:00+01:00", "--decided", "It is not so")
    code, lines = w(repo, "answer", A, "no", *said)
    assert code == cli.OK, lines
    assert rows(repo) == set()


def test_a_put_adding_a_link_to_a_decision_answered_later_is_refused(repo: Path) -> None:
    decide(repo, A, NEW)
    decide(repo, B, OLD)
    code, lines = w(repo, "put", json.dumps({"address": B, "changes": [A]}))
    assert code == cli.REFUSED, lines
    assert any("cannot change what a later answer decided" in line for line in lines)
    snapshot = read(repo)
    assert not snapshot.links.forward(entry(snapshot, B), "changes")


def test_a_linking_decision_with_no_answer_passes_and_the_link_is_not_checked_again(repo: Path) -> None:
    decide(repo, A, NEW)
    decide(repo, B)  # unanswered
    assert w(repo, "put", json.dumps({"address": B, "changes": [A]}))[0] == cli.OK
    said = ("--said", "Yes", "--where", "ai:claude/1", "--at", OLD, "--decided", "It is so")
    assert w(repo, "answer", B, "yes", *said)[0] == cli.OK  # answered before A: the link stands, nothing re-checks it
    code, lines = w(repo, "put", json.dumps({"address": B, "context": "Still so."}))
    assert code == cli.OK, lines


def test_the_base_of_this_repository_has_no_changed_decision() -> None:
    root = Path(__file__).parent.parent
    assert work(load(WorktreeSource(root, "docs/kb"), python())) == []
