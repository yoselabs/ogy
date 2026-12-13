"""What the `edit` agent hook says right after a tool edited a file (`ogy agent-hook edit`, PostToolUse in Claude Code and Codex): the
code citations the edit broke, with the place each one went to, so the agent learns while it still holds the change in mind rather
than at the commit check (`ogy check --base`, the backstop).

The hook only reads, as `ogy work` does, and its search is the same one (`ogy.movedwork`): a citation has the same answer here and
there. Of what is gone it says what concerns the edit: a citation into an edited file, or one whose proposed place is in an edited
file (the code moved there). An exact move is said as one, `ogy stamp` applies it. An edit of a file in no language ast-grep reads
and outside the knowledge base ends the hook at once. The agents take the answer as the JSON they read for added context. A
repository ogy cannot read says nothing: a hook never breaks a session.

Built here: decision software/checks/decision/moved-citation-found, answered repoint-exact.
"""

import json
import re
from typing import TYPE_CHECKING

from any_file import resolve_within

from ogy import astgrep, built, moved, movedwork
from ogy.receipts import Status, link_of, sourced, what
from ogy.verdict import RefusalError

if TYPE_CHECKING:
    from pathlib import Path

    from ogy.target import Target

UNREADABLE = (RefusalError, OSError, ValueError)
_PATCH = re.compile(r"^\*\*\* (?:Update File|Add File|Delete File|Move to): (.+)$", re.MULTILINE)
_PATHS = ("file_path", "path", "notebook_path")


def _strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for item in value.values() for text in _strings(item)]
    return [text for item in value for text in _strings(item)] if isinstance(value, list) else []


def edited(payload: str, repo: Path) -> list[str]:
    """The repository paths a tool call edited: its `file_path`, or the files a Codex patch names; none outside the repository."""
    try:
        data = json.loads(payload) if payload.strip() else None
    except json.JSONDecodeError:
        return []
    given = data.get("tool_input") if isinstance(data, dict) else None
    if not isinstance(given, dict):
        return []
    named = [given[key] for key in _PATHS if isinstance(given.get(key), str)]
    named += [path.strip() for text in _strings(given) for path in _PATCH.findall(text)]
    root, found = repo.resolve(), list[str]()
    for name in named:
        try:
            found.append(resolve_within(root, name).relative_to(root).as_posix())
        except ValueError:
            continue
    return list(dict.fromkeys(found))


def _path(link: str) -> str:
    return link.removeprefix("code:").partition("#")[0]


def _concerns(link: str, move: moved.Move, paths: list[str]) -> bool:
    """The edit broke the citation (it names an edited file), or the code it cites now is in an edited file."""
    return _path(link) in paths or any(_path(place) in paths for place in move.found)


def _worth(target: Target, paths: list[str]) -> list[str]:
    """The edited files that can break a citation: those in a language ast-grep reads, and the knowledge base's own."""
    kb = target.kb.rstrip("/") + "/"
    return [path for path in paths if astgrep.language_of(path) is not None or path.startswith(kb)]


def lines(target: Target, payload: str) -> list[str]:
    """The text the agent is told after the edit: the citations now gone with what the search found, and the cited code the edit
    changed. Empty when nothing is wrong."""
    paths = _worth(target, edited(payload, target.repo))
    if not paths:
        return []
    try:
        source, snapshot = target.read()
        record = built.read_source(source)[0]
        found = movedwork.searched(movedwork.finder(target, source), record, movedwork.gone(snapshot, source))
        citers = movedwork.citations(snapshot)
        body = [
            f"gone: {address} {link}: {movedwork.describe(address, link, move)}"
            for link, move in found.items()
            if _concerns(link, move, paths)
            for address in citers.get(link, [])
        ]
        rows = [item for item in sourced(record, snapshot, source.repo_file) if _path(link_of(item)) in paths]
        changed = [item for item in rows if item.status == Status.CODE_CHANGED]
        several = [item for item in rows if item.status == Status.CODE_SEVERAL]
    except UNREADABLE:
        return []
    body = [
        *body,
        *(f"several: {item.address} {link_of(item)}: {what(item)}" for item in several),
        *(f"changed: {item.address} {link_of(item)}: the body changed; does the entry still say it?" for item in changed),
    ]
    if not body:
        return []
    text = "\n".join(["ogy: citations of the code you just edited", *body])
    return [json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}})]
