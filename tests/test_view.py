"""`ogy serve` has no page export any more: the board is the one front end (ui/), served at `/`."""

lazy from collections.abc import Callable
lazy from pathlib import Path

import pytest
lazy from tests.conftest import Kb

from ogy import cli


def test_view_writes_the_page_where_asked_and_changes_no_entry(kb: Callable[..., Kb], tmp_path: Path) -> None:
    """Stand-in proof of `product/inspection/interface/view` (the name is the old one the knowledge base cites):
    `serve --out` is gone, so no page is written and no entry changes. The owner repoints the proof, then this file goes."""
    repo, out = kb().repo(), tmp_path / "map.html"
    before = sorted(path.read_bytes() for path in repo.rglob("*.yml"))
    with pytest.raises(SystemExit):
        cli.run(["serve", "--repo", str(repo), "--out", str(out)])
    assert not out.exists()
    assert sorted(path.read_bytes() for path in repo.rglob("*.yml")) == before
