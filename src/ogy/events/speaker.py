from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Literal
from unicodedata import category, normalize

if TYPE_CHECKING:
    from collections.abc import Callable

    from ogy.entries.model import Record

FLAG = "--by"
CHOICES = ("owner", "agent")
NO_SESSION = "unknown"
NAME_LIMIT = 100
NAME_PUNCTUATION = frozenset(" .'\u2019-")
ROLE_WORDS = frozenset({*CHOICES, "nobody"})
HINT = f"Answer recorded by agent; use {FLAG} owner to record a person's answer.\n"


def resolve(by_flag: str | None) -> Literal["owner", "agent"]:
    if by_flag == "owner":
        return "owner"
    if by_flag is None or by_flag == "agent":
        return "agent"
    message = "by must identify owner or agent at the interaction boundary"
    raise ValueError(message)


def hint(by_flag: str | None) -> str:
    return HINT if by_flag is None else ""


def validate_owner_delegation(by: str, delegated: object) -> None:
    if by == "owner" and delegated is not None:
        message = "owner answers cannot claim delegated authority"
        raise ValueError(message)


def person_name(by: str, stated: str | None, configured: Callable[[], str | None]) -> str | None:
    if by != "owner":
        if stated is not None:
            message = f"a name records the person who answered: pass {FLAG} owner with --name"
            raise ValueError(message)
        return None
    name = plain_name((configured() if stated is None else stated) or "")
    if not name:
        message = "an answer records the person's name: set git config user.name or pass --name"
        raise ValueError(message)
    validate_name(by, name)
    return name


def plain_name(name: str) -> str:
    return " ".join(normalize("NFKC", name).split())


def validate_name(by: str, name: object) -> None:
    if by != "owner":
        message = "only a person's answer carries a name"
        raise ValueError(message)
    if isinstance(name, str) and "@" in name:
        message = "a name must not be an email address: pass the person's name with --name"
        raise ValueError(message)
    if not (
        isinstance(name, str)
        and name == plain_name(name)
        and len(name) <= NAME_LIMIT
        and all(category(char)[0] in "LM" or char.isdecimal() or char in NAME_PUNCTUATION for char in name)
        and any(category(char)[0] == "L" for char in name)
    ):
        message = f"a name is at most {NAME_LIMIT} letters, digits, spaces and . ' \u2019 - with a letter: pass it with --name"
        raise ValueError(message)
    words = "".join(" " if char in NAME_PUNCTUATION else char for char in name).casefold().split()
    if ROLE_WORDS.intersection(words):
        message = f"a name must not read as a role: {name}; pass the person's name with --name"
        raise ValueError(message)


def display_name(event: Record) -> str:
    return event.text("name") or event.text("by")


def person(event: Record, author: str | None) -> str:
    if event.has("name"):
        return event.text("name")
    agents = event.text("operation") == "answer" and event.text("by") == "agent"
    return "" if agents or author is None else " ".join(author.split())


def made_by(event: Record, author: str | None) -> str:
    if name := person(event, author):
        return name
    actor = "an agent" if event.text("by") == "agent" and event.text("operation") == "answer" else "someone"
    return f"{actor} {session}" if (session := in_session(event)) else actor


def in_session(event: Record) -> str:
    where = event.text("where")
    return "" if where == NO_SESSION else f"in session {where}"


def made_on(event: Record, author: str | None) -> str:
    at = datetime.fromisoformat(event.text("at"))
    day = f"{at.day} {at:%b}"
    return day if person(event, author) else f"{day} {at:%H:%M}"
