"""What a writer was shown, and the claim that names it: an answer, a reply or an update of an entry names the fingerprint
of what its writer was shown, options and their sets included, and is refused when that changed (rule
software/ontology/rule/claim-names-what-was-shown).

The shown fingerprint is the entry's agreed fingerprint plus the common fields that carry meaning (`because`, `proof`: outside
the agreed fingerprint, so a new proof sends nobody back to the owner, but a writer was shown them) and that of each keyed part
(`holds: map` in the kind files): a decision's options, a step's choices. The fields the kind files declare as carrying meaning
decide it (`ogy.meaning`: an option's label, `sets` and `delegates`); notes, `decided` among them, stay out. `ogy show`
prints it, a question card holds it, `reply` and `answer` and `put` compare it; a sentence card keeps the agreed fingerprint,
which agreements hold.

Built here: decision software/ontology/decision/claims-name-what-was-shown.
Built here: decision software/writes/decision/option-effects-declared."""

from typing import TYPE_CHECKING

from content_digest import digest

from ogy.kinds import Holds
from ogy.meaning import meaning
from ogy.snapshot import FINGERPRINT_LENGTH

if TYPE_CHECKING:
    from ogy.model import Address
    from ogy.snapshot import Snapshot

SEEN = "seen"  # the key of a `put` record that names the fingerprint its writer was shown; never stored


def shown_print(snapshot: Snapshot, address: Address) -> str:
    """The fingerprint of what a reader of the entry is shown: the agreed fingerprint, with the common fields that carry meaning
    and its keyed parts' (a decision's options); an entry with neither keeps the agreed fingerprint."""
    agreed, fields = snapshot.agreed_print(address), snapshot.entries[address].fields
    common = {name: fields[name] for name in meaning(snapshot.ontology.common) if fields.get(name) is not None}
    parts = [
        [str(part), shown_print(snapshot, part)]
        for kind in sorted(snapshot.ontology.parts_of(address.kind), key=lambda kind: kind.kind)
        if kind.holding is Holds.MAP
        for part in snapshot.links.parts(address, kind.kind)
    ]
    if not parts and not common:
        return agreed
    return digest({"shown": agreed, "parts": parts, **({"common": common} if common else {})}, length=FINGERPRINT_LENGTH)


def stale(snapshot: Snapshot, address: Address, seen: str) -> str | None:
    """Why a claim naming `seen` is refused, or None when it names what the entry is now."""
    now = shown_print(snapshot, address)
    if seen == now:
        return None
    return f"{address} changed since you were shown it (fingerprint {seen}, now {now}): show it again (ogy show {address}) and ask again"


def missing(address: Address) -> str:
    return f"{address} exists: name the fingerprint you were shown (`{SEEN}`; ogy show {address} prints it)"
