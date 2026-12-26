"""The bytes of each file of a base. A retained version is one line, so Git never takes it for the entry file it was copied from
and writes the other branch's edit into it (rename detection matches files by their lines; ogy-9x9wu)."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

import any_yaml

from ogy.events.history_keys import HISTORY_DIRECTORY

if TYPE_CHECKING:
    from pathlib import Path

    from ogy.entries.model import Value

# Characters JSON leaves bare that a YAML reader refuses or takes for a line break.
_UNPRINTABLE = re.compile("[\x7f-\x9f\u2028\u2029\ufeff\ufffe\uffff]")


def document_bytes(path: Path, value: Value) -> bytes:
    if path.parent.name == "content" and path.parent.parent.name == HISTORY_DIRECTORY:
        try:
            line = json.dumps(value, ensure_ascii=False, allow_nan=False)
        except ValueError:  # JSON has no nan or infinity: the block form, which the publisher refuses next
            pass
        else:
            return (_UNPRINTABLE.sub(lambda found: f"\\u{ord(found[0]):04x}", line) + "\n").encode("utf-8")
    return any_yaml.dump(value).encode("utf-8")
