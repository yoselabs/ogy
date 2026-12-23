"""A fresh clone opens ready (decision/project-opens-ready): `.mcp.json` names ogy, and it answers from tracked files alone."""

import asyncio
import json
import os
from pathlib import Path
from shutil import copy2

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from git_porcelain import run_git
from tests.adapters.test_mcp_v3 import VERBS

REPO = Path(__file__).parents[2]
SERVER = ("ogy", "mcp")


def ogy_entry(root: Path) -> dict[str, object]:
    servers: dict[str, dict[str, object]] = json.loads((root / ".mcp.json").read_text())["mcpServers"]
    return servers["ogy"]


def test_mcp_json_is_tracked_and_starts_ogy_the_pinned_way() -> None:
    tracked = run_git(REPO, "ls-files", ".mcp.json", ambient=os.environ).split()
    assert tracked == [".mcp.json"]
    entry = ogy_entry(REPO)
    assert entry["command"] == "uv"
    args = entry["args"]
    assert isinstance(args, list)
    assert args[:3] == ["run", "--frozen", "--no-sync"] and tuple(args[-2:]) == SERVER


def test_a_clone_of_tracked_files_answers_the_tool_list(tmp_path: Path) -> None:
    clone = tmp_path / "clone"
    for name in run_git(REPO, "ls-files", ambient=os.environ).split("\n"):
        if name and (REPO / name).is_file():
            (clone / name).parent.mkdir(parents=True, exist_ok=True)
            copy2(REPO / name, clone / name)
    entry = ogy_entry(clone)
    # The one thing a clone lacks is the environment `just install` makes; the command is run as the entry names it.
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    env = {**os.environ, "TMPDIR": str(scratch), "UV_PROJECT_ENVIRONMENT": str(REPO / ".venv"), "MISE_TRUSTED_CONFIG_PATHS": str(clone)}

    async def session() -> set[str]:
        args = [str(arg) for arg in entry["args"]]  # type: ignore[attr-defined]
        transport = StdioTransport(command=str(entry["command"]), args=args, env=env, cwd=str(clone), keep_alive=False)
        async with Client(transport) as client:
            return {tool.name for tool in await client.list_tools()}

    assert asyncio.run(session()) == VERBS
