"""What a writer was shown, and the claim that names it: an answer, a reply or an update of an entry names the fingerprint
of what its writer was shown, options and their sets included, and is refused when that changed (rule
software/ontology/rule/claim-names-what-was-shown).

The shown fingerprint is the entry's agreed fingerprint; for an entry of the settling kind (a decision) it adds each option's
own fingerprint, which the option kind's fields decide (its label and `sets`; its notes, `decided` among them, stay out).
`ogy show` prints it, a question card holds it, `reply` and `answer` and `put` compare it.

Built here: decision software/ontology/decision/claims-name-what-was-shown."""

from typing import TYPE_CHECKING

from content_digest import digest

from ogy.snapshot import FINGERPRINT_LENGTH

if TYPE_CHECKING:
    from ogy.model import Address
    from ogy.snapshot import Snapshot

SEEN = "seen"  # the key of a `put` record that names the fingerprint its writer was shown; never stored


def shown_print(snapshot: Snapshot, address: Address) -> str:
    """The fingerprint of what a reader of the entry is shown: the agreed fingerprint, with a decision's options."""
    agreed = snapshot.agreed_print(address)
    settler = snapshot.ontology.settling_kind()
    if settler is None or settler.settling is None or address.kind != settler.kind:
        return agreed
    options = [[option.key, snapshot.fingerprint(option)] for option in snapshot.links.parts(address, settler.settling.option)]
    return digest({"shown": agreed, "options": options}, length=FINGERPRINT_LENGTH) if options else agreed


def stale(snapshot: Snapshot, address: Address, seen: str) -> str | None:
    """Why a claim naming `seen` is refused, or None when it names what the entry is now."""
    now = shown_print(snapshot, address)
    if seen == now:
        return None
    return f"{address} changed since you were shown it (fingerprint {seen}, now {now}): show it again (ogy show {address}) and ask again"


def missing(address: Address) -> str:
    return f"{address} exists: name the fingerprint you were shown (`{SEEN}`; ogy show {address} prints it)"
