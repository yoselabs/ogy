"""What `ogy stamp --confirm` would replace: the `code:` receipts of one entry's `src`, old -> new, and the token that names them.

The token is what `--seen` carries: a digest of those pairs, so it is the code the mind read, not the entry's own fields. `ogy work`
prints it in the row; an edit of the code after the row was read changes a receipt, so the token printed then is stale and the
confirm is refused.

Built here: decision software/checks/decision/moved-citation-found, answered repoint-exact.
"""

from typing import TYPE_CHECKING

from content_digest import digest_text

from ogy import evidence
from ogy.model import link_values

if TYPE_CHECKING:
    from ogy import built
    from ogy.model import Address
    from ogy.snapshot import Snapshot

__all__ = ["CODE", "Pair", "cited", "pairs", "token"]

CODE = "code:"
type Pair = tuple[str | None, str | None]  # the receipt the line holds, the receipt of the code now (None: no such place)


def cited(snapshot: Snapshot, address: Address) -> list[str]:
    """The `code:` citations the entry's `src` names now."""
    return [link for link in link_values(snapshot.entries[address].fields.get(snapshot.ontology.roles.src)) if link.startswith(CODE)]


def pairs(snapshot: Snapshot, address: Address, old: built.Line, read: evidence.Read) -> dict[str, Pair]:
    """Each `code:` link the entry cites or the line holds, with the receipt the line holds and the one the code gives now."""
    schemes, found = snapshot.ontology.declared.evidence, dict[str, Pair]()
    for link in dict.fromkeys([*cited(snapshot, address), *(key for key in old.sourced if key.startswith(CODE))]):
        found[link] = (old.sourced.get(link), evidence.receipt(link, read, schemes) if link in cited(snapshot, address) else None)
    return found


def token(address: Address | str, found: dict[str, Pair]) -> str:
    """The digest of the pairs: what `--seen` of a confirm names."""
    text = "\n".join(f"{link}\t{old or '-'}\t{new or '-'}" for link, (old, new) in sorted(found.items()))
    return digest_text(f"{address}\n{text}", length=12)
