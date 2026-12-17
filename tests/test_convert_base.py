"""`--base`: the converted base written as v3 files, read back by v3, its check equal to the in-memory one."""

from __future__ import annotations

lazy from pathlib import Path

import pytest
from tests.test_convert_answers import history, kb

from ogy.convert import convert_kb
from ogy.convert.base import render_saved, write_base
from ogy.convert.validation import check_findings
from ogy.v3.snapshot import load


def test_the_saved_base_loads_with_its_answers_and_checks_like_the_conversion(tmp_path: Path) -> None:
    conversion = convert_kb(kb(tmp_path / "kb"), history=history())
    saved = write_base(conversion, tmp_path / "base")
    assert saved.load_errors == ()
    assert saved.findings == check_findings(conversion)
    loaded = load(tmp_path / "base" / "entries")
    assert set(loaded.entries) == set(conversion.entries)
    assert set(loaded.history.events) == set(conversion.events) and conversion.events
    assert (tmp_path / "base" / "base.yml").is_file()


def test_the_summary_says_equal_or_differ(tmp_path: Path) -> None:
    conversion = convert_kb(kb(tmp_path / "kb"), history=history())
    saved = write_base(conversion, tmp_path / "base")
    assert render_saved(saved, saved.findings)[-1].endswith("(equal)")
    assert render_saved(saved, {"KNOWN_REASON": 1})[-1].endswith("(DIFFER)")


@pytest.mark.parametrize("filled", ["folder", "file"])
def test_a_base_is_never_written_into_something_that_is_there(tmp_path: Path, filled: str) -> None:
    conversion = convert_kb(kb(tmp_path / "kb"), history=history())
    target = tmp_path / "base"
    if filled == "folder":
        target.mkdir()
        (target / "keep.txt").write_text("mine")
    else:
        target.write_text("mine")
    with pytest.raises(ValueError, match="new or empty folder"):
        write_base(conversion, target)
    assert (target / "keep.txt").read_text() == "mine" if filled == "folder" else target.read_text() == "mine"


def test_an_empty_existing_folder_is_accepted(tmp_path: Path) -> None:
    conversion = convert_kb(kb(tmp_path / "kb"), history=history())
    (tmp_path / "base").mkdir()
    assert write_base(conversion, tmp_path / "base").load_errors == ()
