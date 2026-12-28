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
FILE_NAME = "documents-v1.sqlite"
said: ContextVar[bool] = ContextVar("ogy_cache_said", default=False)


class CacheMismatchError(AppError):
    kind = "input"
    code = "cache_mismatch"
    cli_exit_code = 3


def report(reason: str) -> None:
    if not said.get():
        said.set(True)
        sys.stderr.write(f"ogy cache: {' '.join(reason.split())}; the files are read\n")


def cache_home() -> Path:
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
    return YAML.decode(text.encode("utf-8")).value


def documents(files: Mapping[str, bytes], base: Path) -> Mapping[str, Stored]:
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
