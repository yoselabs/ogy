"""A put that adds a decision prints the questions already asked that are closest to it, live and removed, as `ogy find` lists
them; it never refuses: the agent reads them and adds an option to the decision that already asks, or goes on.

Built here: decision software/writes/decision/question-asked-before.
Built here: decision software/ontology/decision/duplicate-decisions.
"""

import re
lazy from collections.abc import Iterable

from ogy import ops
lazy from ogy.find import Found
lazy from ogy.model import Address
lazy from ogy.target import Target

MOST = 3  # matches printed per new decision
SHARED = 2  # content words a question shares with the new one before it is near
_WORD = re.compile(r"[a-z0-9]+")
_COMMON = re.compile(
    r"and|are|can|does|for|from|has|have|how|its|not|should|that|the|then|this|was|what|when|where|which|who|why|will|with|would"
)


def words(text: str) -> frozenset[str]:
    """The content words of a sentence: lower case, without the common words that every question shares."""
    return frozenset(word for word in _WORD.findall(text.lower()) if len(word) > 2 and not _COMMON.fullmatch(word))


def closest(question: str, rows: Iterable[Found], skip: frozenset[str] = frozenset()) -> list[Found]:
    """The rows whose sentence shares the most content words with `question` (at least `SHARED`), most first, then by address."""
    wanted = words(question)
    scored = [(len(wanted & words(row.says)), row) for row in rows if row.address not in skip]
    near = sorted((item for item in scored if item[0] >= SHARED), key=lambda item: (-item[0], item[1].address))
    return [row for _, row in near[:MOST]]


def asked_before(target: Target, added: Iterable[Address]) -> list[str]:
    """`asked before?` lines for each decision a put added: the closest live and removed questions, from `ogy find`."""
    here = target.at(".")
    kind = here.kinds().settling_kind()
    new = sorted(str(address) for address in added if kind is not None and address.kind == kind.kind and address.parent() is None)
    if kind is None or not new:
        return []
    rows = ops.run_find(here, [], kind.kind).value
    says = {row.address: row.says for row in rows}
    return [
        f"  asked before? {address} is near {row.address} ({row.state or 'live'}): {row.says}"
        for address in new
        for row in closest(says.get(address, ""), rows, frozenset(new))
    ]
