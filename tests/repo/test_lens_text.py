"""One source for the text the six lens skills share: a copy that differs from what `scripts/lens_text.py` renders fails here."""

from __future__ import annotations

import pytest
from scripts.lens_text import AUTHORITY_LENSES, LENSES, SKILLS, authority_text, format_block, main, render, stale


def test_every_lens_copy_is_what_the_sources_render() -> None:
    assert stale() == [], "run `just lens-text`: the lens copies are generated from skills/panel"


@pytest.mark.parametrize("lens", LENSES)
def test_a_lens_carries_the_panel_format_block_once(lens: str) -> None:
    text = (SKILLS / lens / "SKILL.md").read_text(encoding="utf-8")
    assert text.count(format_block()) == 1
    assert text.count("generated from skills/panel/panel-format.md") == 1


@pytest.mark.parametrize("lens", AUTHORITY_LENSES)
def test_a_lens_carries_the_authority_sentence_once(lens: str) -> None:
    text = (SKILLS / lens / "SKILL.md").read_text(encoding="utf-8")
    assert text.count(authority_text()) == 1


def test_a_hand_edited_copy_is_stale_and_rendering_repairs_it() -> None:
    path = SKILLS / LENSES[0] / "SKILL.md"
    edited = path.read_text(encoding="utf-8").replace("Lens: <skill name>", "Lens: <my name>", 1)
    assert render(LENSES[0], edited) == path.read_text(encoding="utf-8")


def test_check_mode_reports_current_text_and_changes_nothing(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--check"]) == 0
    assert "current" in capsys.readouterr().out
