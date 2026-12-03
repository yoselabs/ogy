"""Facts ogy prints that a sentence must not type, and option text that leans on what is not its own. A write that adds one is
refused and what stands is work (`ogy.textwork`); a recorded answer (`said`, `note`) is never read.

- An answer date (a date a few words after answered, agreed, chose or said) and a round id of `ogy review` (`ogy.rounds`) in
  any sentence: ogy prints both from the record, so a typed copy drifts from it.
- An option's label naming, by address, an entry its option does not set (`null` sets it too): the label says what the
  option does.
- An option's label or `decided` line naming another option of its decision, as a backticked id or a hyphenated id as a
  whole word; an option an answer chose is exempt, as its text is never edited.

Built here: decision software/ontology/decision/context-names-entries, answered no-typed-facts.
Built here: decision software/writes/decision/option-names-no-sibling, answered refused.
"""

import re
lazy from collections.abc import Iterator

from ogy.prose import Text, addresses, heads, sentences
from ogy.settle import decisions, settling_of
lazy from ogy.snapshot import Snapshot

TYPED = "typed fact"
UNSET = "label names an unset entry"
SIBLING = "names a sibling option"
_ANSWER_DATE = re.compile(r"\b(?:answer(?:ed|s)?|agreed|chose|said)\b[^.;:]{0,40}?\b(20\d\d-\d\d-\d\d)\b", re.IGNORECASE)
_ROUND = re.compile(r"(?<![\w/.#-])(r(?=[a-f]*\d)[0-9a-f]{6})(?![\w-])")  # `ogy.rounds` names a round "r" + 6 hex digits


def typed(snapshot: Snapshot) -> Iterator[tuple[Text, str, str]]:
    """Each sentence typing an answer date or a round id: the sentence, the rule and the detail."""
    for item in sentences(snapshot):
        if item.recorded:
            continue
        for date in dict.fromkeys(match.group(1) for match in _ANSWER_DATE.finditer(item.text)):
            yield item, TYPED, f"{item.field} types the answer date {date}: ogy prints when an answer was given"
        for found in dict.fromkeys(match.group(1) for match in _ROUND.finditer(item.text)):
            yield item, TYPED, f"{item.field} types the round id {found}: ogy prints the round"


def options(snapshot: Snapshot) -> Iterator[tuple[Text, str, str]]:
    """Each option label naming an entry its option leaves unset, and each label or `decided` line naming a sibling option."""
    names = settling_of(snapshot)
    option_kind = snapshot.ontology.get(names.option) if names else None
    if names is None or option_kind is None or not option_kind.sentence:
        return
    label, starts = option_kind.sentence, heads(snapshot)
    for decision in decisions(snapshot):
        chosen = {answer.chose for answer in decision.answers}
        for key, sets in decision.options.items():
            address = decision.address.part(names.option, key)
            entry = snapshot.entries.get(address)
            if entry is None:
                continue
            text = entry.text(label) or ""
            for token in dict.fromkeys(addresses(text, starts, snapshot.ontology)):
                if token not in sets and token not in (str(address), str(decision.address)):
                    yield Text(address, entry.path, label, text), UNSET, f"{label} names {token}, which this option does not set"
            if key in chosen:
                continue
            for field in (label, *((names.decided,) if names.decided else ())):
                said = entry.text(field) or ""
                for other in sorted(set(decision.options) - {key}):
                    if _names(said, other):
                        yield Text(address, entry.path, field, said), SIBLING, f"{field} names the option {other}: say what this one does"


def _names(text: str, key: str) -> bool:
    """`key` is in the text backticked, or, when hyphenated, as a whole word (a one-word id unquoted is a plain word)."""
    whole = "-" in key and re.search(rf"(?<![\w/`-]){re.escape(key)}(?![\w/`-])", text) is not None
    return f"`{key}`" in text or whole
