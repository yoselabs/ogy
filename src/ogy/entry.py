import sys
lazy from collections.abc import Sequence

from ogy.adapters import cli
lazy from ogy.adapters import mcp_server


def main(argv: Sequence[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else list(argv)
    if args == ["mcp"]:
        mcp_server.main()
        return 0
    return cli.run(args)
