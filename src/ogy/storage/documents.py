from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

import any_yaml

from ogy.entries.model import text_matches
from ogy.events.history_keys import HISTORY_DIRECTORY
from ogy.storage.yaml_format import YAML

if TYPE_CHECKING:
    from pathlib import Path

    from ogy.entries.model import Value

_UNPRINTABLE = re.compile("[\x7f-\x9f\u2028\u2029\ufeff\ufffe\uffff]")


def document_bytes(path: Path, value: object) -> bytes:
    if path.parent.name == "content" and path.parent.parent.name == HISTORY_DIRECTORY:
        try:
            line = json.dumps(value, ensure_ascii=False, allow_nan=False)
        except ValueError:
            pass
        else:
            return (_UNPRINTABLE.sub(lambda found: f"\\u{ord(found[0]):04x}", line) + "\n").encode("utf-8")
    return any_yaml.dump(value).encode("utf-8")


@dataclass(frozen=True)
class Context:
    format: str = "ogy-v3"
    constitution: str = "area/constitution"
    revision: str | None = "."
    requested_revision: str = "."

    def header(self) -> str:
        return f"# snapshot: {self.revision} | format: {self.format}\n"


def read_context(content: bytes | None, revision: str) -> Context:
    if content is None:
        return Context(revision=revision)
    value = cast("Value", YAML.decode(content).value)
    return validate_context(value, revision)


def validate_context(value: Value, revision: str = ".") -> Context:
    if not isinstance(value, dict) or not {"format", "constitution"} <= set(value) or set(value) - {"format", "constitution"}:
        message = "base.yml requires exactly format and constitution"
        raise ValueError(message)
    if value["format"] != "ogy-v3":
        message = "unsupported format in base.yml; expected ogy-v3"
        raise ValueError(message)
    constitution = value["constitution"]
    if not isinstance(constitution, str) or not constitution.startswith("area/") or not text_matches(constitution[5:], "id"):
        message = "base.yml constitution must name an area/id"
        raise ValueError(message)
    return Context(constitution=constitution, revision=revision)
