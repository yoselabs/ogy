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


def test_schema_without_kind_lists_every_kind():
    """With no kind the schema view covers all kinds."""
    text = show_views.schema_view(None)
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


@pytest.mark.parametrize(
    "argv",
    [
        ["show"],
        ["show", "--view", "impact"],
        ["show", "--view", "diff"],
        ["show", "--view", "context", "a", "b"],
        ["show", "pain/x", ".", "--against", "HEAD"],
        ["show", "--view", "schema", "decision", ".", "extra"],
    ],
)
def test_views_refuse_wrong_arguments(argv, capsys):
    """Each view needs exactly its arguments; a missing or surplus one is a usage error (exit 2)."""
    with pytest.raises(SystemExit) as exited:
        run(argv)
    assert exited.value.code == 2
    capsys.readouterr()
