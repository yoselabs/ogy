"""The sentences of the knowledge base, as the text checks read them: every field an agent writes words in (`ontology.texts()`)
and the settling kind's `said`, `note`, `heard` and `decided`, on an entry and on the list parts it holds (an answer). Also the
address-shaped tokens a sentence names, so a check can resolve them; none of this is a link field (`ogy.links`)."""

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from ogy.kinds import NAME, Holds
from ogy.model import Address, parse_address
lazy from ogy.ontology import Ontology
lazy from ogy.snapshot import Snapshot

TICKS = re.compile(r"`([^`]*)`")
_TOKEN = re.compile(r"(?<![\w/.<>-])[a-z][a-z0-9_-]*(?:/[\w.<>#-]+)+")


@dataclass(frozen=True)
class Text:
    """One sentence: the entry it is on, its file, its field, the text, and whether a recorded answer holds it (a `said` or
    `note` no agent may rewrite)."""

    address: Address
    path: str
    field: str
    text: str
    recorded: bool = False


def fields(ontology: Ontology) -> frozenset[str]:
    """The sentence fields: what `ontology.texts()` names and the settling kind's paraphrases, notes and `decided`."""
    kind = ontology.settling_kind()
    names = kind.settling if kind else None
    extra = {names.said, names.note, names.heard, *((names.decided,) if names.decided else ())} if names else set()
    return ontology.texts() | extra


def noted_fields(snapshot: Snapshot) -> frozenset[str]:
    """The fields the number check reads: title, says, label, the decided line and question; a context or a `why` is a note and
    holds the measurements of its day (decision software/ontology/decision/note-facts-and-record-facts, answered record-or-note)."""
    kind = snapshot.ontology.settling_kind()
    decided = kind.settling.decided if kind and kind.settling and kind.settling.decided else "decided"
    return fields(snapshot.ontology) & {"title", "says", "label", "question", decided}


def sentences(snapshot: Snapshot, names: frozenset[str] | None = None) -> Iterator[Text]:
    """Every sentence of a field of `names` (default: `fields`), on each entry and on the list parts it holds."""
    ontology = snapshot.ontology
    wanted = names if names is not None else fields(ontology)
    for address, entry in sorted(snapshot.entries.items()):
        kind = snapshot.kind_of(address)
        yield from (Text(address, entry.path, k, v) for k, v in entry.fields.items() if k in wanted and isinstance(v, str))
        for part in ontology.parts_of(kind.kind):
            if part.holding is Holds.LIST and part.key and isinstance(items := entry.fields.get(part.key), list):
                for item in (item for item in items if isinstance(item, Mapping)):
                    held = ((k, v) for k, v in item.items() if k in wanted and isinstance(v, str))
                    yield from (Text(address, entry.path, k, v, recorded=True) for k, v in held)


def plain(text: str) -> str:
    """The text with every backticked span blanked."""
    return TICKS.sub(" ", text)


def heads(snapshot: Snapshot) -> frozenset[str]:
    """The first segments an address may start with: the layers and the fixed folders (the constitution)."""
    return frozenset(snapshot.ontology.layers) | snapshot.ontology.fixed_folders()


def shaped(token: str, starts: frozenset[str], ontology: Ontology) -> bool:
    """`token` is written as an entry's address: a layer or fixed folder, then names only, as many as an address has; a file
    path (`.yml`), an anchor (`#`) and a placeholder (`<layer>`) are not."""
    segments = token.split("/")
    least = 3 if segments[0] in ontology.layers else 2
    return segments[0] in starts and len(segments) > least and all(NAME.match(item) for item in segments[1:])


def addresses(text: str, starts: frozenset[str], ontology: Ontology) -> list[str]:
    """The address-shaped tokens of a text, backticked or not, in order."""
    found = (match.group(0).rstrip(".,;:)") for match in _TOKEN.finditer(text))
    return [token for token in found if shaped(token, starts, ontology)]


def named_in_text(snapshot: Snapshot) -> dict[Address, list[Address]]:
    """For each entry, the live entries its sentences name by address (itself left out): what `ogy show` and `ogy impact` list
    as named in text (decision software/writes/decision/named-entries-are-links)."""
    starts, ontology, found = heads(snapshot), snapshot.ontology, dict[Address, dict[Address, None]]()
    for item in sentences(snapshot):
        for token in addresses(item.text, starts, ontology):
            target = parse_address(token, ontology)
            if target is not None and target in snapshot.entries and target != item.address:
                found.setdefault(item.address, {})[target] = None
    return {address: list(targets) for address, targets in found.items()}
