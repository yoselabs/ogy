"""A new decision names its reasons (rule software/ontology/rule/decision-names-its-reasons, decision
software/ontology/decision/decision-names-its-reasons, answered required-new): `ogy put` refuses a decision with no `because`,
accepts one that names several reasons, and a decision the base already holds without one is `ogy work` until a reason is linked."""

import json
lazy from pathlib import Path

import pytest
from tests.test_writes import w
from tests.v1_fixtures import REASON

from ogy import cli, ops, tracker
from ogy.brief import _why
from ogy.optionput import reasons_owed
from ogy.target import Target

NEW = "product/app/decision/new"
OLD = "product/app/decision/old"
PAIN = "product/app/pain/hoarding"
OTHER = "product/app/decision/other"


def decision(address: str, **fields: object) -> dict[str, object]:
    return {"address": address, "question": "Why lend tools?", **fields}


def owed(repo: Path) -> set[str]:
    return {item.address for item in ops.run_work(Target(repo), "product").value if str(item.status) == "no-reason"}


def test_a_put_refuses_a_new_decision_with_no_because_and_writes_nothing(repo: Path) -> None:
    code, lines = w(repo, "put", json.dumps([decision(NEW)]))
    assert code == cli.REFUSED, lines
    assert "a decision names its reasons" in lines[0] and "`because`" in lines[0], lines
    assert not (repo / "docs/kb/product/app/decision/new.yml").exists()


@pytest.mark.parametrize("reasons", [[PAIN], [PAIN, OTHER]])
def test_a_put_accepts_a_decision_naming_one_or_several_reasons(repo: Path, reasons: list[str]) -> None:
    records = [
        {"address": PAIN, "says": "Neighbours each buy a drill."},
        decision(OTHER, because=[PAIN]),
        decision(NEW, because=reasons),
    ]
    code, lines = w(repo, "put", json.dumps(records))
    assert code == cli.OK, lines
    assert NEW not in owed(repo)


def test_a_decision_the_base_holds_without_a_reason_is_work_until_one_is_linked(repo: Path) -> None:
    (repo / "docs/kb/product/app/decision").mkdir(parents=True, exist_ok=True)
    (repo / "docs/kb/product/app/decision/old.yml").write_text("question: Why lend tools?\n")  # the backlog
    assert w(repo, "check")[0] == cli.OK
    assert OLD in owed(repo)
    row = next(item for item in ops.run_work(Target(repo), "product").value if item.address == OLD and str(item.status) == "no-reason")
    assert "`because`" in row.note, row.note  # what clears it
    code, lines = w(repo, "put", json.dumps([{"address": PAIN, "says": "Neighbours each buy a drill."}, decision(OLD, because=[PAIN])]))
    assert code == cli.OK, lines
    assert OLD not in owed(repo)


def test_the_task_why_and_the_work_row_name_the_same_gap(repo: Path) -> None:
    (repo / "docs/kb/product/app/decision").mkdir(parents=True, exist_ok=True)
    (repo / "docs/kb/product/app/decision/old.yml").write_text("question: Why lend tools?\n")
    _, snapshot = Target(repo).read()
    work = [row for row in ops.run_work(Target(repo)).value if row.address == OLD]
    text = {item.key: item.body for item in tracker.items(snapshot, work, {})}[OLD]
    assert f"no reason recorded: {OLD} has no" in text and "`because`" in text, text  # the task's Why
    assert "a decision names its reasons: link one or more principles, decisions or pains in `because`" in text, text  # the row


def test_a_put_on_a_decision_the_base_holds_without_a_reason_is_not_refused(repo: Path) -> None:
    """Only a new write is refused: an edit to a backlog decision leaves it work, as it was."""
    (repo / "docs/kb/product/app/decision").mkdir(parents=True, exist_ok=True)
    (repo / "docs/kb/product/app/decision/old.yml").write_text("question: Why lend tools?\n")
    code, lines = w(repo, "put", json.dumps([decision(OLD, question="Why do we lend tools?")]))
    assert code == cli.OK, lines
    assert OLD in owed(repo)


def test_the_gap_line_and_the_no_reason_row_agree_over_the_real_knowledge_base() -> None:
    """One predicate: every decision whose task text prints the gap line has a `no-reason` row, and the other way round."""
    target = Target(Path(__file__).parent.parent)
    snapshot = target.read()[1]
    rows = {item.address for item in ops.run_work(target).value if str(item.status) == "no-reason" and "/decision/" in item.address}
    gapped = {
        str(entry)
        for entry in snapshot.entries
        if entry.kind == "decision" and any("no reason recorded" in row[3] for row in _why(snapshot, entry))
    }
    assert gapped == rows and gapped <= {str(a) for a in snapshot.entries}  # whatever the backlog's size


def _reasoned(repo: Path, **because: list[str]) -> Path:
    """Decisions written to disk as a backlog holds them: name -> its `because`."""
    folder = repo / "docs/kb/product/app/decision"
    folder.mkdir(parents=True, exist_ok=True)
    for name, reasons in because.items():
        text = f"question: Why {name}?\n" + (f"because: [{', '.join(reasons)}]\n" if reasons else "")
        (folder / f"{name}.yml").write_text(text)
    return repo


def _gapped(repo: Path) -> set[str]:
    snapshot = Target(repo).read()[1]
    return {
        str(at) for at in snapshot.entries if at.kind == "decision" and any("no reason recorded" in row[3] for row in _why(snapshot, at))
    }


@pytest.mark.parametrize(
    ("cites", "owed"),
    [
        ({"a": ["product/app/decision/a"]}, {"a"}),  # itself
        ({"a": ["product/app/decision/b"], "b": ["product/app/decision/a"]}, {"a", "b"}),  # only each other
        ({"a": ["product/app/decision/b", REASON], "b": ["product/app/decision/a"]}, set()),  # one has a reason behind the cycle
        ({"a": ["product/app/decision/b"], "b": []}, {"b"}),  # a backlog decision is a reason, even one that owes its own
        ({"a": ["product/app/decision/a", REASON]}, set()),  # itself and a principle
        (
            {"a": ["product/app/decision/b"], "b": ["product/app/decision/a", "product/app/decision/c"], "c": []},
            {"c"},
        ),  # a chain behind a cycle
        ({"a": ["product/app/decision/b"], "b": ["product/app/decision/a", "product/app/decision/c"], "c": [REASON]}, set()),
    ],
)
def test_a_decision_is_never_its_own_reason_and_the_row_and_the_gap_line_agree(
    repo: Path, cites: dict[str, list[str]], owed: set[str]
) -> None:
    _reasoned(repo, **cites)
    rows = {item.address for item in ops.run_work(Target(repo)).value if str(item.status) == "no-reason"}
    expected = {f"product/app/decision/{name}" for name in owed}
    assert rows == expected and _gapped(repo) == expected, (rows, _gapped(repo))


def test_a_put_refuses_a_decision_that_cites_itself_or_only_a_cycle(repo: Path) -> None:
    code, lines = w(repo, "put", json.dumps([decision(NEW, because=[NEW])]))
    assert code == cli.REFUSED and "a decision names its reasons" in lines[0], lines
    both = [decision(NEW, because=[OTHER]), decision(OTHER, because=[NEW])]
    code, lines = w(repo, "put", json.dumps(both))
    assert code == cli.REFUSED and f"{NEW}: a decision names its reasons" in "\n".join(lines), lines
    assert f"{OTHER}: a decision names its reasons" in "\n".join(lines), lines
    assert w(repo, "put", json.dumps([decision(NEW, because=[OTHER, REASON]), decision(OTHER, because=[NEW])]))[0] == cli.OK


def _answered_setting(repo: Path, name: str, because: list[str], sets: str, asks: str = "Why lend tools?") -> None:
    """A decision on disk whose option `go` sets `sets` (an existing decision), answered."""
    option = {"go": {"label": "Go", "decided": "Go on.", "sets": {sets: {"question": asks}}}}
    text = f"question: Go on {name}?\noptions: {json.dumps(option)}\nproposal: {{chose: go, why: w}}\n"
    text += f"because: [{', '.join(because)}]\n" if because else ""
    (repo / f"docs/kb/product/app/decision/{name}.yml").write_text(text)
    code, lines = w(repo, "answer", f"product/app/decision/{name}", "go", "--said", "Yes", "--where", "ai:claude/1", "--decided", "Go on.")
    assert code == cli.OK, lines


def test_an_answer_that_sets_a_decision_is_its_reason_only_with_a_reason_outside_the_cycle(repo: Path) -> None:
    _reasoned(repo, old=[])
    _answered_setting(repo, "q", [OLD], OLD)  # q cites old and only sets it: a pure cycle
    assert owed(repo) >= {OLD, "product/app/decision/q"} and OLD in _gapped(repo)
    _answered_setting(repo, "q", [OLD, REASON], OLD)  # a principle behind q stands for both
    assert OLD not in owed(repo) and OLD not in _gapped(repo) and "product/app/decision/q" not in owed(repo)


def test_a_decision_whose_own_answer_sets_it_still_owes_a_reason(repo: Path) -> None:
    _reasoned(repo, old=[])
    _answered_setting(repo, "old", [], OLD, "Go on old?")
    assert OLD in owed(repo) and OLD in _gapped(repo)


def test_a_put_names_a_missing_or_wrong_kind_reason_before_the_reason_it_leaves_owed(repo: Path) -> None:
    code, lines = w(repo, "put", json.dumps([decision(NEW, because=["product/app/decision/typo"])]))
    assert code == cli.REFUSED and "dangling-link" in lines[0] and "names its reasons" in "\n".join(lines[1:]), (
        lines
    )  # broken first, owed too
    code, lines = w(
        repo, "put", json.dumps([{"address": "product/app/goal/g", "says": "Lend."}, decision(NEW, because=["product/app/goal/g"])])
    )
    assert code == cli.REFUSED and "names its reasons" not in lines[0] and "names its reasons" in "\n".join(lines), lines


def test_a_decision_an_answer_creates_has_the_answer_as_its_reason(repo: Path) -> None:
    deciding = "product/app/decision/deciding"
    made = {"question": "What follows?"}
    options = {
        "go": {"label": "Go", "decided": "Go on.", "sets": {NEW: made}},
        "stop": {"label": "Stop", "decided": "Stop.", "sets": {NEW: None}},
    }
    record = decision(deciding, because=[REASON], question="Go on?", options=options, proposal={"chose": "stop", "why": "w"})
    code, lines = w(repo, "put", json.dumps([record]))
    assert code == cli.OK, lines  # an option that sets a decision needs no [unknown] it could never satisfy
    assert reasons_owed(Target(repo).read()[1]) == []  # nor is one written before this rule owed a reason outside its option
    code, lines = w(repo, "answer", deciding, "go", "--said", "Yes", "--where", "ai:claude/1", "--decided", "Go on.")
    assert code == cli.OK, lines
    assert "because" not in (repo / "docs/kb/product/app/decision/new.yml").read_text()  # the answer that set it is its reason, said once
    assert NEW not in owed(repo) and NEW not in _gapped(repo)
    assert w(repo, "check")[0] == cli.OK


HEARD = {"chose": "yes", "why": "w", "heard": "People want to borrow tools"}


def heard_card(address: str, sets: str, **fields: object) -> dict[str, object]:
    """A decision that heard a sentence, with two options: the one that sets `sets` and the one that does not."""
    given = {"says": "Members borrow tools.", **({"because": ["unknown"]} if "/goal/" in sets else {})}
    options = {
        "yes": {"label": "Yes", "decided": "Borrowing is wanted.", "sets": {sets: given}},
        "no": {"label": "No", "decided": "Borrowing is not wanted.", "sets": {sets: None}},
    }
    return decision(address, options=options, proposal=HEARD, **fields)


def test_a_decision_that_heard_a_sentence_and_sets_a_goal_may_carry_because_unknown(repo: Path) -> None:
    """Decision software/ontology/decision/starter-card-reason (rule software/ontology/rule/starter-card-reason): the reason waits
    on the side line and stops nothing."""
    goal = "product/app/goal/borrow"
    records = [heard_card(NEW, goal, because=["unknown"]), {"address": goal, "says": "Members borrow tools.", "because": ["unknown"]}]
    code, lines = w(repo, "put", json.dumps(records))
    assert code == cli.OK, lines
    assert NEW not in owed(repo)
    assert w(repo, "check")[0] == cli.OK


@pytest.mark.parametrize("sets", ["product/app/pain/hoarding", "product/app/entity/drill"])
def test_because_unknown_is_refused_unless_the_card_heard_and_sets_a_pain_or_goal(repo: Path, sets: str) -> None:
    """Rule software/ontology/rule/starter-card-reason: the sentence stays in `heard`; an unheard card cannot carry the marker."""
    unheard = decision(NEW, because=["unknown"], options=heard_card(NEW, sets)["options"], proposal={"chose": "yes", "why": "w"})
    code, lines = w(repo, "put", json.dumps([unheard]))
    assert code == cli.REFUSED and "a decision names its reasons" in lines[0], lines
    if sets.endswith("drill"):  # heard, but the options set neither a pain nor a goal
        code, lines = w(repo, "put", json.dumps([heard_card(NEW, sets, because=["unknown"])]))
        assert code == cli.REFUSED and "a decision names its reasons" in lines[0], lines


def test_a_decision_that_heard_with_no_because_is_refused_naming_because_unknown(repo: Path) -> None:
    """Rule software/ontology/rule/starter-card-reason: the sentence is never the reason; the refusal names `because: [unknown]`."""
    code, lines = w(repo, "put", json.dumps([heard_card(NEW, "product/app/goal/borrow")]))
    assert code == cli.REFUSED and "`because: [unknown]`" in "\n".join(lines), lines
