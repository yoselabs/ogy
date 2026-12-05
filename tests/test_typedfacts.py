"""What a sentence must not type and what option text must not lean on: an answer date, a round id, an `ogy` command ogy does
not have, a label naming an entry its option leaves unset, option text naming a sibling option. A write that adds one is refused;
one that stands is work, and a write that leaves it alone passes: answered decisions keep their text. Also a number or a count
of entries typed in a context, and the hint a put prints for words given to the owner with no record."""

import json
lazy from collections.abc import Mapping
lazy from pathlib import Path

from tests.conftest import REASON, commit, ogy, write

from ogy import cli
from ogy.commandnames import COMMANDS

LEND = "product/app/decision/lend"


def put(repo: Path, *records: Mapping[str, object]) -> tuple[int, list[str]]:
    return write(repo, "put", json.dumps(list(records)))


def decision(context: str = "Members ask for tools.", **options: Mapping[str, object]) -> dict[str, object]:
    return {
        "address": LEND,
        "title": "Lend",
        "because": [REASON],
        "question": "Lend tools?",
        "context": context,
        "options": options or {"lend-tools": {"label": "Lend tools", "decided": "Members borrow tools."}, "no": NO},
        "proposal": {"chose": next(iter(options), "lend-tools"), "why": "Members come for tools."},
    }


NO = {"label": "Lend nothing", "decided": "Nobody borrows tools."}


def work(repo: Path, status: str) -> list[str]:
    return [line for line in ogy(repo, "work")[1] if line.startswith(f"{status}: ")]


def standing(repo: Path, text: str) -> None:
    """The decision as an earlier writer left it, committed: the text stands before any check of this write reads it."""
    path = repo / f"docs/kb/{LEND}.yml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    commit(repo, "standing text")


def test_a_typed_answer_date_or_round_id_is_refused_and_one_that_stands_is_work(repo: Path) -> None:
    """Decision software/ontology/decision/context-names-entries, answered no-typed-facts: ogy prints answer dates and round
    ids; a date of an event and a word that only looks like an id (reface) pass."""
    code, lines = put(repo, decision("The owner answered on 2026-11-28 in round ra80ce1."))
    assert code == cli.REFUSED
    assert "types the answer date 2026-11-28" in " ".join(lines) and "types the round id ra80ce1" in " ".join(lines)
    assert put(repo, decision("An audit on 2026-11-28 asked to reface the card."))[0] == cli.OK
    standing(repo, (repo / f"docs/kb/{LEND}.yml").read_text().replace("An audit on", "Agreed on"))
    assert work(repo, "typed fact")[0].startswith(f"typed fact: {LEND} ")
    assert put(repo, {"address": LEND, "title": "Lend tools"})[0] == cli.OK  # the standing date is not this write's


def test_an_option_label_names_only_entries_its_option_sets(repo: Path) -> None:
    """Decision software/ontology/decision/context-names-entries, answered no-typed-facts."""
    fee = {"address": "product/app/quantity/fee", "says": "What a loan costs.", "is": 2, "unit": "EUR", "src": ["code:app.py#lend"]}
    unset = {"label": "Charge `product/app/quantity/fee`", "decided": "Loans cost a fee."}
    code, lines = put(repo, fee, decision(charge=unset, no=NO))
    assert code == cli.REFUSED and "label names product/app/quantity/fee, which this option does not set" in " ".join(lines)
    sets = {**unset, "sets": {"product/app/quantity/fee": {"is": 2}}}
    done = put(repo, fee, decision(charge=sets, no={**NO, "sets": {"product/app/quantity/fee": None}}))
    assert done[0] == cli.OK, done


def test_option_text_naming_a_sibling_is_refused_and_a_chosen_option_is_exempt(repo: Path) -> None:
    """Rule software/writes/rule/option-names-no-sibling: a backticked id, or a hyphenated id as a whole word; a one-word id
    unquoted is a plain word."""
    later = {"label": "As lend-tools, later", "decided": "Members borrow tools later."}
    code, lines = put(repo, decision(**{"lend-tools": {"label": "Lend tools", "decided": "Members borrow tools."}, "later": later}))
    assert code == cli.REFUSED and "label names the option lend-tools" in " ".join(lines)
    plain = {"label": "Lend nothing; no tools", "decided": "Nobody borrows tools."}
    assert put(repo, decision(**{"lend-tools": {"label": "Lend tools", "decided": "Members borrow tools."}, "no": plain}))[0] == cli.OK
    text = (repo / f"docs/kb/{LEND}.yml").read_text().replace("label: Lend tools", "label: Unlike `no`, lend tools")
    assert "Unlike `no`" in text
    standing(repo, text + "answers:\n- {chose: lend-tools, said: Lend, at: '2026-11-12T10:05:00+01:00', where: 'ai:x'}\n")
    assert work(repo, "names a sibling option") == []  # the chosen option's text is never edited


def test_a_backticked_ogy_command_names_a_command_ogy_has(repo: Path) -> None:
    """Decision software/writes/decision/addresses-in-text-resolve, answered commands-too: a placeholder names no command."""
    code, lines = put(repo, decision("Members ask with `ogy intro <area>`."))
    assert code == cli.REFUSED and "names `ogy intro`, a command ogy does not have" in " ".join(lines)
    assert put(repo, decision("Members ask with `ogy show <address>` and `ogy <command>`."))[0] == cli.OK


def test_the_command_names_the_text_check_reads_are_the_parsers() -> None:
    actions = cli.parser()._actions  # argparse lists its subcommands nowhere public
    assert {name for action in actions if action.dest == "command" for name in getattr(action, "choices", None) or ()} == COMMANDS


def test_a_number_in_a_context_is_work_and_a_count_of_entries_is_never_written(repo: Path) -> None:
    """Decision software/checks/decision/numbers-in-any-text, answered every-text: context and `why` are read too."""
    assert put(repo, decision("Loans take 3 days; 12 decisions ask it."))[0] == cli.OK
    notes = " ".join(work(repo, "number in text"))
    assert "context holds 3 days: link the quantity" in notes
    assert "context holds 12 decisions: a count of entries is printed by ogy, not written" in notes


def test_a_put_prints_words_given_to_the_owner_with_no_record_and_refuses_nothing(repo: Path) -> None:
    """Rule software/writes/rule/owner-words-cite-a-record: a decision address or a dated heading of the inputs file is a record."""
    code, lines = put(repo, decision("The owner said lending is free. The owner asked for it (owner-inputs.md, 2026-11-24)."))
    assert code == cli.OK
    hints = [line for line in lines if line.startswith("hint: ")]
    assert len(hints) == 1 and hints[0].startswith(f"hint: {LEND} context gives words to the owner with no record")
    assert hints[0].endswith(": The owner said lending is free.")
    assert not [line for line in put(repo, decision(f"The owner chose it in `{LEND}`."))[1] if line.startswith("hint: ")]
