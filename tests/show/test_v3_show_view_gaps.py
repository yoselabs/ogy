import asyncio
import re
from pathlib import Path
from shutil import copytree

import pytest
from tests.adapters.test_mcp_v3 import PET_SHOP, build_v3, pinned_repo
from tests.conftest import commit, init_repo
from tests.mcp_calls import refused
from tests.v3_records import tomorrow, write_answer

from ogy.adapters.cli import run
from ogy.show import show_views
from ogy.storage.snapshot import load

GOLDENS = Path(__file__).parents[1] / "golden/v3-views"
SHOP = ["show", "--view"]
VIEWS = {
    "entry": ["show", "decision/hold-policy"],
    "context": [*SHOP, "context"],
    "schema": [*SHOP, "schema", "decision"],
    "schema-all": [*SHOP, "schema", "all"],
    "impact": [*SHOP, "impact", "decision/hold-policy"],
    "impact-area": [*SHOP, "impact", "area/shop"],
    "diff": [*SHOP, "diff", "--against", "HEAD"],
    "readback": [*SHOP, "readback"],
}


@pytest.fixture
def base(tmp_path: Path) -> Path:
    (tmp_path / "repo").mkdir()
    repo = init_repo(tmp_path / "repo")
    copytree(PET_SHOP / "entries", repo / "shop" / "entries")
    write_answer(repo / "shop" / "entries", "decision/hold-policy", "short", identity="chosen", synthetic=True)
    commit(repo, "the shop")
    hold = repo / "shop/entries/parameter/hold.yml"
    hold.write_text(hold.read_text().replace("value: 3", "value: 5"))
    return repo


def shown(base: Path, view: str, capsys: pytest.CaptureFixture[str]) -> str:
    assert run([*VIEWS[view], str(base / "shop" / "entries"), "--repo", str(base)]) == 0
    return re.sub(r"(# since: )[0-9a-f]{40}", r"\1@REV@", capsys.readouterr().out)


@pytest.mark.parametrize("view", VIEWS)
def test_every_view_prints_its_golden_bytes(base, capsys, view):
    assert shown(base, view, capsys) == (GOLDENS / f"{view}.txt").read_text()


@pytest.mark.parametrize("view", VIEWS)
def test_every_view_answers_alike_over_mcp(base, capsys, view):
    argv = VIEWS[view]
    arguments: dict[str, object] = {"directory": "shop/entries"}
    if argv[0] == "show" and argv[1] != "--view":
        arguments["address"] = argv[1]
    else:
        arguments["view"] = argv[2]
        rest = argv[3:]
        if rest and rest[0] == "--against":
            arguments["against"] = rest[1]
        elif rest:
            arguments["address"] = rest[0]
    answered = asyncio.run(build_v3(base).call_tool("show", arguments)).structured_content
    assert answered is not None
    assert answered["exit_code"] == 0
    assert re.sub(r"(# since: )[0-9a-f]{40}", r"\1@REV@", str(answered["output"])) + "\n" == shown(base, view, capsys)


def test_directory_views_default_to_the_pinned_repository_when_nothing_is_named(tmp_path):
    home = pinned_repo(tmp_path)
    copytree(PET_SHOP / "entries", home / "entries")
    commit(home, "base")
    server = build_v3(home)
    for view, text in (("context", "glossary:"), ("readback", "Recorded today:")):
        answered = asyncio.run(server.call_tool("show", {"view": view})).structured_content
        assert answered is not None
        assert text in str(answered["output"])
    assert asyncio.run(refused(server, "show", {"view": "diff"})).endswith("--against belongs to --view diff, which needs a revision")


def test_views_do_not_depend_on_the_order_entries_arrive_in(base):
    snapshot = load(base / "shop" / "entries")
    flipped = load(base / "shop" / "entries")
    flipped.entries = dict(reversed(snapshot.entries.items()))
    assert show_views.context_view(flipped) == show_views.context_view(snapshot)
    for address in ("decision/hold-policy", "area/shop", "actor/clerk"):
        assert show_views.impact_view(flipped, address) == show_views.impact_view(snapshot, address)
    assert show_views.diff_view(flipped, snapshot) == show_views.diff_view(snapshot, snapshot)


def test_context_names_pending_options_by_id_when_they_have_no_label(tmp_path, capsys):
    root = copytree(PET_SHOP / "entries", tmp_path / "shop" / "entries")
    (root / "area/constitution.yml").write_text("id: constitution\nkind: area\narea: constitution\nsays: Principles.\n")
    (root / "decision/be-kind.yml").write_text(
        "id: be-kind\nkind: decision\narea: constitution\nsays: Be kind?\noptions:\n- id: yes\n- id: no\n"
    )
    write_answer(root, "decision/be-kind", "yes", identity="effective-kindness")
    write_answer(root, "decision/be-kind", "no", identity="pending-kindness", pending=True)
    assert run(["show", "--view", "context", str(root)]) == 0
    assert f"decision/be-kind: Be kind? (postponed until {tomorrow()}T00:00:00+00:00: no; yes; agreed by " in capsys.readouterr().out


@pytest.mark.parametrize(
    ("reason", "target"), [("decision/hold-policy#options/short", "decision/hold-policy"), ("actor/clerk", "actor/clerk")]
)
def test_impact_lists_a_qualified_or_wrong_kind_reason_under_referenced_by(base, reason, target):
    hold = base / "shop/entries/parameter/hold.yml"
    hold.write_text(hold.read_text().replace("- decision/hold-policy", f"- {reason}"))
    text = show_views.impact_view(load(base / "shop" / "entries"), target)
    assert text is not None
    assert "parameter/hold (because[0])" in text.partition("referenced by:")[2]
    assert "parameter/hold" not in text.partition("grounds:")[2].partition("referenced by:")[0]


def test_a_standalone_current_revision_validates_the_schema_without_repo(base, monkeypatch, capsys):
    monkeypatch.chdir(base)
    assert run([*SHOP, "schema", "pain", "shop/entries", "--rev", "."]) == 0
    assert "kind pain" in capsys.readouterr().out
    (base / "shop/entries/pain/broken.yml").write_text("not: valid")
    assert run([*SHOP, "schema", "pain", "shop/entries", "--rev=."]) == 3
    assert "kind pain" not in capsys.readouterr().err
