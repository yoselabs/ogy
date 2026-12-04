"""One hash per field of an entry: the `own` of a built line (change-detection-design 3.2). Plain data in, plain data out.

Every field a kind declares and the entry sets is hashed by its name, text notes apart (`title`, `context`, `why`: a change to
one is no change to what the entry means); a note that is a link (`satisfies`) is in, since a retarget is work on its holder.
The unkeyed parts (a list part such as an entry's effects, a part held one to one) are one hash each, under the name `/<key>`."""

from datetime import datetime
from typing import TYPE_CHECKING

from content_digest import digest

from ogy.hops import PARTS
from ogy.kinds import LINKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from ogy.kinds import Kind
    from ogy.model import Entry

HASH_LENGTH = 12
PAIR = 2  # an unkeyed part is `[key, content]`


def plain(value: object) -> object:
    """A time as YAML reads it (an answer's `at`) hashes as its ISO text."""
    return value.isoformat() if isinstance(value, datetime) else value


def of(value: object) -> str:
    """The short hash of one value."""
    return digest({"value": plain(value)}, length=HASH_LENGTH)


def own_hashes(kind: Kind, entry: Entry, unkeyed: Sequence[object]) -> dict[str, str]:
    """`{field: hash}` of the fields of `entry` that are set, then `{/<part key>: hash}` of each unkeyed part (`unkeyed`: the
    `[key, content]` pairs a snapshot reads, notes of the part left out)."""
    found = {
        name: of(entry.fields[name])
        for name, spec in sorted(kind.fields.items())
        if entry.fields.get(name) is not None and (not spec.note or spec.type in LINKING)
    }
    for item in unkeyed:
        if isinstance(item, list) and len(item) == PAIR:
            found[f"{PARTS}{item[0]}"] = of(item[1])
    return found
