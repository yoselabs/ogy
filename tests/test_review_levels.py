"""The review card's signals: one table of signal to level (bulk-reply-one-table), a signal card taken only by its own yes
(signals-asked-alone), related cards side by side (related-cards-side-by-side), and a card asked again naming its cause
(re-ask-card-names-its-cause)."""

import json
lazy from pathlib import Path

from tests.test_reply import r, round_of
from tests.test_writes import put, w
from tests.v1_fixtures import REASON, seen

from ogy import cause, cli, levels, related
from ogy.levels import Level, level, why_not

SAID = ("--said", "Yes", "--where", "ai:claude/1", "--decided", "Members borrow tools.")
LEND = "product/app/decision/lend"
OLD, NEW = "product/app/decision/old-fee", "product/app/decision/new-fee"


def _decision(repo: Path, address: str, **more: object) -> None:
    options = {"one": {"label": "One", "decided": "One."}, "two": {"label": "Two", "decided": "Two."}}
    code, lines = put(
        repo, address, question="How much?", options=options, proposal={"chose": "two", "why": "a guess"}, **{"because": [REASON], **more}
    )
    assert code == cli.OK, lines


def _lend(repo: Path) -> None:
    options = {"yes": {"label": "Yes", "decided": "Yes"}}
    assert put(repo, LEND, because=[REASON], question="Lend tools?", options=options, proposal={"chose": "yes", "why": "w"})[0] == cli.OK
    assert w(repo, "answer", LEND, "yes", *SAID, "--at", "2026-11-12T09:00:00+01:00", "--seen", seen(repo, LEND))[0] == cli.OK


def test_the_table_is_the_one_place_a_reply_reads_a_level() -> None:
    assert level(()) is Level.BARE and level(("ai-sentence",)) is Level.ALL
    assert level(("ai-sentence", "own-card")) is Level.OWN and level(("asked-again",)) is Level.LETTER
    assert why_not("a", ("ai-sentence",), Level.ALL, "1") is None
    assert "needs its own yes (yes 2)" in (why_not("a", ("changes",), Level.ALL, "2") or "")
    assert levels.first_line(("ai-sentence",)) == "" and "never yes all" in levels.first_line(("changes",))


def test_a_card_without_a_changes_link_has_no_signal_today(repo: Path) -> None:
    """A decision that only cites a reason carries no structural signal."""
    _lend(repo)
    _decision(repo, OLD, because=[LEND])
    text = "\n".join(w(repo, "review", "--all")[1])
    assert "Signal, asked alone" not in text and "Decide with" not in text


def test_a_signal_card_shows_the_signal_first_and_only_its_own_yes_takes_it(repo: Path) -> None:
    _lend(repo)
    _decision(repo, OLD, changes=[LEND])
    shown = w(repo, "review")[1]
    text = "\n".join(shown)
    first = shown.index(next(line for line in shown if "product/app/decision/old-fee" in line and line[:1] == "Q"))
    assert shown[first + 1].lstrip().startswith("Signal, asked alone by its own yes (never yes all)"), shown
    assert "each taken only by its own yes" in text  # a bare yes names it
    code, lines = r(repo, "yes all", "--round", round_of(shown))
    assert "product/app/decision/old-fee needs its own yes (yes Q1)" in "\n".join(lines), lines
    assert any(line.startswith("status") and "question waiting" in line for line in w(repo, "show", OLD)[1])
    code, lines = r(repo, "yes Q1", "--round", round_of(shown))
    assert code == cli.OK and "answered: two (its own yes)" in "\n".join(lines), lines


def test_related_cards_sit_together_and_name_each_other(repo: Path) -> None:
    """a-fee and c-fee both cite the answered `lend`; b-fee cites nothing: the order is a, c, b."""
    _lend(repo)
    for name, because in (("a-fee", [LEND]), ("b-fee", []), ("c-fee", [LEND])):
        _decision(repo, f"product/app/decision/{name}", **({"because": because} if because else {}))
    shown = w(repo, "review")[1]
    order = [line.split("  ")[1] for line in shown if line[:1] == "Q" and "  product/app/decision/" in line]
    assert order == [f"product/app/decision/{n}" for n in ("a-fee", "c-fee", "b-fee")], order
    assert "Decide with Q2" in "\n".join(shown) and "Decide with Q1" in "\n".join(shown)
    assert "Decide with Q3" not in "\n".join(shown)


def test_a_principle_or_a_mention_in_text_relates_nothing(repo: Path) -> None:
    _lend(repo)
    for name in ("a-fee", "b-fee"):
        _decision(repo, f"product/app/decision/{name}", context="See product/app/decision/lend.")
    assert "Decide with" not in "\n".join(w(repo, "review")[1])


def test_a_group_is_never_cut_by_the_round() -> None:
    class C:
        address: str
        related: tuple[str, ...]

        def __init__(self, name: str, related: tuple[str, ...] = ()) -> None:
            self.address, self.related = name, related

    cards = [C("x"), C("g1", ("g2", "g3")), C("g2", ("g1", "g3")), C("g3", ("g1", "g2")), C("y")]
    assert [c.address for c in related.take(cards, 3)] == ["x"]  # the group of three does not fit: it starts the next round
    assert [c.address for c in related.take(cards, 4)] == ["x", "g1", "g2", "g3"]
    assert len(related.take(cards[1:], 2)) == 2  # a group that starts the round is cut at the limit


def test_a_card_asked_again_prints_the_decided_line_of_the_answer_that_changes_it(repo: Path) -> None:
    _decision(repo, OLD)
    assert w(repo, "answer", OLD, "one", *SAID, "--at", "2026-11-12T09:00:00+01:00", "--seen", seen(repo, OLD))[0] == cli.OK
    _decision(repo, NEW, changes=[OLD])
    assert (
        w(
            repo,
            "answer",
            NEW,
            "two",
            "--said",
            "Two",
            "--where",
            "ai:claude/1",
            "--decided",
            "The fee is two.",
            "--at",
            "2026-11-13T09:00:00+01:00",
            "--seen",
            seen(repo, NEW),
        )[0]
        == cli.OK
    )
    records = [{"address": f"{OLD}/proposal", "chose": "two", "why": "later answer", "seen": seen(repo, f"{OLD}/proposal")}]
    assert w(repo, "put", json.dumps(records))[0] == cli.OK
    text = "\n".join(w(repo, "review", "--all")[1])
    assert f"Follows {NEW}: The fee is two." in text, text


def test_a_card_asked_again_with_no_link_reads_as_a_new_choice(repo: Path) -> None:
    _decision(repo, OLD)
    assert w(repo, "answer", OLD, "one", *SAID, "--at", "2026-11-12T09:00:00+01:00", "--seen", seen(repo, OLD))[0] == cli.OK
    records = [{"address": f"{OLD}/proposal", "chose": "two", "why": "a guess", "seen": seen(repo, f"{OLD}/proposal")}]
    assert w(repo, "put", json.dumps(records))[0] == cli.OK
    assert cause.NEW_CHOICE in "\n".join(w(repo, "review", "--all")[1])


def test_an_answer_older_than_yours_is_no_cause_of_a_card_asked_again(repo: Path) -> None:
    _decision(repo, OLD)
    assert w(repo, "answer", OLD, "one", *SAID, "--at", "2026-11-12T09:00:00+01:00", "--seen", seen(repo, OLD))[0] == cli.OK
    _decision(repo, NEW, changes=[OLD])
    said = ("--said", "Two", "--where", "ai:claude/1", "--decided", "The fee is two.", "--at", "2026-11-11T09:00:00+01:00")
    assert w(repo, "answer", NEW, "two", *said, "--seen", seen(repo, NEW))[0] == cli.OK
    records = [{"address": f"{OLD}/proposal", "chose": "two", "why": "a guess", "seen": seen(repo, f"{OLD}/proposal")}]
    assert w(repo, "put", json.dumps(records))[0] == cli.OK
    text = "\n".join(w(repo, "review", "--all")[1])
    assert cause.NEW_CHOICE in text and "Follows" not in text


def test_show_prints_the_decisions_that_change_it(repo: Path) -> None:
    _decision(repo, OLD)
    assert w(repo, "answer", OLD, "one", *SAID, "--at", "2026-11-12T09:00:00+01:00", "--seen", seen(repo, OLD))[0] == cli.OK
    _decision(repo, NEW, changes=[OLD])
    assert f"changed by (computed): {NEW}" in "\n".join(w(repo, "show", OLD)[1])
