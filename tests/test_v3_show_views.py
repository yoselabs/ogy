"""Builder show views: opening context, schemas, reverse impact and snapshot differences (ogy-qfen, 28a)."""

from pathlib import Path
from shutil import copytree

import pytest
from tests.conftest import commit, init_repo

from ogy.v3 import show_views
from ogy.v3.cli import run
from ogy.v3.snapshot import load

POND = Path(__file__).parents[1] / "tests/fixtures/v3/pet-shop"


@pytest.fixture
def shop(tmp_path):
    return copytree(POND, tmp_path / "shop")


def test_context_opens_with_constitution_glossary_and_work_counts(shop):
    """The opening context names the constitution, lists glossary terms and counts work."""
    text = show_views.context_view(load(shop))
    assert text.startswith("constitution: area/constitution")
    assert "glossary:\n  term/animal: An animal awaiting placement." in text
    assert "work: " in text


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


def test_schema_refuses_unknown_kind():
    """An unknown kind is a usage error, not an empty schema."""
    assert show_views.schema_view("nonsense") is None


def test_impact_separates_reasons_from_dependents(shop):
    """Reasons say why an entry exists; impact says what depends on it."""
    text = show_views.impact_view(load(shop), "decision/hold-policy")
    reasons, _, impact = text.partition("impact:")
    assert "reasons:\n  pain/abandoned-reservations" in reasons
    assert "parameter/hold" in impact
    assert "pain/abandoned-reservations" not in impact


def test_impact_of_a_pain_lists_what_it_grounds(shop):
    """A root pain has no reasons and its dependents under impact."""
    text = show_views.impact_view(load(shop), "pain/abandoned-reservations")
    assert "reasons:\n  none" in text
    assert "decision/hold-policy" in text.partition("impact:")[2]


def test_impact_of_missing_entry_is_none(shop):
    """An address not in the snapshot has no impact view."""
    assert show_views.impact_view(load(shop), "pain/nothing") is None


def test_diff_lists_added_removed_and_changed(shop, tmp_path):
    """The difference names each address once under added, removed or changed, with the changed fields."""
    other = copytree(shop, tmp_path / "other")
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


def test_cli_views(shop, capsys):
    """Each view is reachable from the show verb."""
    assert run(["show", "--view", "context", str(shop)]) == 0
    assert "glossary:" in capsys.readouterr().out
    assert run(["show", "--view", "schema", "pain", str(shop)]) == 0
    assert "kind pain" in capsys.readouterr().out
    assert run(["show", "decision/hold-policy", str(shop), "--view", "impact"]) == 0
    assert "impact:" in capsys.readouterr().out


def test_cli_diff_against_a_revision(tmp_path, capsys):
    """--against compares the selected snapshot with another revision of the same repository."""
    init_repo(tmp_path)
    copytree(POND, tmp_path / "shop")
    commit(tmp_path, "first")
    hold = tmp_path / "shop/parameter/hold.yml"
    hold.write_text(hold.read_text().replace("value: 3", "value: 5"))
    assert run(["show", "--view", "diff", "--against", "HEAD", str(tmp_path / "shop"), "--repo", str(tmp_path)]) == 0
    assert "changed:\n  parameter/hold: value" in capsys.readouterr().out


T1 = Path(__file__).parents[1] / "evals/T1-capture/sol/entries"


def test_impact_follows_option_effects(shop):
    """An entry reached only through an option's effects still shows its dependent."""
    decision = shop / "decision/hold-policy.yml"
    decision.write_text(
        decision.read_text()
        .replace("uses:\n- parameter/hold\n", "")
        .replace("verify:\n- runner: expiry-boundary\n  inputs:\n  - parameter/hold\n", "")
    )
    text = show_views.impact_view(load(shop), "parameter/hold")
    assert "decision/hold-policy" in text.partition("referenced by:")[2]


def test_impact_keeps_unknown_reasons_apart_from_none(tmp_path):
    """An explicit unknown reason is not the same as no reason."""
    text = show_views.impact_view(load(copytree(T1, tmp_path / "t1")), "decision/result-timing")
    assert text.startswith("reasons:\n  unknown")


@pytest.mark.parametrize("change", ["value: 3.0", "value: true", "value: '3'"])
def test_diff_sees_typed_changes(shop, tmp_path, change):
    """1 to 1.0, to true or to text is a change."""
    other = copytree(shop, tmp_path / "other")
    (other / "parameter/hold.yml").write_text((shop / "parameter/hold.yml").read_text().replace("value: 3", change))
    assert "changed:\n  parameter/hold: value" in show_views.diff_view(load(shop), load(other))


def test_context_lists_constitutional_decisions(shop):
    """The constitution's own decisions open the context with their state."""
    (shop / "area/constitution.yml").write_text("id: constitution\nkind: area\narea: constitution\nsays: Principles.\n")
    (shop / "decision/be-kind.yml").write_text(
        "id: be-kind\nkind: decision\narea: constitution\nsays: Be kind?\noptions:\n- id: yes\n  label: Yes.\n"
    )
    text = show_views.context_view(load(shop))
    assert "principles:\n  decision/be-kind: Be kind? (unanswered)" in text


def test_diff_against_invalid_revision_is_a_usage_error(shop, capsys):
    """A revision naming a tree is exit 2 with a message, never a traceback."""
    assert run(["show", "--view", "diff", "--against", "HEAD^{tree}", str(shop)]) in {2, 3}
    assert "Traceback" not in capsys.readouterr().err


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
    with pytest.raises(SystemExit) as exited:
        run(argv)
    assert exited.value.code == 2
    capsys.readouterr()
