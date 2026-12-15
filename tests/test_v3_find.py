"""find: words and stable ids across live and removed entries and answers (ogy-4ndm, 29a)."""

lazy from pathlib import Path

import pytest
from tests.snapshot_templates import copy_template
from tests.test_v3_history_review import account, seed

from ogy.v3 import find
from ogy.v3.cli import run
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history_events import seal_answer
from ogy.v3.model import record_data
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch
lazy from ogy.v3.model import Value

OLD: dict[str, Value] = {"kind": "term", "id": "old", "area": "work", "says": "Retired vocabulary."}


def build_root(tmp_path: Path, operation: str) -> None:
    seed(tmp_path)
    removal: dict[str, Value] = {
        "operation": operation,
        "at": "2026-12-15T12:00:00+00:00",
        "where": "unknown",
        "by": "agent",
        "before": {"term/old": fingerprint(OLD)},
        "after": {"term/old": None},
        "reason": "Retire the old draft.",
    }
    baseline = read_baseline(tmp_path)
    saved = save_batch(tmp_path, baseline, {"members": [], "inspection": {}}, events={"removed": removal}, content={fingerprint(OLD): OLD})
    assert saved.can_save, saved.findings
    answer = account(read_baseline(tmp_path).snapshot)
    saved = save_batch(tmp_path, read_baseline(tmp_path), {"members": [], "inspection": {}}, events={"approved": answer})
    assert saved.can_save, saved.findings


@pytest.fixture(params=["remove", "convert"])
def root(tmp_path, request):
    copy_template(tmp_path, build_root, request.param)
    return tmp_path


def lines(root, *words):
    return find.render(find.search(load(root), words)).splitlines()


def test_words_find_live_entries(root):
    """A word in an entry's text finds it as current."""
    assert any(line.startswith("current: pain/need: Need a hold policy.") for line in lines(root, "HOLD"))


def test_stable_id_finds_live_entry(root):
    """An id fragment matches the address."""
    assert any(line.startswith("current: pain/need") for line in lines(root, "need"))


def test_every_word_must_match(root):
    """Words narrow: all must occur in the same entry."""
    assert lines(root, "hold", "zzz-nothing")[-1] == "no hits"


def test_removed_entries_are_found_with_why(root, request):
    """A removed entry stays findable by its old words, labelled removed, with the reason and event."""
    hit = next(line for line in lines(root, "vocabulary") if line.startswith("removed:"))
    assert "term/old: Retired vocabulary." in hit
    assert f"by agent ({request.node.callspec.params['root']}): Retire the old draft. (event removed)" in hit


def test_removed_entry_found_by_id(root):
    """The stable id finds a removed entry too."""
    assert any(line.startswith("removed: term/old") for line in lines(root, "term/old"))


def test_answers_are_found_by_their_paraphrase(root):
    """The recorded paraphrase of an answer is searchable and names the decision and option."""
    hit = next(line for line in lines(root, "reviewed option") if line.startswith("answer"))
    assert "decision/policy" in hit
    assert "five" in hit


def test_a_live_entry_is_not_also_reported_removed(root):
    """Only entries that are no longer live count as removed."""
    statuses = {line.split(":")[0] for line in lines(root, "need")}
    assert "removed" not in statuses


def test_field_names_are_not_text(root):
    """Structural field names match nothing; only authored text and nested names do."""
    assert lines(root, "kind")[-1] == "no hits"


def test_qualified_part_addresses_and_event_ids_are_stable_ids(root):
    """A part address finds its owner; an event id finds the removal and the answer."""
    assert any(line.startswith("removed: term/old") for line in lines(root, "removed"))
    assert any(line.startswith("answer:") for line in lines(root, "approved"))


def test_part_address_finds_its_owner(root):
    """A qualified part address is a stable id of its owning entry."""
    (root / "term").mkdir(exist_ok=True)
    (root / "term/animal.yml").write_text(
        "id: animal\nkind: term\narea: work\nsays: An animal.\nfacts:\n  contact:\n    says: Reminder address.\n"
    )
    assert any(line.startswith("current: term/animal") for line in lines(root, "term/animal#facts/contact"))


def test_hits_stay_on_one_line(root):
    """Multiline authored text collapses so every hit is one line."""
    out = find.render([find.Hit("current", "pain/x", "first\nsecond: current: pain/fake", "a\nb")])
    assert out.count("\n") == 1


def test_text_found_in_a_field_other_than_says(root):
    """An entry with no says prints the authored text that matched, not 'content unavailable'."""
    assert find.summary({"kind": "pain", "wanted": "Increase capacity"}, ("capacity",)) == "Increase capacity"
    assert find.summary({"kind": "pain"}, ("x",)) == "(no says)"


def test_structural_names_inside_entries_match_nothing(root):
    """Nested schema names such as `sets` are not text; effect targets are."""
    assert lines(root, "sets")[-1] == "no hits"
    assert any(line.startswith("current: decision/policy") for line in lines(root, "parameter/duration"))


def test_reason_of_a_removal_is_searchable(root):
    """The printed reason is also searched."""
    assert any(line.startswith("removed: term/old") for line in lines(root, "retire the old draft"))


def test_answer_shows_who_and_state(root):
    """An effective answer says so and names who recorded it."""
    hit = next(line for line in lines(root, "reviewed option") if line.startswith("answer"))
    assert "(effective," in hit
    assert "by owner" in hit


def test_superseded_answer_is_not_called_effective(tmp_path):
    """A displaced answer is labelled not effective; only the surviving one is effective."""
    seed(tmp_path, options=[{"id": "five"}, {"id": "three"}])
    first = account(read_baseline(tmp_path).snapshot, identity="first", include_duration=False)
    assert save_batch(tmp_path, read_baseline(tmp_path), {"members": [], "inspection": {}}, events={"first": first}).can_save
    second = account(read_baseline(tmp_path).snapshot, chose="three", include_duration=False)
    second["supersedes"] = [{"event": "first", "target": "decision/policy", "fields": []}]
    second = seal_answer("second", second)
    saved = save_batch(tmp_path, read_baseline(tmp_path), {"members": [], "inspection": {}}, events={"second": second})
    assert saved.can_save, saved.findings
    answers = [line for line in lines(tmp_path, "reviewed option") if line.startswith("answer")]
    assert len(answers) == 2
    assert sum("(effective," in line for line in answers) == 1
    assert sum("(not effective," in line for line in answers) == 1


def test_qualified_option_address_finds_the_live_decision(root):
    """Option ids are parts too, not only facts and states."""
    assert any(line.startswith("current: decision/policy") for line in lines(root, "decision/policy#options/five"))


def test_an_authored_name_equal_to_a_schema_word_does_not_reopen_structure(root):
    """A state named `sets` exposes its own name, never its field names."""
    (root / "term").mkdir(exist_ok=True)
    (root / "term/odd.yml").write_text(
        "id: odd\nkind: term\narea: work\nsays: Odd.\nstates:\n  sets:\n    says: active\n    initial: true\n"
    )
    assert lines(root, "initial")[-1] == "no hits"
    assert any(line.startswith("current: term/odd") for line in lines(root, "sets"))


def test_summary_survives_words_spread_across_fields():
    """Words found in different fields still show recovered text."""
    assert find.summary({"kind": "pain", "wanted": "Increase capacity"}, ("supply", "capacity")) == "Increase capacity"


def test_cli_find(root, capsys):
    """The find verb prints the snapshot header, the hits, and exits 0 even without hits."""
    assert run(["find", str(root), "hold"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("# snapshot: .")
    assert "current: pain/need" in out
    assert run(["find", str(root), "zzz-nothing"]) == 0
    assert "no hits" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [["find"], ["find", "."], ["find", ".", ""], ["find", ".", "hold", "--nonexistent"]])
def test_cli_find_refuses_bad_arguments(argv, capsys):
    """No words, an empty word or an unknown flag is a usage error."""
    with pytest.raises(SystemExit) as exited:
        run(argv)
    assert exited.value.code == 2
    capsys.readouterr()


def test_find_help_changes_nothing(capsys):
    """find --help prints usage and exits 0."""
    with pytest.raises(SystemExit) as exited:
        run(["find", "--help"])
    assert exited.value.code == 0
    assert "words" in capsys.readouterr().out


def test_blank_says_does_not_hide_recovered_text():
    """A whitespace-only says falls back to the authored text that matched, or the first authored text."""
    data: dict[str, Value] = {"kind": "pain", "says": " \n ", "wanted": "Increase capacity"}
    assert find.summary(data, ("supply", "capacity")) == "Increase capacity"
    assert find.summary(data, ("supply",)) == "Increase capacity"


def build_edits(tmp_path: Path, _unused: str) -> None:
    seed(tmp_path)
    snapshot = read_baseline(tmp_path).snapshot
    need, policy = (record_data(snapshot.entries[address]) for address in ("pain/need", "decision/policy"))
    seven: Value = {"id": "seven", "sets": {"parameter/duration": {"value": 7}}}
    options = policy["options"]
    assert isinstance(options, list)
    earlier: dict[str, Value] = {**need, "says": "Obsolete zeppelin wording.", "wanted": "Quiet."}
    first: dict[str, Value] = {**earlier, "wanted": "Calm."}
    interim: dict[str, Value] = {**need, "says": "Interim wording."}
    wider: dict[str, Value] = {**policy, "options": [*options, seven]}
    events: dict[str, Value] = {
        key: {
            "operation": operation,
            "at": "2026-12-15T12:00:00+00:00",
            "where": "unknown",
            "by": "agent",
            "before": {address: fingerprint(old)},
            "after": {address: fingerprint(new)},
            reason_field: reason,
        }
        for key, operation, address, old, new, reason_field, reason in (
            ("adjusted", "put", "pain/need", first, earlier, "note", "Another wish."),
            ("reworded", "put", "pain/need", earlier, interim, "note", "Plain words."),
            ("settled", "put", "pain/need", interim, need, "note", "Settled."),
            ("narrowed", "remove", "decision/policy", wider, policy, "reason", "Drop the long hold."),
        )
    }
    saved = save_batch(
        tmp_path,
        read_baseline(tmp_path),
        {"members": [], "inspection": {}},
        events=events,
        content={fingerprint(first): first, fingerprint(earlier): earlier, fingerprint(interim): interim, fingerprint(wider): wider},
    )
    assert saved.can_save, saved.findings


@pytest.fixture
def edited(tmp_path):
    copy_template(tmp_path, build_edits, "edits")
    return tmp_path


def test_a_word_only_in_an_earlier_wording_finds_the_live_entry_with_the_event(edited):
    """A live entry is findable by wording an edit replaced, labelled earlier, with the event that took it out (ogy-qm5g)."""
    hit = next(line for line in lines(edited, "zeppelin") if line.startswith("earlier:"))
    assert "pain/need" in hit
    assert "Obsolete zeppelin wording." in hit
    assert "(event reworded)" in hit
    assert "Plain words." in hit
    assert not any(line.startswith("current:") for line in lines(edited, "zeppelin"))


def test_a_word_only_in_a_removed_option_finds_the_live_entry_with_the_event(edited):
    """An option taken out of a live decision stays findable by its part address, labelled removed part."""
    hit = next(line for line in lines(edited, "seven") if line.startswith("removed part:"))
    assert "decision/policy" in hit
    assert "options/seven" in hit
    assert "(event narrowed)" in hit


def test_words_still_in_the_live_entry_are_not_reported_as_earlier(edited):
    """Only wording the live entry no longer has counts as earlier; a current hit is not repeated."""
    statuses = {line.split(":")[0] for line in lines(edited, "need")}
    assert statuses == {"current"}


def test_only_the_event_that_took_a_word_out_is_credited(edited):
    """Of consecutive edits to one entry, a word is credited to the one that removed it (ogy-qm5g)."""
    zeppelin = [line for line in lines(edited, "zeppelin") if line.startswith("earlier:")]
    assert len(zeppelin) == 1
    assert "(event reworded)" in zeppelin[0]
    interim = [line for line in lines(edited, "interim") if line.startswith("earlier:")]
    assert len(interim) == 1
    assert "(event settled)" in interim[0]


def test_a_decision_search_is_not_credited_to_unrelated_events(edited):
    """The narrowing event is the only one that took the option out; the rewording events name no option."""
    hits = [line for line in lines(edited, "seven") if line.startswith(("earlier:", "removed part:"))]
    assert len(hits) == 1
    assert "(event narrowed)" in hits[0]


def test_answers_do_not_make_earlier_hits(root):
    """An answer's before and after content is the same for unchanged targets, so its paraphrase finds only the answer."""
    assert {line.split(":")[0] for line in lines(root, "reviewed option")} == {"answer"}


def test_a_word_that_survives_the_edit_is_not_credited_to_it(edited):
    """The whole query must stop matching at the event: `adjusted` kept every word, so it is never named (ogy-qm5g)."""
    for query in (("zeppelin",), ("obsolete", "zeppelin"), ("wording",), ("wording", "quiet")):
        named = [line for line in lines(edited, *query) if line.startswith(("earlier:", "removed part:"))]
        assert all("(event adjusted)" not in line for line in named), query
    assert any("(event reworded)" in line for line in lines(edited, "obsolete", "zeppelin"))
    assert not any("(event reworded)" in line for line in lines(edited, "wording"))
    assert any("(event settled)" in line for line in lines(edited, "wording"))
