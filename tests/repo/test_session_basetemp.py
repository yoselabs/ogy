"""A session's temporary root is its own, not the shared numbered one (ogy-ujz27)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from tests.session_basetemp import PREFIX

if TYPE_CHECKING:
    import pytest


def test_the_session_root_is_private(tmp_path_factory: pytest.TempPathFactory) -> None:
    base = tmp_path_factory.getbasetemp()
    owners = [folder for folder in (base, *base.parents) if folder.name.startswith(PREFIX)]
    assert owners, f"{base} is inside no session-owned root"
    assert "pytest-of-" not in str(base)
