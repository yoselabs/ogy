"""Count Git processes at the shared process boundary without loading v1."""

from typing import TypedDict, Unpack
lazy from collections.abc import Mapping
lazy from pathlib import Path

from git_porcelain import RealRepo
lazy import pytest
lazy from git_porcelain.real import Done


class TryRun(TypedDict, total=False, closed=True):
    """The keyword options of `RealRepo.try_run`."""

    pin: bool
    stdin: str | None
    env: Mapping[str, str] | None
    timeout: float | None


def _spawned(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, ...]]:
    seen: list[tuple[str, ...]] = []
    real = RealRepo.try_run

    def counting(self: RealRepo, cwd: Path, *args: str, **kwargs: Unpack[TryRun]) -> Done:
        seen.append(args)
        return real(self, cwd, *args, **kwargs)

    monkeypatch.setattr(RealRepo, "try_run", counting)
    return seen
