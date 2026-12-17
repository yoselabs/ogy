"""Answer attribution and owner authority, shared by interaction and history boundaries."""

from __future__ import annotations

from typing import Literal

FLAG = "--by"  # Matches the durable event member and its diagnostics: one word at every boundary.
CHOICES = ("owner", "agent")
HINT = f"Answer recorded by agent; use {FLAG} owner to explicitly name the owner.\n"


def resolve(by_flag: str | None) -> Literal["owner", "agent"]:
    """Only an explicit owner flag credits the owner; omission credits the agent."""
    if by_flag == "owner":
        return "owner"
    if by_flag is None or by_flag == "agent":
        return "agent"
    message = "by must identify owner or agent at the interaction boundary"
    raise ValueError(message)


def hint(by_flag: str | None) -> str:
    return HINT if by_flag is None else ""


def validate_owner_delegation(by: str, delegated: object) -> None:
    """An owner answer cannot claim an agent's delegated authority."""
    if by == "owner" and delegated is not None:
        message = "owner answers cannot claim delegated authority"
        raise ValueError(message)
