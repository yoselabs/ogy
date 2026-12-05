"""The agent hooks `ogy init` installs for each supported agent (Claude Code in `.claude/settings.json`, Codex in
`.codex/hooks.json`), and the prompt hook's one act. Every hook runs `ogy agent-hook <event>`:

- `prompt` (UserPromptSubmit): appends the prompt the owner submitted under a dated heading of the inputs file (`inputs` in
  ogy.yml, default `docs/owner-inputs.md`) before the agent acts on it. It never blocks, never changes the prompt, prints nothing.
- `start` (SessionStart, every source, compaction included): prints what waits on the owner and what the agent owes
  (`ogy.hookowed`).
- `edit` (PostToolUse of a file edit): prints the code citations the edit broke, with the place each went to (`ogy.hookedit`).
- `stop` (Stop): refuses to end while `ogy check` has a finding the agent may fix (`ogy.hookowed`).

The install merges: another tool's hooks (beads') stay, and an `ogy agent-hook` entry already there is not added twice.

Built here: decision product/capture/decision/owner-words-logged-first.
Built here: decision product/capture/decision/agent-hooks.
Built here: decision software/checks/decision/moved-citation-found, answered repoint-exact.
"""

import datetime as dt
import json
from collections.abc import Callable
lazy from pathlib import Path

from ogy import config

INPUTS = "docs/owner-inputs.md"
CLAUDE = ".claude/settings.json"
CODEX = ".codex/hooks.json"
EVENTS = {"prompt": "UserPromptSubmit", "start": "SessionStart", "edit": "PostToolUse", "stop": "Stop"}  # ogy's event -> the agents' hook
MATCHERS = {  # the tools whose edit the `edit` event follows, by agent (the file the settings are in)
    "edit": {".claude/settings.json": "Edit|Write|MultiEdit|NotebookEdit", ".codex/hooks.json": "apply_patch|Edit|Write"},
}
RUNS = "agent-hook"
TIMEOUT = 120  # seconds: `start` and `stop` read the whole knowledge base
FIRST = (
    "# Owner inputs (raw, kept as submitted)\n\n"
    "Written by the prompt hook `ogy init` installs: each prompt the owner submits, under a dated heading, before the agent "
    "acts on it. Raw evidence, not requirements: the knowledge base keeps no quotes.\n"
)
type Clock = Callable[[], dt.datetime]


class HookSettingsError(ValueError):
    """A settings or hooks file whose `hooks` is not the shape the agents read; init refuses it."""


def _now() -> dt.datetime:
    return dt.datetime.now().astimezone().replace(microsecond=0)


def inputs_path(repo: Path) -> Path:
    """The inputs file: `inputs` in ogy.yml, else `docs/owner-inputs.md`."""
    return repo / (config.read(repo).inputs or INPUTS)


def prompt_of(payload: str) -> str | None:
    """The prompt the agent passed on standard input (`{"prompt": ...}`, both agents), or None when there is none."""
    try:
        data = json.loads(payload) if payload.strip() else None
    except json.JSONDecodeError:
        return None
    text = data.get("prompt") if isinstance(data, dict) else None
    return text if isinstance(text, str) and text.strip() else None


def log_prompt(repo: Path, payload: str, now: Clock = _now) -> Path | None:
    """Appends the submitted prompt under `## <date> <time>, prompt` of the inputs file (made when missing); the file written,
    or None when the payload holds no prompt."""
    text = prompt_of(payload)
    if text is None:
        return None
    path = inputs_path(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    head = "" if path.exists() and path.stat().st_size else FIRST
    with path.open("a", encoding="utf-8") as out:
        out.write(f"{head}\n---\n\n## {now():%Y-%m-%d %H:%M}, prompt\n\n{text.strip()}\n")
    return path


def command(ogy: str, event: str) -> str:
    return f"{ogy} {RUNS} {event}"


def _ours(group: object, event: str) -> bool:
    found = group.get("hooks") if isinstance(group, dict) else None
    return isinstance(found, list) and any(
        isinstance(hook, dict) and str(hook.get("command", "")).endswith(f" {RUNS} {event}") for hook in found
    )


def merged(data: dict[str, object], ogy: str, where: str) -> dict[str, object]:
    """`data` (a settings or hooks file's object) with one `ogy agent-hook <event>` group per event added where none is; the
    groups of other tools stay. Raises HookSettingsError for a file of the wrong shape (`where` names it)."""
    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        msg = f"{where}: hooks is not an object"
        raise HookSettingsError(msg)
    for event, name in EVENTS.items():
        groups = hooks.setdefault(name, [])
        if not isinstance(groups, list):
            msg = f"{where}: hooks.{name} is not a list"
            raise HookSettingsError(msg)
        if not any(_ours(group, event) for group in groups):
            matcher = MATCHERS.get(event, {}).get(where)
            groups.append(
                {
                    **({"matcher": matcher} if matcher else {}),
                    "hooks": [{"type": "command", "command": command(ogy, event), "timeout": TIMEOUT}],
                }
            )
    return data


def missing(data: dict[str, object]) -> list[str]:
    """The agent-hook events a settings or hooks file does not run (the doctor's reading)."""
    hooks = data.get("hooks")
    if not isinstance(hooks, dict):
        return list(EVENTS)
    return [event for event, name in EVENTS.items() if not any(_ours(group, event) for group in hooks.get(name) or [])]
