"""`ogy review` keeps its rounds by id; `ogy reply` applies the grammar to the round it answers, keeping a paraphrase, never a quote."""

import asyncio
import datetime as dt
import json
lazy from pathlib import Path

import any_yaml
import pytest
from fastmcp.exceptions import ToolError
from tests.conftest import REASON, line_for, wrote
from tests.test_writes import OPTIONS, put, tree, w

from ogy import built, cli, ops
from ogy import status as status_of
from ogy.mcp_server import build
from ogy.reply import _reasons
from ogy.target import Target
lazy from ogy.status import Agreed

WHO = ("--said", "Agreed to the cards", "--where", "ai:claude/1", "--at", "2026-11-12T10:05:00+01:00")


def r(repo: Path, text: str, *more: str) -> tuple[int, list[str]]:
    """The owner's reply as a grammar line, with the agent's paraphrase."""
    return w(repo, "reply", text, *WHO, *more)


def agreed_in(repo: Path) -> dict[str, Agreed]:
    """The entries a person agreed to, with their stamp."""
    found = status_of.agreed_in(Target(repo).read()[1])
    return {key: value for key, value in found.items() if not key.startswith("constitution/")}  # the principle every test decision cites


def round_of(lines: list[str]) -> str:
    return next(line.removeprefix("round ") for line in lines if line.startswith("round r"))


@pytest.fixture
def asked(repo: Path) -> Path:
    """Two sentences decided by AI (cards 1 and 2) and one unanswered decision (Q1), reviewed."""
    code, lines = put(
        repo,
        "product/app/decision/fee-amount",
        because=[REASON],
        question="How much?",
        options=any_yaml.load(OPTIONS),
        proposal={"chose": "two", "why": "a guess"},
    )
    assert code == cli.OK, lines
    lend = "product/app/decision/lend"  # answered, it sets nothing: a reason an agent may cite (because-as-evidence)
    assert (
        put(
            repo,
            lend,
            because=[REASON],
            question="Lend tools?",
            options={"yes": {"label": "Yes", "decided": "Yes"}},
            proposal={"chose": "yes", "why": "w"},
        )[0]
        == cli.OK
    )
    said = ("--said", "Yes", "--where", "ai:claude/1", "--at", "2026-11-12T09:00:00+01:00", "--decided", "Members borrow tools.")
    assert w(repo, "answer", lend, "yes", *said)[0] == cli.OK
    for ident, says in (("a-cap", "A member can borrow."), ("b-cap", "A member can return.")):
        assert put(repo, f"product/app/capability/{ident}", says=says, because=[lend])[0] == cli.OK
    code, lines = w(repo, "review")
    assert code == cli.OK, lines
    return repo


def status(repo: Path, address: str) -> str:
    return next(line for line in w(repo, "show", address)[1] if line.startswith("status"))


def test_review_numbers_questions_and_cards_and_names_the_round(asked: Path) -> None:
    lines = w(asked, "review")[1]
    text = "\n".join(lines)
    assert "Q1. question  product/app/decision/fee-amount" in text and "A. Two  (recommended)" in text and "B. One" in text
    assert "1. yes  product/app/capability/a-cap" in text and "2. yes  product/app/capability/b-cap" in text
    assert any(line.startswith("round r") for line in lines) and "Reply: yes" in text


def test_reply_agrees_to_every_card_on_the_entry_with_the_paraphrase(asked: Path) -> None:
    code, lines = r(asked, "yes 1 2 3")
    assert code == cli.OK and lines == ["yes 1 2 3: agreed to 4 sentence(s)"], lines
    found = agreed_in(asked)
    assert {"product/app/capability/a-cap", "product/app/capability/b-cap"} <= set(found)
    assert {(item.said, item.where) for item in found.values()} == {("Agreed to the cards", "ai:claude/1")}
    text = (asked / "docs/kb/product/app/capabilities.yml").read_text()
    assert "from:" not in text and "said: Agreed to the cards" in text and "yes" not in text.replace("says", "")
    assert all("decided by you" in status(asked, f"product/app/capability/{k}") for k in ("a-cap", "b-cap"))
    assert w(asked, "check") == (cli.OK, ["ok"])


def test_reply_yes_with_numbers_agrees_to_those_cards(asked: Path) -> None:
    assert r(asked, "yes 2")[0] == cli.OK
    assert set(agreed_in(asked)) == {"product/app/capability/b-cap"}
    assert "nobody agreed" in status(asked, "product/app/capability/a-cap")


def test_reply_changes_a_sentence_and_agrees_to_it(asked: Path) -> None:
    code, lines = r(asked, "1: A member can borrow for 30 days.")
    assert code == cli.OK, lines
    assert "borrow for 30 days." in (asked / "docs/kb/product/app/capabilities.yml").read_text()
    assert "decided by you" in status(asked, "product/app/capability/a-cap")


def test_reply_no_turns_a_sentence_into_a_question(asked: Path) -> None:
    code, lines = w(asked, "reply", "no 1", "--said", "Keep it simpler", "--where", "ai:claude/1")
    assert code == cli.OK and "product/app/decision/reconsider-a-cap" in lines[0], lines
    assert "question waiting" in status(asked, "product/app/capability/a-cap")
    assert "Keep it simpler" in (asked / "docs/kb/product/app/decision/reconsider-a-cap.yml").read_text()
    assert w(asked, "check") == (cli.OK, ["ok"])


def test_reply_chooses_an_option_by_letter_or_key(asked: Path) -> None:
    code, lines = wrote(r(asked, "Q1 b"))  # the proposal ("two") is A, the other option B
    assert code == cli.OK and lines == ["Q1 b: product/app/decision/fee-amount answered: one"], lines
    assert "is: 1" in (asked / "docs/kb/product/app/quantities.yml").read_text()
    assert w(asked, "check") == (cli.OK, ["ok"])


def test_reply_takes_several_items_at_once(asked: Path) -> None:
    code, lines = wrote(r(asked, "yes 1, 2: A member can return a tool., Q1 b, later"))
    assert code == cli.OK and len(lines) == 4, lines
    assert "decided by you" in status(asked, "product/app/capability/a-cap") and "decided by you" in status(
        asked, "product/app/capability/b-cap"
    )


def test_a_card_that_changed_since_it_was_shown_is_refused_and_stays(asked: Path) -> None:
    assert put(asked, "product/app/capability/a-cap", says="A member can borrow twice.")[0] == cli.OK
    before = tree(asked)
    code, lines = r(asked, "yes 1 2")
    assert code == cli.REFUSED and "changed since it was shown" in lines[0], lines
    assert tree(asked) == before  # nothing applied: nothing is written
    assert "nobody agreed" in status(asked, "product/app/capability/a-cap")
    cards = "\n".join(w(asked, "review")[1])
    assert "product/app/capability/a-cap" in cards and "borrow twice" in cards


FEE_QUESTION = "product/app/decision/fee-amount"


def _refused_since_shown(asked: Path, text: str) -> None:
    """The reply to Q1 is refused as changed since shown, writes nothing, and Q1 is asked again with what it says now."""
    before = tree(asked)
    code, lines = r(asked, text)
    assert code == cli.REFUSED and f"{FEE_QUESTION} changed since it was shown" in lines[0], lines
    assert tree(asked) == before
    assert "product/app/quantity/fee" not in agreed_in(asked)


def test_a_question_whose_option_label_changed_since_shown_is_refused(asked: Path) -> None:
    """Rule software/ontology/rule/claim-names-what-was-shown (probe P1): a question card's fingerprint covers each label."""
    assert put(asked, f"{FEE_QUESTION}/option/one", label="One euro, no more", decided="One euro, no more")[0] == cli.OK
    _refused_since_shown(asked, "Q1 b")


def test_a_question_whose_option_sets_changed_since_shown_is_refused(asked: Path) -> None:
    """Probe P2: what an option sets changed after the round; a yes to it would agree to a sentence never shown."""
    option = {"address": f"{FEE_QUESTION}/option/two", "sets": {"product/app/quantity/fee": {"is": 3}}, "decided": "Three"}
    in_force = {"address": "product/app/quantity/fee", "is": 3}  # the proposal is in force while the question waits
    assert w(asked, "put", json.dumps([option, in_force]))[0] == cli.OK
    _refused_since_shown(asked, "Q1 a")
    code, lines = r(asked, "yes all")  # the sentence cards are taken; the question stays
    assert code == cli.OK and f"not done: {FEE_QUESTION} changed since it was shown" in "\n".join(lines), lines
    assert "product/app/quantity/fee" not in agreed_in(asked) and "answers" not in (asked / f"docs/kb/{FEE_QUESTION}.yml").read_text()


def test_a_question_whose_question_changed_since_shown_is_refused(asked: Path) -> None:
    """Probe P3: the question itself changed."""
    options = [{"address": f"{FEE_QUESTION}/option/{key}", "decided": key.capitalize()} for key in ("one", "two")]
    assert (
        w(asked, "put", json.dumps([{"address": FEE_QUESTION, "because": [REASON], "question": "How much per day?"}, *options]))[0]
        == cli.OK
    )
    _refused_since_shown(asked, "Q1 a")


def test_other_items_still_apply_when_one_card_is_stale(asked: Path) -> None:
    assert put(asked, "product/app/capability/a-cap", says="A member can borrow twice.")[0] == cli.OK
    code, lines = r(asked, "yes 1, yes 2")
    assert code == cli.FINDINGS and sum(line.startswith("refused") for line in lines) == 1, lines
    assert "decided by you" in status(asked, "product/app/capability/b-cap")


def test_a_reply_that_applies_nothing_writes_nothing(asked: Path) -> None:
    before = tree(asked)
    for text in ("maybe", "yes 9", "Q2 a", "Q1 z", "9: x", "later"):
        code, lines = r(asked, text)
        assert code == (cli.OK if text == "later" else cli.REFUSED), (text, lines)
        assert tree(asked) == before, text
    assert r(asked, " ")[0] == cli.REFUSED and tree(asked) == before


def test_reply_needs_a_round_and_a_paraphrase(repo: Path) -> None:
    code, lines = r(repo, "yes")
    assert code == cli.NOT_FOUND and "no review round" in lines[0]
    with pytest.raises(SystemExit):
        w(repo, "reply", "yes", "--where", "ai:x")
    assert w(repo, "reply", "yes", "--said", " ", "--where", "ai:x", "--round", "r0")[0] == cli.NOT_FOUND


def test_an_agreement_is_only_a_persons(asked: Path) -> None:
    capability = asked / "docs/kb/product/app/capabilities.yml"
    stamp = "  agreed: {at: '2026-11-12T10:05:00+01:00', where: 'ai:x', from: ai, said: Fine, hash: 000000000000}\n"
    capability.write_text(capability.read_text().replace("  says: A member can borrow.\n", "  says: A member can borrow.\n" + stamp))
    assert any("agreed is {at, where, said, hash" in line for line in w(asked, "check")[1])  # no field says who: only a person agrees


def test_rounds_are_kept_by_id_and_a_reply_names_the_round_it_answers(asked: Path) -> None:
    small = round_of(w(asked, "review")[1])
    wide = round_of(w(asked, "review", "--all")[1])
    assert small != wide
    code, lines = r(asked, "yes 1", "--round", small)  # the owner read the 7 cards; a later look-around did not replace them
    assert code == cli.OK and set(agreed_in(asked)) == {"product/app/capability/a-cap"}, lines
    assert r(asked, "yes 1", "--round", "r000000")[0] == cli.NOT_FOUND
    assert r(asked, "yes 1", "--round", "../../x")[0] == cli.NOT_FOUND


def test_a_reply_without_a_round_takes_the_newest_round(asked: Path) -> None:
    assert put(asked, "product/app/capability/a-cap", says="A member can borrow twice.")[0] == cli.OK
    assert w(asked, "review")[0] == cli.OK  # the first round is now stale for card 1; the newest is not
    code, lines = r(asked, "yes 1")
    assert code == cli.OK and set(agreed_in(asked)) == {"product/app/capability/a-cap"}, lines


def test_a_bare_yes_to_a_round_shown_with_all_is_refused(asked: Path) -> None:
    wide = round_of(w(asked, "review", "--all")[1])
    before = tree(asked)
    code, lines = r(asked, "yes", "--round", wide)
    assert code == cli.REFUSED and "--all" in lines[0] and tree(asked) == before
    assert r(asked, "yes 1 2", "--round", wide)[0] == cli.OK  # naming the cards is fine


def test_over_mcp_the_round_is_required(asked: Path) -> None:
    with pytest.raises(ToolError) as error:
        asyncio.run(build().call_tool("reply", {"repo": str(asked), "rev": ".", "text": "yes", "said": "Fine", "where": "ai:x"}))
    assert "name the round" in str(error.value)
    wide = round_of(w(asked, "review")[1])
    done = asyncio.run(
        build().call_tool("reply", {"repo": str(asked), "rev": ".", "text": "yes 1", "said": "Fine", "where": "ai:x", "round": wide})
    )
    assert (done.structured_content or {}).get("exit_code") == cli.OK


def test_review_help_says_it_saves_a_round(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        cli.parser().parse_args(["review", "--help"])
    assert "SAVES the round" in " ".join(capsys.readouterr().out.split())


@pytest.fixture
def heard(repo: Path) -> Path:
    """One question whose proposal rests on what the owner said, paraphrased."""
    cited = {"chose": "two", "why": "the owner leaned to two", "heard": "Two euros seem plenty"}
    code, lines = put(
        repo, "product/app/decision/fee-amount", because=[REASON], question="How much?", options=any_yaml.load(OPTIONS), proposal=cited
    )
    assert code == cli.OK, lines
    return repo


def test_the_card_of_a_proposal_that_rests_on_the_owner_reads_you_said(heard: Path) -> None:
    text = "\n".join(w(heard, "review")[1])
    assert "You said (paraphrased): Two euros seem plenty. Read as A." in text and "AI guess" not in text


def test_a_reading_of_the_owners_words_needs_its_own_yes(heard: Path) -> None:
    """Decision product/review/decision/a-reading-needs-its-own-yes: a bare yes confirms no reading; `yes Q1` does."""
    shown = w(heard, "review")[1]
    left = "1 reading(s) of your words (Q1), each confirmed only by its own yes (yes Q1) or yes all"
    assert f"It leaves {left}." in shown and "A bare `yes` agrees to nothing here: it is refused." in shown, shown
    before = tree(heard)
    code, lines = r(heard, "yes")
    assert code == cli.REFUSED and "a bare yes agrees to nothing in round" in lines[0] and lines[0].endswith(left), lines
    assert tree(heard) == before
    code, lines = r(heard, "yes Q1")
    assert code == cli.OK and "product/app/decision/fee-amount answered: two" in lines[0], lines
    text = (heard / "docs/kb/product/app/decision/fee-amount.yml").read_text()
    assert "chose: two" in text and "said: Two euros seem plenty" in text and "from:" not in text
    assert "product/app/decision/fee-amount" not in "\n".join(w(heard, "review")[1])  # the question left the queue
    assert w(heard, "check") == (cli.OK, ["ok"])


def test_yes_to_a_named_question_confirms_only_it_and_a_question_without_words_is_not_confirmed(asked: Path) -> None:
    code, lines = r(asked, "yes Q1")
    assert code == cli.REFUSED and "rests on nothing you said" in lines[0], lines
    assert not (asked / "docs/kb/product/app/decision/fee-amount.yml").read_text().count("answers")
    assert r(asked, "yes")[0] == cli.REFUSED  # a bare yes leaves the sentences decided by AI and the question to choose
    assert "answers" not in (asked / "docs/kb/product/app/decision/fee-amount.yml").read_text()


def test_yes_all_accepts_every_recommendation_with_one_paraphrase(asked: Path) -> None:
    code, lines = w(asked, "reply", "yes all", "--said", "Accepted every recommendation", "--where", "ai:claude/1", "--note", "tentative")
    assert code == cli.OK and "product/app/decision/fee-amount answered: two" in lines[0] and "agreed to 4 sentence(s)" in lines[0], lines
    text = (asked / "docs/kb/product/app/decision/fee-amount.yml").read_text()
    assert "said: Accepted every recommendation" in text and "note: tentative" in text
    assert "decided by you" in status(asked, "product/app/capability/a-cap")
    assert "You said (paraphrased): Accepted every recommendation" in w(asked, "show", "product/app/capability/a-cap")[1]
    assert w(asked, "check") == (cli.OK, ["ok"])


def test_decide_is_yes_all_and_works_in_an_all_round(asked: Path) -> None:
    wide = round_of(w(asked, "review", "--all")[1])
    assert r(asked, "yes", "--round", wide)[0] == cli.REFUSED  # a bare yes stays refused there
    code, lines = r(asked, "decide", "--round", wide)
    assert code == cli.OK and "answered: two" in lines[0], lines


def test_yes_all_reports_a_stale_card_and_applies_the_rest(asked: Path) -> None:
    assert put(asked, "product/app/capability/a-cap", says="A member can borrow twice.")[0] == cli.OK
    code, lines = r(asked, "yes all")
    assert code == cli.OK and "not done: product/app/capability/a-cap changed since it was shown" in lines[0], lines
    assert "nobody agreed" in status(asked, "product/app/capability/a-cap")
    assert "decided by you" in status(asked, "product/app/capability/b-cap")


def test_a_rewritten_card_then_yes_leaves_it_out(asked: Path) -> None:
    code, lines = r(asked, "1: A member can borrow for 30 days., yes")  # the others are decided by AI: the bare yes leaves them
    assert code == cli.FINDINGS and "decided by AI (2, 3)" in lines[1] and "changed since" not in "\n".join(lines), lines
    assert "decided by you" in status(asked, "product/app/capability/a-cap")
    assert "nobody agreed" in status(asked, "product/app/capability/b-cap")
    assert r(asked, "yes all")[0] == cli.OK
    assert all("decided by you" in status(asked, f"product/app/capability/{k}") for k in ("a-cap", "b-cap"))


def test_a_workflow_is_one_card_and_one_yes_agrees_to_its_parts(repo: Path) -> None:
    lines = w(repo, "review")[1]
    head = next(line for line in lines if line.endswith("product/app/workflow/borrow") or "product/app/workflow/borrow  (" in line)
    label = head.split(".")[0]
    assert not any("product/app/workflow/borrow/step/" in line for line in lines if line[:1].isdigit())  # parts are not cards
    text = "\n".join(lines)
    assert "one yes agrees to" in text and "- step/ask:" in text
    code, out = r(repo, f"{label}: A new sentence.", "--round", round_of(lines))
    assert code != cli.OK and "lists" in "\n".join(out), out
    assert r(repo, f"yes {label}", "--round", round_of(lines))[0] == cli.OK
    assert "decided by you" in status(repo, "product/app/workflow/borrow/step/ask")


def test_a_bare_question_needs_no_proposal_and_is_answered_in_words(repo: Path) -> None:
    """Fable's blocker 6: a decision with no options is a question as it is; with options, the proposal stays required."""
    q = "product/app/decision/wallets"
    code, lines = w(repo, "put", json.dumps({"address": q, "because": [REASON], "question": "Do we accept wallets?"}))
    assert code == cli.OK, lines
    assert w(repo, "check")[0] == cli.OK
    shown = w(repo, "review")[1]
    assert f"Q1. question  {q}" in shown and "   Answer in words: Q1: <your words>" in shown, shown
    code, lines = r(repo, "yes all", "--round", round_of(shown))
    assert code == cli.OK and lines[-1].endswith(f"not done: {q} has no options: answer it in words (Q1: <your words>)"), lines
    code, lines = r(repo, "Q1: only cards for now", "--round", round_of(shown))
    assert code == cli.OK and lines[-1].endswith("has no option yet: add one that says it (`put`), then `answer` it with a paraphrase")
    options = {"address": q, "options": {"yes": {"label": "Yes", "decided": "Yes"}, "no": {"label": "No", "decided": "No"}}}
    code, lines = w(repo, "put", json.dumps(options))
    assert code == cli.REFUSED and "no-proposal" in lines[0], lines


ANSWERED_AT = "2026-11-12T10:05:00+01:00"
PROPOSED_AT = "2026-11-13T09:00:00+01:00"


def fee(repo: Path) -> str:
    """The built value of the fee the decision sets."""
    return next(line.strip() for line in w(repo, "show", "product/app/quantity/fee")[1] if line.strip().startswith("is:"))


@pytest.fixture
def again(asked: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Q1 answered `two` by the owner, then the AI proposes `one` on it: ogy stamps the proposal, the question is asked again."""
    assert (
        w(
            asked,
            "answer",
            "product/app/decision/fee-amount",
            "two",
            "--said",
            "Two",
            "--where",
            "ai:claude/1",
            "--at",
            ANSWERED_AT,
            "--decided",
            "The fee is set as answered",
        )[0]
        == cli.OK
    )
    monkeypatch.setattr("ogy.put.utc_now", lambda: dt.datetime.fromisoformat(PROPOSED_AT))
    code, lines = put(asked, "product/app/decision/fee-amount/proposal", chose="one", why="one keeps members")
    assert code == cli.OK, lines
    return asked


def test_a_proposal_written_to_an_answered_decision_is_stamped_and_asks_it_again(again: Path) -> None:
    """re-ask-conditions (1) and (5): ogy stamps `at`; the card shows the answer in force; the built entry keeps its value."""
    assert "at: '2026-11-13T09:00:00+01:00'" in tree(again)["docs/kb/product/app/decision/fee-amount.yml"]
    text = "\n".join(w(again, "review")[1])
    assert "Q1. again  product/app/decision/fee-amount" in text and "A. One  (proposed again)" in text
    assert "In force until you choose: Two (your answer of 2026-11-12: Two)" in text and "one keeps members" in text
    # what the proposed option drops from and adds to the one in force (product/review/rule/re-ask-card-shows-drops)
    assert "   Drops from the answer in force: words: two; product/app/quantity/fee: is = 2" in text, text
    assert "   Adds to it: words: one; product/app/quantity/fee: is = 1" in text, text
    assert fee(again) == "is: 2"


def test_a_hand_written_proposal_time_is_refused(asked: Path) -> None:
    code, lines = put(asked, "product/app/decision/fee-amount/proposal", chose="one", why="w", at=PROPOSED_AT)
    assert code == cli.REFUSED and any("stamped by ogy" in line for line in lines)


def test_a_proposal_on_an_unanswered_decision_carries_no_time(asked: Path) -> None:
    assert put(asked, "product/app/decision/fee-amount/proposal", chose="two", why="w")[0] == cli.OK
    assert "at:" not in tree(asked)["docs/kb/product/app/decision/fee-amount.yml"]


@pytest.mark.parametrize("reply", ["yes all", "decide", "yes Q1"])
def test_a_decision_asked_again_takes_only_its_own_letter(again: Path, reply: str) -> None:
    """re-ask-conditions (3): yes, yes all and decide never answer it; its letter does."""
    w(again, "review")
    code, lines = r(again, reply)
    assert "asked again" in "\n".join(lines), (code, lines)
    assert fee(again) == "is: 2"
    assert r(again, "Q1 a", "--at", "2026-11-14T09:00:00+01:00")[0] == cli.OK
    assert fee(again) == "is: 1"
    assert "Q1. again" not in "\n".join(w(again, "review")[1])


def test_an_answer_older_than_the_proposal_asked_again_is_refused(again: Path) -> None:
    """re-ask-conditions (2): an answer to a decision asked again is newer than its proposal."""
    code, lines = w(
        again,
        "answer",
        "product/app/decision/fee-amount",
        "one",
        "--said",
        "One",
        "--where",
        "ai:claude/1",
        "--at",
        ANSWERED_AT,
        "--decided",
        "The fee is set as answered",
    )
    assert code == cli.REFUSED and any("asked again since" in line for line in lines)


@pytest.fixture
def mixed(asked: Path) -> Path:
    """The `asked` round plus card 3: a sentence from code, agreed once and changed since (decided by AI: 1, 2 and 4)."""
    cited = {"because": ["product/app/decision/fee-amount"], "src": ["code:app.py#lend"]}
    assert put(asked, "product/app/capability/c-cap", says="A member can renew.", **cited)[0] == cli.OK
    assert r(asked, "yes", "--round", round_of(w(asked, "review", "--from", "code")[1]))[0] == cli.OK
    assert put(asked, "product/app/capability/c-cap", says="A member can renew twice.")[0] == cli.OK
    return asked


def test_a_bare_yes_agrees_only_to_sentences_not_decided_by_ai_and_says_what_it_left(mixed: Path) -> None:
    """Decision product/review/decision/ai-sentence-yes: a sentence decided by AI needs `yes all` or its number."""
    shown = w(mixed, "review")[1]
    text = "\n".join(shown)
    assert "3. changed  product/app/capability/c-cap" in text and "4. yes  product/app/workflow/borrow" in text
    assert "decided by AI, with nothing you said behind them: 2 of the parts it lists" in text  # card 4's parts
    left = "3 card(s) decided by AI (1, 2, 4), which need `yes all` or their numbers (yes 1 2 4)"
    assert "A bare `yes` will: agree to 1 sentence(s) not decided by AI (3)." in shown and f"It leaves {left}." in shown
    code, lines = r(mixed, "yes")
    assert code == cli.OK and lines == [f"yes: agreed to 1 sentence(s) not decided by AI; left {left}"], lines
    assert "decided by you" in status(mixed, "product/app/capability/c-cap")
    assert all("nobody agreed" in status(mixed, f"product/app/capability/{k}") for k in ("a-cap", "b-cap"))
    assert r(mixed, "yes 1")[0] == cli.OK and "decided by you" in status(mixed, "product/app/capability/a-cap")


def test_a_bare_yes_that_agrees_to_nothing_is_refused_and_says_so(asked: Path) -> None:
    shown = w(asked, "review")[1]
    assert "A bare `yes` agrees to nothing here: it is refused." in shown, shown
    before = tree(asked)
    code, lines = r(asked, "yes")
    assert code == cli.REFUSED and "a bare yes agrees to nothing in round" in lines[0] and "(yes 1 2 3)" in lines[0], lines
    assert tree(asked) == before
    code, lines = r(asked, "yes all")
    assert code == cli.OK and "agreed to 4 sentence(s)" in lines[0], lines


def test_new_decisions_are_held_out_of_review_while_an_answered_prevention_rule_is_unbuilt(repo: Path) -> None:
    """product/capture/rule/prevention-built-first: an answered decision set a rule that constrains the product's decision
    entity; until that rule is built a new decision is written but held out of every review round (the review says how many
    and which rules), a starter review card in the inbox is still asked, and once the rule's built line matches, the decision
    is asked."""
    rule = "product/review/rule/hold-first"
    hold = {"says": "New decisions wait for the build.", "constrains": ["product/review/entity/decision"]}
    options = {
        "hold": {"label": "Hold", "decided": "New decisions wait.", "sets": {rule: hold}},
        "no": {"label": "No", "decided": "Nothing waits.", "sets": {rule: None}},
    }
    prevention: dict[str, object] = {
        "address": "product/review/decision/prevention",
        "because": [REASON],
        "question": "Hold new decisions?",
        "options": options,
    }
    prevention["proposal"] = {"chose": "hold", "why": "Fix the class."}
    records = [
        {"address": "product/review/area/review", "says": "What the owner is asked."},
        {"address": "product/review/entity/decision", "says": "A question to the owner.", "src": ["code:app.py#lend"]},
        prevention,
        {"address": rule, **hold},
    ]
    code, lines = w(repo, "put", json.dumps(records))
    assert code == cli.OK, lines
    said = ("--said", "Hold them", "--where", "ai:claude/1")
    guess = {"chose": "two", "why": "a guess"}
    assert w(repo, "answer", "product/review/decision/prevention", "hold", *said)[0] == cli.OK
    code, lines = put(
        repo,
        "product/app/decision/fee-amount",
        because=[REASON],
        question="How much is the fee?",
        options=any_yaml.load(OPTIONS),
        proposal=guess,
    )
    assert code == cli.OK, lines
    starter: dict[str, object] = {
        "address": "product/inbox/decision/fee-heard",
        "because": [REASON],
        "question": "What does the fee sentence ask for?",
    }
    starter["options"], starter["proposal"] = (
        {
            "one": {"label": "One", "decided": "One", "sets": {"product/inbox/capability/fee": {"says": "A fee is charged."}}},
            "two": {"label": "Two", "decided": "Two", "sets": {"product/inbox/capability/fee": None}},
        },
        guess,
    )
    inbox = {"address": "product/inbox/area/inbox", "says": "Starter cards."}
    code, lines = w(repo, "put", json.dumps([inbox, starter]))
    assert code == cli.OK, lines
    text = "\n".join(w(repo, "review", "--all")[1])
    assert "product/app/decision/fee-amount" not in text and "product/inbox/decision/fee-heard" in text, text
    assert f"held out of review: 1 new decision(s) until built: {rule} (ogy work)" in text
    snapshot = Target(repo).read()[1]
    address = next(a for a in snapshot.entries if str(a) == rule)
    built.stamp(repo / "docs/kb", "product/review/rule/hold-first.yml", rule, line_for(snapshot, address, repo))
    text = "\n".join(w(repo, "review", "--all")[1])
    assert "product/app/decision/fee-amount" in text and "held out of review" not in text, text


def test_a_question_made_by_no_cites_the_decision_that_set_the_card_and_is_no_work(asked: Path) -> None:
    """Rule software/ontology/rule/decision-names-its-reasons: the question a `no` writes names the reason of the card it reconsiders."""
    code, lines = w(asked, "reply", "no 1", "--said", "Keep it simpler", "--where", "ai:claude/1")
    assert code == cli.OK, lines
    text = (asked / "docs/kb/product/app/decision/reconsider-a-cap.yml").read_text()
    assert "because:" in text and "product/app/decision/lend" in text, text
    assert not [item for item in ops.run_work(Target(asked)).value if str(item.status) == "no-reason" and "reconsider" in item.address]


def test_a_no_on_a_card_with_no_reason_stores_the_owners_words_and_leaves_a_work_row(asked: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The owner's words are always stored: a `no` on a card that names no reason is no refusal; the question it makes is a work row.
    (No card of the fixture is both undecided and reasonless, so what it would cite is taken as nothing.)"""
    monkeypatch.setattr("ogy.reply._reasons", lambda snapshot, subject: [])
    code, lines = w(asked, "reply", "no 1", "--said", "Keep it simpler", "--where", "ai:claude/1")
    assert code == cli.OK, lines
    text = (asked / "docs/kb/product/app/decision/reconsider-a-cap.yml").read_text()
    assert "Keep it simpler" in text and "because:" not in text, text
    owed = [item for item in ops.run_work(Target(asked)).value if str(item.status) == "no-reason" and "reconsider-a-cap" in item.address]
    assert owed, "the missing reason is an `ogy work` row on the question"


def test_a_question_cites_what_the_card_names_and_nothing_when_it_names_none(repo: Path) -> None:
    code, lines = put(repo, "product/app/capability/a-cap", says="A member can borrow.", src=["code:app.py#lend"])
    assert code == cli.OK, lines
    code, lines = put(repo, "product/app/capability/b-cap", says="A member can return.", src=["code:app.py#lend"], because=[REASON])
    assert code == cli.OK, lines
    snapshot = Target(repo).read()[1]
    a_cap, b_cap = snapshot.resolve("product/app/capability/a-cap"), snapshot.resolve("product/app/capability/b-cap")
    assert a_cap is not None and b_cap is not None
    assert _reasons(snapshot, a_cap) == []  # a `no` on it makes a question with no reason: a work row
    assert _reasons(snapshot, b_cap) == [REASON]
