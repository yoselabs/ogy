"""Builder show views: opening context, schemas, reverse impact and snapshot differences (ogy-qfen, 28a)."""

from dataclasses import replace
from pathlib import Path
from shutil import copytree

import pytest
from tests.conftest import commit, init_repo
from tests.review.test_v3_receipts import granted_shop
from tests.v3_records import record_answer, tomorrow, write_answer

from ogy.adapters.cli import run
from ogy.entries.model import KINDS, EffectiveAnswer, Record
from ogy.show import show_views
from ogy.show.kind_example import LIMIT
from ogy.storage.snapshot import load

POND = Path(__file__).parents[2] / "tests/fixtures/v3/pet-shop/entries"


@pytest.fixture
def shop(tmp_path):
    return copytree(POND, tmp_path / "shop" / "entries")


def impact_text(snapshot, address):
    text = show_views.impact_view(snapshot, address)
    assert text is not None
    return text


def test_context_opens_with_constitution_glossary_and_work_counts(shop):
    """The opening context names the constitution, lists glossary terms and counts work."""
    text = show_views.context_view(load(shop))
    assert text.startswith("constitution: area/constitution")
    assert "glossary:\n  term/animal: An animal awaiting placement. (avoid: stock)" in text
    assert "work (counts overlap): hole: 0, to ask: 0, waiting: 1" in text


PROJECT = Path(__file__).resolve().parents[2]


def test_schema_lists_a_kinds_fields_and_nested_shapes():
    """A kind's schema prints common and own fields, then the nested shapes it names."""
    text = show_views.schema_view("decision")
    assert "kind decision" in text
    assert "  says: text" in text
    assert "  options: list:Option" in text
    assert "shape Option" in text
    assert "kind pain" not in text


def test_schema_all_lists_every_kind():
    """`all` covers every kind."""
    text = show_views.schema_view("all")
    assert all(f"kind {kind}" in text for kind in ("pain", "decision", "flow", "parameter"))


def test_impact_separates_reasons_from_dependents(shop):
    """Reasons say why an entry exists; impact says what depends on it."""
    text = impact_text(load(shop), "decision/hold-policy")
    reasons, _, impact = text.partition("impact:")
    assert "reasons:\n  pain/abandoned-reservations" in reasons
    assert "parameter/hold" in impact
    assert "pain/abandoned-reservations" not in impact


def test_impact_of_a_pain_lists_what_it_grounds(shop):
    """A root pain has no reasons and its dependents under impact."""
    text = impact_text(load(shop), "pain/abandoned-reservations")
    assert "reasons:\n  none" in text
    assert "decision/hold-policy" in text.partition("impact:")[2]


def test_impact_of_missing_entry_is_none(shop):
    """An address not in the snapshot has no impact view."""
    assert show_views.impact_view(load(shop), "pain/nothing") is None


def test_diff_lists_added_removed_and_changed(shop, tmp_path):
    """The difference names each address once under added, removed or changed, with the changed fields."""
    other = copytree(shop, tmp_path / "other" / "entries")
    (other / "pain/abandoned-reservations.yml").unlink()
    (other / "parameter/hold.yml").write_text((shop / "parameter/hold.yml").read_text().replace("value: 3", "value: 5"))
    (other / "pain/lonely.yml").write_text("id: lonely\nkind: pain\narea: shop\nsays: Alone.\nwanted: Company.\n")
    text = show_views.diff_view(load(shop), load(other))
    assert "added:\n  pain/lonely" in text
    assert "removed:\n  pain/abandoned-reservations" in text
    assert "changed:\n  parameter/hold: value" in text


def test_diff_of_equal_snapshots_says_so(shop):
    """No difference prints an explicit none."""
    assert "no differences" in show_views.diff_view(load(shop), load(shop))


def test_diff_names_an_answer_recorded_between_two_snapshots():
    """Snapshots whose entries are equal but whose answers differ print the answer under added, then removed in reverse (ogy-qvli)."""
    before = granted_shop()
    after = granted_shop()
    record_answer(after, "decision/policy", "three", identity="selected", pending=True)
    forward = show_views.diff_view(before, after)
    assert "no differences" not in forward
    assert f"answers added:\n  selected: decision/policy -> three [postponed until {tomorrow()}T00:00:00+00:00]" in forward
    words = f"postponed until {tomorrow()}T00:00:00+00:00"
    assert f"answers removed:\n  selected: decision/policy -> three [{words}]" in show_views.diff_view(after, before)
    assert "no differences" in show_views.diff_view(after, after)


def test_diff_names_an_answer_whose_state_changed():
    """The same answer pending in one snapshot and effective in the other is one change, not an add and a remove."""
    before = granted_shop()
    after = granted_shop()
    record_answer(before, "decision/policy", "three", identity="selected", pending=True)
    record_answer(after, "decision/policy", "three", identity="selected")
    text = show_views.diff_view(before, after)
    words = f"postponed until {tomorrow()}T00:00:00+00:00"
    assert f"answers changed:\n  selected: decision/policy -> three [{words}] -> [effective]" in text
    assert "answers added" not in text
    assert "answers removed" not in text


def test_cli_views(shop, capsys):
    """Each view is reachable from the show verb."""
    assert run(["show", "term/animal", str(shop)]) == 0
    seen = capsys.readouterr().out.split("Entry fingerprint: ", 1)[1].splitlines()[0]
    assert run(["show", "--view", "context", str(shop)]) == 0
    context = capsys.readouterr().out
    assert "glossary:" in context
    assert f"    Entry fingerprint: {seen}" in context
    assert run(["show", "--view", "schema", "pain", str(shop)]) == 0
    assert "kind pain" in capsys.readouterr().out
    assert run(["show", "decision/hold-policy", str(shop), "--view", "impact"]) == 0
    assert "impact:" in capsys.readouterr().out


def test_cli_diff_against_a_revision(tmp_path, capsys):
    """--against compares the selected snapshot with another revision of the same repository."""
    init_repo(tmp_path)
    copytree(POND, tmp_path / "shop" / "entries")
    commit(tmp_path, "first")
    hold = tmp_path / "shop/entries/parameter/hold.yml"
    hold.write_text(hold.read_text().replace("value: 3", "value: 5"))
    assert run(["show", "--view", "diff", "--against", "HEAD", str(tmp_path / "shop"), "--repo", str(tmp_path)]) == 0
    assert "changed:\n  parameter/hold: value" in capsys.readouterr().out


T1 = Path(__file__).parents[2] / "evals/T1-capture/sol/entries"


def test_impact_follows_option_effects(shop):
    """An entry reached only through an option's effects still shows its dependent."""
    decision = shop / "decision/hold-policy.yml"
    decision.write_text(
        decision.read_text()
        .replace("uses:\n- parameter/hold\n", "")
        .replace("verify:\n- runner: expiry-boundary\n  inputs:\n  - parameter/hold\n", "")
    )
    text = impact_text(load(shop), "parameter/hold")
    assert "decision/hold-policy" in text.partition("referenced by:")[2]


def test_impact_marks_each_option_reference_proposed_or_effective(shop):
    """An unanswered decision's options are proposed; once answered, the chosen option's references are effective (ogy-sdbi)."""
    before = impact_text(load(shop), "parameter/hold")
    assert "decision/hold-policy (options/short.sets.parameter/hold) [proposed: short]" in before
    assert "decision/hold-policy (options/long.sets.parameter/hold) [proposed: long]" in before
    snapshot = load(shop)
    record_answer(snapshot, "decision/hold-policy", "short")
    after = impact_text(snapshot, "parameter/hold")
    assert "decision/hold-policy (sets.parameter/hold) [effective: short]" in after
    assert "[proposed: short]" not in after
    assert "decision/hold-policy (uses[0])" in after.partition("referenced by:")[2]
    assert "direct references only" in after


def test_impact_of_an_area_does_not_list_every_member(shop):
    """Implicit area links are counted, not listed, so an area's impact names only what really references it (ogy-sdbi)."""
    text = impact_text(load(shop), "area/shop")
    assert "term/animal" not in text
    assert "implicit area members: 7" in text


def test_impact_keeps_unknown_reasons_apart_from_none(tmp_path):
    """An explicit unknown reason is not the same as no reason."""
    text = impact_text(load(copytree(T1, tmp_path / "t1" / "entries")), "decision/result-timing")
    assert text.startswith("reasons:\n  unknown")


@pytest.mark.parametrize("change", ["value: 3.0", "value: true", "value: '3'"])
def test_diff_sees_typed_changes(shop, tmp_path, change):
    """1 to 1.0, to true or to text is a change."""
    other = copytree(shop, tmp_path / "other" / "entries")
    (other / "parameter/hold.yml").write_text((shop / "parameter/hold.yml").read_text().replace("value: 3", change))
    assert "changed:\n  parameter/hold: value" in show_views.diff_view(load(shop), load(other))


@pytest.fixture
def principle_shop(shop):
    (shop / "area/constitution.yml").write_text("id: constitution\nkind: area\narea: constitution\nsays: Principles.\n")
    (shop / "decision/be-kind.yml").write_text(
        "id: be-kind\nkind: decision\narea: constitution\nsays: Be kind?\noptions:\n- id: yes\n  label: Yes.\n- id: no\n  label: No.\n"
    )
    return shop


@pytest.fixture
def effective_pending_principle_shop(principle_shop):
    write_answer(principle_shop, "decision/be-kind", "yes", identity="effective-kindness")
    write_answer(principle_shop, "decision/be-kind", "no", identity="pending-kindness", pending=True)
    return principle_shop


def test_context_lists_constitutional_decisions(principle_shop, capsys):
    """The constitution's own decisions open the context with their state."""
    shop = principle_shop
    assert run(["show", "--view", "context", str(shop)]) == 0
    text = capsys.readouterr().out
    assert "principles:\n  decision/be-kind: Be kind? (unanswered; agreed by nobody yet (proposal only))" in text
    for address in ("area/constitution", "decision/be-kind", "term/animal"):
        assert run(["show", address, str(shop)]) == 0
        seen = capsys.readouterr().out.split("Entry fingerprint: ", 1)[1].splitlines()[0]
        assert f"Entry fingerprint: {seen}" in text


def test_context_lists_effective_and_pending_principle(effective_pending_principle_shop, capsys):
    assert run(["show", "--view", "context", str(effective_pending_principle_shop)]) == 0
    words = f"postponed until {tomorrow()}T00:00:00+00:00"
    assert f"decision/be-kind: Be kind? (Yes.; {words}: No.; agreed by owner, owner ({words}))" in capsys.readouterr().out


def test_diff_against_invalid_revision_is_a_usage_error(shop, capsys):
    """A revision naming a tree is exit 2 with a message, never a traceback."""
    assert run(["show", "--view", "diff", "--against", "HEAD^{tree}", str(shop)]) == 2
    assert capsys.readouterr().err


@pytest.mark.parametrize(
    "argv",
    [
        ["show"],
        ["show", "--view", "impact"],
        ["show", "--view", "diff"],
        ["show", "--view", "context", "a", "b"],
        ["show", "pain/x", ".", "--against", "HEAD"],
        ["show", "--view", "schema", "decision", ".", "extra"],
        ["show", "--view", "schema", "nonsense", "."],
        ["show", "--view", "schema", "."],
        ["show", "--view", "impact", "", "."],
        ["show", "--view", "diff", "--against", "", "."],
    ],
)
def test_views_refuse_wrong_arguments(argv, capsys):
    """Each view needs exactly its arguments; a missing or surplus one is a usage error (exit 2)."""
    assert run(argv) == 2
    capsys.readouterr()


def test_schema_reads_no_snapshot(tmp_path, capsys):
    """The schema view works where the base is corrupt or absent."""
    (tmp_path / "pain").mkdir()
    (tmp_path / "pain/broken.yml").write_text("not: valid")
    assert run(["show", "--view", "schema", "pain", str(tmp_path)]) == 0
    assert "kind pain" in capsys.readouterr().out


def test_impact_of_missing_entry_exits_4(shop, capsys):
    """Impact of an address the snapshot lacks is not found (exit 4)."""
    assert run(["show", "--view", "impact", "pain/nothing", str(shop)]) == 4
    assert "not found: pain/nothing" in capsys.readouterr().err


def test_impact_keeps_unknown_in_a_mixed_reason_list(shop):
    """An unknown listed beside a resolved reason still shows."""
    parameter = shop / "parameter/hold.yml"
    parameter.write_text(parameter.read_text().replace("- decision/hold-policy", "- decision/hold-policy\n- unknown"))
    assert "  unknown" in impact_text(load(shop), "parameter/hold")


def test_views_leave_the_tree_unchanged(shop, capsys):
    """Show is read-only: no file changes under any view."""
    before = {path: path.read_bytes() for path in shop.rglob("*") if path.is_file()}
    for argv in (
        ["--view", "context", str(shop)],
        ["--view", "impact", "decision/hold-policy", str(shop)],
        ["decision/hold-policy", str(shop)],
    ):
        assert run(["show", *argv]) == 0
    capsys.readouterr()
    assert before == {path: path.read_bytes() for path in shop.rglob("*") if path.is_file()}


@pytest.fixture
def nested_effect_shop(shop):
    decision = shop / "decision/hold-policy.yml"
    decision.write_text(
        decision.read_text().replace(
            "    parameter/hold:\n      value: 3\n      unit: calendar days\n",
            "    term/animal:\n      facts:\n        contact:\n          source: actor/clerk\n",
            1,
        )
    )
    return shop


def test_impact_names_the_decision_that_owns_a_nested_effect(nested_effect_shop):
    """An option effect on another entry's part is attributed to its decision, not to the part's owner."""
    snapshot = load(nested_effect_shop)
    text = impact_text(snapshot, "actor/clerk")
    assert "decision/hold-policy" in text.partition("referenced by:")[2]


def test_context_shows_an_effective_choice_without_a_label():
    """The option id stands in for a missing label; the state is never unanswered while an effective answer exists."""
    snapshot = load(POND)
    snapshot.answers = (EffectiveAnswer("a1", "decision/hold-policy", Record({"id": "short"})),)
    snapshot.context = replace(snapshot.context, constitution="area/shop")
    assert "decision/hold-policy: How long should the shop hold an animal? (short; agreed by unknown)" in show_views.context_view(snapshot)


def test_context_lists_every_effective_choice_in_a_stable_order():
    """Partly superseded answers can both survive; neither hides the other and the order does not depend on arrival."""
    texts = set()
    for ids in (("first", "second"), ("second", "first")):
        snapshot = load(POND)
        snapshot.answers = tuple(EffectiveAnswer(f"a-{name}", "decision/hold-policy", Record({"id": name})) for name in ids)
        snapshot.context = replace(snapshot.context, constitution="area/shop")
        texts.add(show_views.context_view(snapshot))
    assert len(texts) == 1
    assert "(first; second; agreed by unknown, unknown)" in texts.pop()


def test_schema_with_an_explicit_revision_is_validated(tmp_path, capsys):
    """Any explicit --rev or --repo loads the snapshot, even `--rev .`; only the bare schema needs none."""
    init_repo(tmp_path)
    copytree(POND, tmp_path / "shop" / "entries")
    commit(tmp_path, "first")
    where = ["--repo", str(tmp_path)]
    for rev in (["--rev", "no-such-revision"], ["--rev=no-such-revision"]):
        assert run(["show", "--view", "schema", "pain", str(tmp_path / "shop"), *where, *rev]) == 3
        assert "kind pain" not in capsys.readouterr().err
    for rev in (["--rev", "."], ["--rev=."], ["--rev", "HEAD"]):
        assert run(["show", "--view", "schema", "pain", str(tmp_path / "shop"), *where, *rev]) == 0
        assert "kind pain" in capsys.readouterr().out
    assert run(["show", "--view", "schema", "pain", str(tmp_path / "missing"), "--rev", "."]) != 0
    assert "kind pain" not in capsys.readouterr().out


def test_impact_does_not_ground_a_decision_on_itself_through_a_nested_reason(shop):
    """A reason inside an option effect is a reference to the target, not a ground of the decision that holds the option."""
    decision = shop / "decision/hold-policy.yml"
    decision.write_text(
        decision.read_text().replace(
            "    parameter/hold:\n      value: 3\n",
            "    parameter/hold:\n      value: 3\n      because: [decision/hold-policy]\n",
            1,
        )
    )
    snapshot = load(shop)
    assert not snapshot.errors
    text = impact_text(snapshot, "decision/hold-policy")
    assert "decision/hold-policy" not in text.partition("grounds:")[2].partition("referenced by:")[0]
    assert "decision/hold-policy (" in text.partition("referenced by:")[2]


@pytest.mark.parametrize(
    ("reason", "target"), [("decision/hold-policy#options/short", "decision/hold-policy"), ("actor/clerk", "actor/clerk")]
)
def test_impact_grounds_only_on_a_valid_whole_entry_reason(shop, reason, target):
    """A qualified or wrong-kind reason is a reference the checker refuses, so it does not ground the entry."""
    hold = shop / "parameter/hold.yml"
    hold.write_text(hold.read_text().replace("- decision/hold-policy", f"- {reason}"))
    snapshot = load(shop)
    assert not snapshot.errors
    out = impact_text(snapshot, target)
    assert "parameter/hold" not in out.partition("grounds:")[2].partition("referenced by:")[0]


@pytest.mark.parametrize("kind", sorted(KINDS))
def test_schema_of_a_kind_ends_with_an_entry_read_from_the_shipped_fixture(kind):
    """ogy-dbmy5: the example is the fixture's own entry, the one copy; `all` shows none."""
    fixture = min((PROJECT / "tests/fixtures/v3/tool-library/entries" / kind).glob("*.yml"))
    text = show_views.schema_view(kind)
    example = text.partition("example (from")[2]
    assert f"tool-library/{kind}/{fixture.name})" in example
    shown = [line[2:] for line in example.splitlines()[1:] if line.startswith("  ")]
    expected = fixture.read_text(encoding="utf-8").splitlines()
    assert shown == (expected if len(expected) <= LIMIT else [*expected[: LIMIT - 1], f"# ... {len(expected) - LIMIT + 1} more lines"])
    assert "example (from" not in show_views.schema_view("all")
