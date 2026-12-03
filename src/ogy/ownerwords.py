"""Words given to the owner name their record: a put prints each `context` or `why` sentence it writes that says the owner said,
asked, ruled or chose something and names no decision recording it and no heading of the inputs file (a dated heading, as
`product/capture/decision/intake-of-inputs` keeps raw inputs, or a `doc:` link to one). A hint: it refuses nothing, and text a
put does not write is not read.

Built here: decision software/writes/decision/owner-words-cite-a-record, answered printed.
"""

import re
lazy from collections.abc import Iterator, Mapping

lazy from ogy.ontology import Ontology

_SENTENCE = re.compile(r"(?<=[.;!?])\s+")
_OWNER = re.compile(r"(?<![\w/-])owner(?![\w-])(?:'s)?[^.;]{0,60}?\b(said|says|asked|asks|ruled|rules|chose|chooses)\b", re.IGNORECASE)
_DECISION = re.compile(r"[a-z0-9_-]+/[a-z0-9_-]+/decision/[a-z0-9_-]+")
_HEADING = re.compile(r"(?:inputs(?:\.md)?\b[^.;]*?\b20\d\d-\d\d-\d\d|\bdoc:\S+#\S+)", re.IGNORECASE)


def _texts(record: object, names: frozenset[str], at: str) -> Iterator[tuple[str, str, str]]:
    """Each (address, field, text) of a field of `names` in the record and the parts it holds inline."""
    if not isinstance(record, Mapping):
        return
    here = record.get("address") if isinstance(record.get("address"), str) else at
    for key, value in record.items():
        if key in names and isinstance(value, str):
            yield str(here), str(key), value
        elif isinstance(value, Mapping):
            yield from _texts(value, names, f"{here}/{key}")


def unrecorded(text: str) -> list[str]:
    """The sentences of `text` that give words to the owner and name no record."""
    return [s for s in _SENTENCE.split(text) if _OWNER.search(s) and not _DECISION.search(s) and not _HEADING.search(s)]


def hints(ontology: Ontology, records: list[Mapping[object, object]]) -> list[str]:
    """One line per sentence the records write that gives words to the owner with no record named."""
    kind = ontology.settling_kind()
    if kind is None or kind.settling is None:
        return []
    names = frozenset({kind.settling.context, kind.settling.why})
    return [
        f"hint: {address} {field} gives words to the owner with no record: name the decision that records them, or the inputs "
        f"heading: {sentence}"
        for record in records
        for address, field, text in _texts(record, names, "")
        for sentence in unrecorded(text)
    ]
