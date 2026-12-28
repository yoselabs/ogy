from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.effective.links import Finding
from ogy.entries.rules import Rule

if TYPE_CHECKING:
    from ogy.storage.snapshot import Snapshot


def check_base_files(snapshot: Snapshot) -> list[Finding]:
    strays = [
        Finding(
            Rule.STRAY_FILE,
            name,
            f"{name} is in the base but is not base.yml, an entry or history; a base holds one copy of the knowledge only",
            occurrence=("stray-file", name),
            snapshot=snapshot.context,
        )
        for name in snapshot.stray_files
    ]
    if not snapshot.mcp_problem:
        return strays
    mcp = Finding(
        Rule.MCP_ENTRY,
        ".mcp.json",
        f"{snapshot.mcp_problem}, so a fresh clone cannot start ogy",
        occurrence=("mcp-entry",),
        snapshot=snapshot.context,
    )
    return [*strays, mcp]
