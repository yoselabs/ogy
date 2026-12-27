"""How ogy reads the files of a base: YAML, remembered in one cache file per user, outside every base. A store is put
together here only, and code above `ogy.storage` reads through the functions here; inside storage a single file that is no part
of a load (a conflict side, a recovery image) is decoded with the format directly.

`OGY_CACHE=off` reads the files only; `verify` decodes what the cache remembers as well and fails on a difference. A cache that
cannot be used changes nothing but the time taken, and one line on stderr says why."""

from __future__ import annotations

import os
import pwd
import sys
from contextvars import ContextVar
from typing import TYPE_CHECKING
lazy from pathlib import Path

from a2effect import AppError

from ogy.storage.document_store import DocumentStore, MemoMismatchError, NoMemo, Read
from ogy.storage.sqlite_memo import SqliteMemo
from ogy.storage.yaml_format import YAML

if TYPE_CHECKING:
    from collections.abc import Mapping

    from ogy.storage.document_store import Memo, Plain, Stored

MODES = ("on", "off", "verify")
# The table layout's version: a new layout is a new file.
FILE_NAME = "documents-v1.sqlite"
# One line a command, however often it loads.
said: ContextVar[bool] = ContextVar("ogy_cache_said", default=False)


class CacheMismatchError(AppError):
    """`verify` found the cache to hold something else than the file decodes to: said whole by the CLI and MCP, exit 3."""

    kind = "input"
    code = "cache_mismatch"
    cli_exit_code = 3


def report(reason: str) -> None:
    if not said.get():
        said.set(True)
        sys.stderr.write(f"ogy cache: {' '.join(reason.split())}; the files are read\n")


def cache_home() -> Path:
    """`OGY_CACHE_HOME`, else `.cache/ogy` in the account's home, beside the lock folder."""
    override = os.environ.get("OGY_CACHE_HOME")
    return Path(override) if override is not None else Path(pwd.getpwuid(os.getuid()).pw_dir) / ".cache" / "ogy"


def memo_for(base: Path, mode: str) -> Memo:
    if mode == "off":
        return NoMemo()
    home = cache_home()
    if not home.is_absolute():
        report(f"OGY_CACHE_HOME must be an absolute path, not '{home}'")
    elif home.resolve().is_relative_to(base.resolve()):
        report(f"{home} is inside the knowledge base {base}")
    elif not YAML.stamp:
        report("the source of the decoding code cannot be read, so nothing is remembered")
    else:
        return SqliteMemo(home / FILE_NAME, report=report)
    return NoMemo()


def parse_value(text: str) -> Plain:
    """What a person passed in as text, read as a file of a base would be; never remembered."""
    return YAML.decode(text.encode("utf-8")).value


def documents(files: Mapping[str, bytes], base: Path) -> Mapping[str, Stored]:
    """The documents of files read from `base`, by their names below it, decoded or recalled."""
    mode = os.environ.get("OGY_CACHE") or "on"
    if mode not in MODES:
        report(f"OGY_CACHE is '{mode}', not one of {', '.join(MODES)}")
        mode = "off"
    try:
        return DocumentStore(Read(files), YAML, memo_for(base, mode), verify=mode == "verify").read().documents
    except MemoMismatchError as error:
        name = str(error).encode("utf-8", "backslashreplace").decode()
        message = f"ogy cache: {cache_home() / FILE_NAME} holds another decoding of {name}; delete that file and report this"
        raise CacheMismatchError(message) from error
