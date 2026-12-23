"""The v3 MCP adapter: the CLI's verbs served as tools over stdio, or pinned to a repository over HTTP."""

from __future__ import annotations

lazy from pathlib import Path

lazy from fastmcp import FastMCP

from ogy.adapters.cli import app
from ogy.adapters.verb_run import PinnedTarget, Target

__all__ = ["build_v3", "main"]


def build_v3(repo: Path | None = None) -> FastMCP:
    """One tool per verb the CLI shares with MCP. Stdio tools name their own repository and revision. HTTP tools are pinned to `repo`:
    they take no repo or rev (a call that sends one is refused), and `directory` and a batch file stay inside it."""
    declared = app()
    if repo is None:
        return declared.build_server(shared=Target)
    return declared.build_server(shared=PinnedTarget(repo=repo.resolve(), rev="."), strict_input_validation=True)


def main() -> None:
    """Serve the v3 tools over stdio."""
    build_v3().run("stdio")


if __name__ == "__main__":
    main()
