"""What a writer was shown, and the claim that names it: an answer, a reply or an update of an entry names the fingerprint
of what its writer was shown, options and their sets included, and is refused when that changed (rule
software/ontology/rule/claim-names-what-was-shown).

The shown fingerprint is the entry's agreed fingerprint plus that of each keyed part (`holds: map` in the kind files): a
decision's options, a step's choices. A part's own fields decide it (an option's label and `sets`; notes, `decided` among
them, stay out). `ogy show` prints it, a question card holds it, `reply` and `answer` and `put` compare it; a sentence card
keeps the agreed fingerprint, which agreements hold.

Built here: decision software/ontology/decision/claims-name-what-was-shown."""

from typing import TYPE_CHECKING

from content_digest import digest

from ogy.kinds import Holds
from ogy.snapshot import FINGERPRINT_LENGTH

if TYPE_CHECKING:
    from ogy.model import Address
    from ogy.snapshot import Snapshot

SEEN = "seen"  # the key of a `put` record that names the fingerprint its writer was shown; never stored


def shown_print(snapshot: Snapshot, address: Address) -> str:
    """The fingerprint of what a reader of the entry is shown: the agreed fingerprint, with its keyed parts' (a decision's
    options); an entry with none keeps the agreed fingerprint."""
    agreed = snapshot.agreed_print(address)
    parts = [
        [str(part), shown_print(snapshot, part)]
        for kind in sorted(snapshot.ontology.parts_of(address.kind), key=lambda kind: kind.kind)
        if kind.holding is Holds.MAP
        for part in snapshot.links.parts(address, kind.kind)
    ]
    return digest({"shown": agreed, "parts": parts}, length=FINGERPRINT_LENGTH) if parts else agreed


def stale(snapshot: Snapshot, address: Address, seen: str) -> str | None:
    """Why a claim naming `seen` is refused, or None when it names what the entry is now."""
    now = shown_print(snapshot, address)
    if seen == now:
        return None
    return f"{address} changed since you were shown it (fingerprint {seen}, now {now}): show it again (ogy show {address}) and ask again"


def missing(address: Address) -> str:
    return f"{address} exists: name the fingerprint you were shown (`{SEEN}`; ogy show {address} prints it)"
