"""Word limits on text fields. `words: N` holds always (an option's `decided`); `words_on_write: N` holds only for a text a write
changes, so recorded answers and old labels stay as they are (decision software/writes/decision/word-limits-on-write, answered
paraphrases-and-questions). A glossary term counts 1 however many words it has, a backticked span 1, a lone symbol 1; emoji are
refused (decision software/writes/decision/glossary-word-count, answered term-is-one).

Built here: decision product/inspection/decision/decision-statement.
"""

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

from ogy.kinds import FieldSpec, Holds
from ogy.model import Address, Finding, Problem
from ogy.terms import role, terms
lazy from ogy.snapshot import Snapshot
lazy from ogy.source import Source

RULE = "a glossary term, a `backticked` span or a lone symbol counts 1"
FITTING = (
    "Fitting a word limit (`ogy kinds <kind>` prints each field's limit):",
    f"  {RULE}; emoji are refused.",
    "  Use the glossary term, not a description of it; put an address in backticks instead of describing it.",
    "  Use → for cause or order, ≠ for a difference, ✓ for done; one claim per line.",
    "  Leave the reason to `why` and the history to Git.",
)
_TICKS = re.compile(r"`[^`]*`")
_EMOJI = re.compile(  # pictographs; of the dingbats only the emoji, so ✓ stays a symbol
    "[\U0001f000-\U0001faff\u2600-\u26ff\ufe0f\u200d"
    "\u2705\u270a\u270b\u2728\u274c\u274e\u2753-\u2755\u2757\u2795-\u2797\u27b0\u27bf\u2b50\u2b55\u231a\u231b\u23e9-\u23f3]"
)
_CLAUSE = re.compile(r"[;:,.()]|→| - ")
_EDGE = ".,;:!?()[]\"'"


@dataclass(frozen=True)
class Limited:
    """One limited text: the entry it is on, the file, the field and its limit."""

    address: Address
    path: str
    field: str
    text: str
    limit: int


def phrases(snapshot: Snapshot) -> list[tuple[str, ...]]:
    """The glossary terms of more than one word, longest first: each counts as one word."""
    found = role(snapshot)
    if found is None:
        return []
    glossary, _ = found
    words = {tuple((entry.text(glossary.word) or "").lower().split()) for entry in terms(snapshot)}
    return sorted((item for item in words if len(item) > 1), key=len, reverse=True)


def same(token: str, word: str) -> bool:
    """A token is the word, or its plural."""
    return token in {word, f"{word}s", f"{word}es"}


def _starts(tokens: list[str], at: int, phrase: tuple[str, ...]) -> bool:
    window = tokens[at : at + len(phrase)]
    return len(window) == len(phrase) and all(same(token, word) for token, word in zip(window, phrase, strict=True))


def tokens(text: str) -> list[str]:
    """The words of a text as the word limit reads them, lower case; a backticked span is one token."""
    return [word for token in _TICKS.sub(" ` ", text).split() if (word := token.strip(_EDGE).lower())]  # bare punctuation is no word


def uses(found: list[str], phrase: tuple[str, ...]) -> bool:
    """The tokens of a text (`tokens`) say the phrase (a glossary word), any word of it in its plural: the matcher of the word
    limit."""
    return bool(phrase) and any(_starts(found, at, phrase) for at in range(len(found)))


def count(text: str, terms_of: list[tuple[str, ...]]) -> int:
    """Words as a reader pays for them: a multi-word glossary term, a backticked span or a lone symbol is one."""
    found = tokens(text)
    total = at = 0
    while at < len(found):
        size = next((len(p) for p in terms_of if _starts(found, at, p)), 1)
        at += size
        total += 1
    return total


def _longest(text: str, terms_of: list[tuple[str, ...]]) -> str:
    clause = max((part.strip() for part in _CLAUSE.split(_TICKS.sub("`…`", text))), key=lambda part: count(part, terms_of))
    return clause if len(clause) <= 70 else f"{clause[:67]}..."


def problems(item: Limited, terms_of: list[tuple[str, ...]]) -> list[Finding]:
    """A text past its limit, on two lines, or with an emoji; the detail teaches the rule and names the longest clause."""
    found: list[Finding] = []
    if _EMOJI.search(item.text):
        found.append(Finding(Problem.TOO_LONG, item.path, f"{item.field} holds an emoji: use → ≠ ✓ or a word", item.address))
    words = count(item.text, terms_of)
    if "\n" in item.text.strip() or words >= item.limit:
        detail = (
            f"{item.field} is one line under {item.limit} words, not {words} ({RULE}); "
            f'longest clause: "{_longest(item.text, terms_of)}"; to fit it: ogy glossary'
        )
        found.append(Finding(Problem.TOO_LONG, item.path, detail, item.address))
    return found


def _texts(snapshot: Snapshot, name: str) -> Iterator[Limited]:
    """Every text of a field with the limit `name` (`words` or `words_on_write`), list parts such as answers included."""
    ontology = snapshot.ontology
    for address, entry in sorted(snapshot.entries.items()):
        kind = snapshot.kind_of(address)
        held: list[tuple[Mapping[str, object], dict[str, FieldSpec]]] = [(entry.fields, ontology.specs(kind))]
        for part in ontology.parts_of(kind.kind):
            if part.holding is Holds.LIST and part.key and isinstance(items := entry.fields.get(part.key), list):
                held += [(item, ontology.specs(part)) for item in items if isinstance(item, Mapping)]
        for fields, specs in held:
            for field, spec in specs.items():
                limit = getattr(spec, name)
                if limit is not None and isinstance(text := fields.get(field), str):
                    yield Limited(address, entry.path, field, text, limit)


def check_words(snapshot: Snapshot, _source: Source | None = None) -> list[Finding]:
    """`words`: every text, on every check."""
    terms_of = phrases(snapshot)
    return [finding for item in _texts(snapshot, "words") for finding in problems(item, terms_of)]


def write_limits(snapshot: Snapshot) -> list[Finding]:
    """`words_on_write`: compared before and after a write, so only a text the write changed can be new."""
    terms_of = phrases(snapshot)
    return [finding for item in _texts(snapshot, "words_on_write") for finding in problems(item, terms_of)]
