"""What `ogy stamp --confirm` would replace: the `code:` receipts of one entry's `src`, old -> new, and the token that names them.

The token is what `--seen` carries: a digest of the entry's whole stored record (every field) and those pairs, so it is the entry
and the code the mind read. `ogy work` prints it in the row; an edit of the code or of the entry after the row was read changes it,
so the token printed then is stale and the confirm is refused.

Built here: decision software/checks/decision/moved-citation-found, answered repoint-exact.
"""

from typing import TYPE_CHECKING

from content_digest import digest, digest_text

from ogy import evidence
from ogy.model import link_values

if TYPE_CHECKING:
    from ogy import built
    from ogy.model import Address
    from ogy.snapshot import Snapshot

__all__ = ["CODE", "Pair", "cited", "evidence_links", "pairs", "token"]

CODE = "code:"
type Pair = tuple[str | None, str | None]  # the receipt the line holds, the receipt of the code now (None: no such place)


def evidence_links(snapshot: Snapshot, address: Address) -> list[str]:
    """The citations of the entry's `src` that name a place (a symbol or a document section), whatever the scheme."""
    declared = snapshot.ontology.declared
    return [link for link in link_values(snapshot.entries[address].fields.get(snapshot.ontology.roles.src)) if declared.scheme_of(link)]


def cited(snapshot: Snapshot, address: Address) -> list[str]:
    """The `code:` citations the entry's `src` names now."""
    return [link for link in evidence_links(snapshot, address) if link.startswith(CODE)]


def pairs(snapshot: Snapshot, address: Address, old: built.Line, read: evidence.Read) -> dict[str, Pair]:
    """What a confirm would write, link by link, with the receipt the line holds and the one the place gives now: each `code:` link the
    entry cites or the line holds, and each other citation the line holds no receipt for or holds one for and the entry no longer cites
    (a document receipt that is held and cited stays as it is)."""
    schemes, found, cites = snapshot.ontology.declared.evidence, dict[str, Pair](), evidence_links(snapshot, address)
    for link in dict.fromkeys([*cites, *old.sourced]):
        held = old.sourced.get(link)
        if link.startswith(CODE) or held is None or link not in cites:
            found[link] = (held, evidence.receipt(link, read, schemes) if link in cites else None)
    return found


def token(snapshot: Snapshot, address: Address, found: dict[str, Pair]) -> str:
    """The digest of the entry's whole stored record (every field) and the pairs: what `--seen` of a confirm names, so an edit of the
    entry after it was read makes it stale as well as an edit of the code."""
    text = "\n".join(f"{link}\t{old or '-'}\t{new or '-'}" for link, (old, new) in sorted(found.items()))
    record = digest(dict(snapshot.entries[address].fields), length=12)  # every stored field: a `because` or a `title` too
    return digest_text(f"{address}\n{record}\n{text}", length=12)
