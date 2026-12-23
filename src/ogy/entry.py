"""The console entry: the v3 CLI, with `ogy mcp` serving the v3 tools over stdio."""

import sys
lazy from collections.abc import Sequence

from ogy.adapters import cli, mcp_server


def main(argv: Sequence[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else list(argv)
    if args == ["mcp"]:
        mcp_server.main()
        return 0
    return cli.run(args)
