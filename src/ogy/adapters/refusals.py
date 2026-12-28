from __future__ import annotations

from a2effect import AppError

__all__ = ["NotFoundError", "RefusedError", "UsageRefusedError", "refusal"]


class UsageRefusedError(AppError):
    kind = "input"
    code = "usage"
    cli_exit_code = 2


class RefusedError(AppError):
    kind = "input"
    code = "refused"
    cli_exit_code = 3


class NotFoundError(AppError):
    kind = "input"
    code = "not_found"
    cli_exit_code = 4


def refusal(exit_code: int, text: str) -> AppError:
    kinds = {
        UsageRefusedError.cli_exit_code: UsageRefusedError,
        RefusedError.cli_exit_code: RefusedError,
        NotFoundError.cli_exit_code: NotFoundError,
    }
    return kinds[exit_code](text.removesuffix("\n"))
