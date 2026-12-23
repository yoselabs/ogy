"""A verb that cannot answer: the text it would have printed, as a typed error.

The exit code is the CLI's: 2 usage, 3 refused, 4 not found.

The CLI prints the message on stderr and exits with `cli_exit_code`; an MCP tool answers it as a tool error.
"""

from __future__ import annotations

from a2effect import AppError

__all__ = ["NotFoundError", "RefusedError", "UsageRefusedError", "refusal"]


class UsageRefusedError(AppError):
    """The call is malformed: a flag that does not go with another, a missing argument (exit 2)."""

    kind = "input"
    code = "usage"
    cli_exit_code = 2


class RefusedError(AppError):
    """The call is well formed but the repository or base cannot serve it (exit 3)."""

    kind = "input"
    code = "refused"
    cli_exit_code = 3


class NotFoundError(AppError):
    """The named entry is not there (exit 4)."""

    kind = "input"
    code = "not_found"
    cli_exit_code = 4


def refusal(exit_code: int, text: str) -> AppError:
    """The error for a verb that ended with `exit_code` (2 to 4) and printed `text`."""
    kinds = {
        UsageRefusedError.cli_exit_code: UsageRefusedError,
        RefusedError.cli_exit_code: RefusedError,
        NotFoundError.cli_exit_code: NotFoundError,
    }
    return kinds[exit_code](text.removesuffix("\n"))
