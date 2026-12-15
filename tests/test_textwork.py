"""The sentence checks: a write that names an entry bare, names an address that is nothing, or uses an avoided word is refused;
what stands is work, as are numbers no quantity owns, lists with no link to their owner and a bare word two terms share."""

import json
lazy from collections.abc import Mapping
lazy from pathlib import Path

from tests.conftest import commit
from tests.v1_fixtures import REASON, ogy, write

from ogy import cli

SRC = ["code:app.py#lend"]
LOANS = {"address": "product/app/quantity/max-loans", "says": "The most tools a member holds.", "is": 3, "unit": "tools", "src": SRC}


def put(repo: Path, *records: Mapping[str, object]) -> tuple[int, list[str]]:
    return write(repo, "put", json.dumps(list(records)))


def actor(says: str, key: str = "lender") -> dict[str, object]:
    return {"address": f"product/app/actor/{key}", "says": says, "nature": "human", "src": SRC}


def work(repo: Path, status: str) -> list[str]:
    return [line for line in ogy(repo, "work")[1] if line.startswith(f"{status}: ")]


def test_a_named_entry_is_written_as_its_backticked_address(repo: Path) -> None:
    """Decision software/writes/decision/named-entries-are-links: a hyphenated live id named bare is refused at write; written
    as its backticked address it is a link `ogy show` lists."""
    assert put(repo, LOANS)[0] == cli.OK
    code, lines = put(repo, actor("Holds at most max-loans tools."))
    assert code == cli.REFUSED and "names max-loans bare: write `product/app/quantity/max-loans`" in " ".join(lines)
    assert put(repo, actor("Holds at most `product/app/quantity/max-loans` tools."))[0] == cli.OK
    shown = ogy(repo, "show", "product/app/actor/lender")[1]
    assert "links text -> product/app/quantity/max-loans" in shown
    assert "referenced by product/app/actor/lender (text)" in ogy(repo, "show", "product/app/quantity/max-loans")[1]


def test_a_bare_name_written_before_is_work_and_blocks_no_other_write(repo: Path) -> None:
    put(repo, LOANS)
    (repo / "docs/kb/product/app/actors.yml").write_text(
        "- {id: member, says: A person who borrows max-loans tools., nature: human, src: ['code:app.py#lend']}\n"
    )
    commit(repo, "a bare name")
    assert put(repo, {"address": "product/app/quantity/max-loans", "says": "The most tools one member holds."})[0] == cli.OK
    assert work(repo, "named bare")[0].startswith("named bare: product/app/actor/member")


def test_an_address_in_text_resolves_to_a_live_or_removed_entry(repo: Path) -> None:
    """Decision software/writes/decision/addresses-in-text-resolve."""
    code, lines = put(repo, actor("Unlike `product/app/actor/nobody`."))
    assert code == cli.REFUSED and "names product/app/actor/nobody, which is no entry" in " ".join(lines)
    put(repo, actor("A lender.", "gone"))
    commit(repo, "a lender")  # a removal is recorded against what the base had
    assert ogy(repo, "remove", "product/app/actor/gone", "--why", "no lender any more")[0] == cli.OK
    assert put(repo, actor("Unlike `product/app/actor/gone`, who left."))[0] == cli.OK


def test_a_code_citation_that_names_no_decision_is_a_finding(repo: Path) -> None:
    (repo / "ogy.yml").write_text("land: main\nevidence: {code: [.py]}\nproof: [.py]\ncites: [cited.py]\n")
    nowhere = "product/app/decision/" + "nowhere"
    (repo / "cited.py").write_text(f"# Built here: decision {nowhere}.\n")
    commit(repo, "a citation")
    code, lines = ogy(repo, "check")
    assert code == cli.FINDINGS and any(f"cites decision {nowhere}, which is no decision" in line for line in lines)


TERMS = {
    "address": "product/shared/term/member-word",
    "word": "member",
    "says": "A person who borrows tools.",
    "avoid": ["user", "?open"],
}


def test_an_avoided_word_is_refused_in_every_sentence_field_plurals_included(repo: Path) -> None:
    """Decision software/writes/decision/avoided-words-everywhere: a plural and a `note` are read too; a marker such as ?open
    has no plural."""
    assert put(repo, TERMS)[0] == cli.OK
    code, lines = put(repo, actor("Serves the users."))
    assert code == cli.REFUSED and "uses 'user', a word the term member avoids" in " ".join(lines)
    decision = {
        "address": "product/app/decision/lend",
        "title": "Lend",
        "because": [REASON],
        "question": "Lend tools?",
        "options": {
            "yes": {"label": "Yes", "decided": "Members borrow tools."},
            "no": {"label": "No", "decided": "Nobody borrows tools."},
        },
        "proposal": {"chose": "yes", "why": "Members come for tools."},
    }
    assert put(repo, decision, actor("A member who opens the page."))[0] == cli.OK
    said = ("--said", "Yes", "--where", "ai:test/1", "--decided", "Members borrow tools.")
    code, lines = write(repo, "answer", "product/app/decision/lend", "yes", *said, "--note", "for users only")
    assert code == cli.REFUSED and "note uses 'user'" in " ".join(lines)


def test_a_number_with_a_unit_is_work_until_a_quantity_owns_it(repo: Path) -> None:
    """Decision software/checks/decision/numbers-in-any-text: the fee (2 EUR) owns its number once linked; a word limit a kind
    file owns is exempt."""
    put(repo, actor("Pays 2 EUR a day."), actor("Lends 3 tools a week, in under 25 words.", "clerk"))
    assert [line.split(" (")[0] for line in work(repo, "number in text")] == [
        "number in text: product/app/actor/clerk",
        "number in text: product/app/actor/lender",
    ]
    assert "holds 25" not in " ".join(work(repo, "number in text"))
    put(repo, actor("Pays 2 EUR a day (`product/app/quantity/fee`)."))
    assert [line.split(" (")[0] for line in work(repo, "number in text")] == ["number in text: product/app/actor/clerk"]


def test_three_members_of_a_closed_list_link_to_it(repo: Path) -> None:
    """Decision software/writes/decision/lists-in-text-link: an enum by its backticked address, a kind file's list as
    `<kind>.<field>`."""
    sizes = {"address": "product/app/enum/tool-size", "says": "How big a tool is.", "members": ["small", "medium", "large"], "src": SRC}
    put(repo, sizes, actor("Lends small, medium and large tools, to a human, ai or program."))
    notes = " ".join(work(repo, "list in text"))
    assert "of product/app/enum/tool-size" in notes and "of actor.nature" in notes
    put(repo, actor("Lends small, medium and large tools (`product/app/enum/tool-size`), to a human, ai or program (`actor.nature`)."))
    assert work(repo, "list in text") == []


def test_a_word_two_terms_share_is_work_where_both_are_read(repo: Path) -> None:
    """Decision product/language/decision/word-senses, answered split-terms: once card is board card and review card, a bare
    card is work in the areas that read both."""
    cards = [
        {"address": "product/shared/term/board-card", "word": "board card", "says": "A rectangle on the board."},
        {"address": "product/shared/term/review-card", "word": "review card", "says": "One item of a review round."},
    ]
    put(repo, *cards, actor("Pins a board card and answers each review card."))
    assert work(repo, "bare word") == []
    put(repo, actor("Pins a card."))
    assert "says 'card' bare: say board card or review card" in " ".join(work(repo, "bare word"))


def test_a_number_is_work_in_says_decided_and_question_and_never_in_a_context_or_a_why(repo: Path) -> None:
    """Decision software/ontology/decision/note-facts-and-record-facts, answered record-or-note (rule
    software/ontology/rule/notes-hold-measurements): a context and a `why` are measurements of their day."""
    notes = "Loans took 3 days on the day it was read; 12 decisions asked it."
    lend = {
        "address": "product/app/decision/lend",
        "title": "Lend",
        "because": [REASON],
        "question": "Lend tools?",
        "context": notes,
        "options": {"yes": {"label": "Yes", "decided": "Members borrow tools."}, "no": {"label": "No", "decided": "Nobody borrows tools."}},
        "proposal": {"chose": "yes", "why": notes},
    }
    assert put(repo, lend)[0] == cli.OK
    assert work(repo, "number in text") == []
    lend["question"] = "Lend tools for 3 days?"
    lend["options"] = {
        "yes": {"label": "Yes, 3 days", "decided": "Members borrow tools for 5 days."},
        "no": {"label": "No", "decided": "Nobody borrows tools."},
    }
    assert put(repo, lend)[0] == cli.OK
    held = " ".join(work(repo, "number in text"))
    assert "question holds 3 days" in held and "label holds 3 days" in held and "decided holds 5 days" in held
    assert "context" not in held and "why" not in held
    put(repo, actor("Lends 3 tools a week; 12 decisions ask it."))
    rows = " ".join(work(repo, "number in text"))
    assert "says holds 3 tools" in rows and "says holds 12 decisions: a count of entries is printed by ogy" in rows
