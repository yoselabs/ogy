from __future__ import annotations

lazy from pathlib import Path

lazy from fastmcp import FastMCP

from ogy.adapters.cli import app
from ogy.adapters.verb_run import PinnedTarget, Target

__all__ = ["build_v3", "main"]


def build_v3(repo: Path | None = None) -> FastMCP:
    declared = app()
    if repo is None:
        return declared.build_server(shared=Target)
    return declared.build_server(shared=PinnedTarget(repo=repo.resolve(), rev="."), strict_input_validation=True)


def main() -> None:
    build_v3().run("stdio")


if __name__ == "__main__":
    main()
