"""Answer attribution and owner authority, shared by interaction and history boundaries."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

if TYPE_CHECKING:
    from collections.abc import Callable

    from ogy.entries.model import Record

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


def person_name(by: str, stated: str | None, configured: Callable[[], str | None]) -> str | None:
    """The name a new answer records: none for an agent; for a person the stated one, else Git's, which is read only then."""
    if by != "owner":
        if stated is not None:
            message = f"a name records the person who answered: pass {FLAG} owner with --name"
            raise ValueError(message)
        return None
    name = (configured() if stated is None else stated) or ""
    if not name.strip():
        message = "an answer records the person's name: set git config user.name or pass --name"
        raise ValueError(message)
    validate_name(by, name.strip())
    return name.strip()


def validate_name(by: str, name: object) -> None:
    """A name belongs to a person's answer only, is one plain line, never an email address and never reads as a role."""
    if by != "owner":
        message = "only a person's answer carries a name"
        raise ValueError(message)
    if not isinstance(name, str) or not name.strip() or not name.isprintable() or "@" in name:
        message = "a name is one line of text without an email address: pass it with --name"
        raise ValueError(message)
    if name.casefold() in CHOICES or name.casefold().startswith("agent under "):
        message = f"a name must not read as a role: {name}; pass the person's name with --name"
        raise ValueError(message)


def display_name(event: Record) -> str:
    """Who an event is shown as made by: the person's recorded name, else the role (`owner` or `agent`)."""
    return event.text("name") or event.text("by")
