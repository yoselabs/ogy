"""`ogy check --base` refuses a chosen option whose `sets` changed with no newer answer (decision
software/writes/decision/set-edited-with-no-answer, answered refused): what an answer in force set changes only by a new answer."""

from tests.v1_fixtures import GOOD

from ogy.setsedit import check_sets_edited
from ogy.snapshot import build
lazy from ogy.ontology import Ontology
lazy from ogy.snapshot import Snapshot

ADDRESS = "product/app/decision/d1"
THE = "product/app/quantity/a"
FIRST = "{chose: a, said: A please, at: '2026-11-12T10:00:00+01:00', where: 'ai:x'}"
SECOND = "{chose: a, said: A again, at: '2026-11-13T10:00:00+01:00', where: 'ai:x'}"


def decision(a_says: str = "One.", b_says: str = "Two.", answers: tuple[str, ...] = (FIRST,)) -> str:
    sets = "{product/app/quantity/a: {says: %s}}"
    body = f"question: Which way?\noptions:\n  a: {{label: A, sets: {sets % a_says}}}\n  b: {{label: B, sets: {sets % b_says}}}\n"
    return body + "answers:\n" + "".join(f"  - {item}\n" for item in answers)


def snap(ontology: Ontology, text: str) -> Snapshot:
    return build(ontology, {**GOOD, "product/app/decision/d1.yml": text})


def refused(ontology: Ontology, base: str, now: str) -> list[str]:
    return [f"{f.problem} {f.address} {f.detail}" for f in check_sets_edited(snap(ontology, now), snap(ontology, base))]


def test_an_edit_of_the_chosen_sets_without_an_answer_is_refused(ontology: Ontology) -> None:
    found = refused(ontology, decision(), decision(a_says="Changed."))
    assert len(found) == 1
    assert found[0].startswith(f"set-edited-no-answer {ADDRESS}/option/a ")
    assert THE in found[0] and "ask again with a new option and a proposal" in found[0]


def test_an_edit_with_a_newer_answer_passes(ontology: Ontology) -> None:
    assert refused(ontology, decision(), decision(a_says="Changed.", answers=(FIRST, SECOND))) == []


def test_an_edit_of_an_unchosen_option_passes(ontology: Ontology) -> None:
    assert refused(ontology, decision(), decision(b_says="Changed.")) == []


def test_unchanged_sets_and_a_new_decision_pass(ontology: Ontology) -> None:
    assert refused(ontology, decision(), decision()) == []
    now = snap(ontology, decision())
    assert check_sets_edited(now, build(ontology, dict(GOOD))) == []


X, Y = "product/app/quantity/x", "product/app/quantity/y"
STAFF = "product/app/actor/staff"
ACTORS = "- {id: member, says: A person who borrows., nature: human}\n- {id: staff, says: A person who lends., nature: human}\n"


def options(**sets: str) -> str:
    """A decision whose option `a` is chosen and whose options carry the given `sets` flow text."""
    body = "question: Which way?\noptions:\n" + "".join(
        f"  {name}: {{label: {name.upper()}, sets: {text}}}\n" for name, text in sets.items()
    )
    return body + f"answers:\n  - {FIRST}\n"


def judged(ontology: Ontology, base: str, now: str, base_extra: dict[str, str] | None = None) -> list[str]:
    files = {**GOOD, "product/app/decision/d1.yml": base, **(base_extra or {})}
    then = build(ontology, files)
    return [f.detail for f in check_sets_edited(snap(ontology, now), then)]


def test_a_null_added_for_an_entry_nobody_holds_passes(ontology: Ontology) -> None:
    base = options(a=f"{{{THE}: {{says: One.}}}}", b=f"{{{THE}: {{says: Two.}}}}")
    now = options(a=f"{{{THE}: {{says: One.}}, {X}: null}}", b=f"{{{THE}: {{says: Two.}}, {X}: {{says: New.}}}}")
    assert judged(ontology, base, now) == []


def test_a_dropped_null_is_refused(ontology: Ontology) -> None:
    base = options(a=f"{{{THE}: {{says: One.}}, {X}: null}}", b=f"{{{THE}: {{says: Two.}}, {X}: {{says: New.}}}}")
    now = options(a=f"{{{THE}: {{says: One.}}}}", b=f"{{{THE}: {{says: Two.}}, {X}: {{says: New.}}}}")
    assert len(judged(ontology, base, now)) == 1


def test_a_null_gained_for_an_entry_the_base_holds_is_refused(ontology: Ontology) -> None:
    base = options(a=f"{{{THE}: {{says: One.}}}}", b=f"{{{THE}: {{says: Two.}}, {STAFF}: {{says: New.}}}}")
    now = options(a=f"{{{THE}: {{says: One.}}, {STAFF}: null}}", b=f"{{{THE}: {{says: Two.}}, {STAFF}: {{says: New.}}}}")
    held = {"product/app/actors.yml": ACTORS}
    assert len(judged(ontology, base, now, held)) == 1


def test_a_null_no_other_option_gives_fields_is_refused(ontology: Ontology) -> None:
    base = options(a=f"{{{THE}: {{says: One.}}}}", b=f"{{{THE}: {{says: Two.}}}}")
    now = options(a=f"{{{THE}: {{says: One.}}, {X}: null}}", b=f"{{{THE}: {{says: Two.}}, {X}: null}}")
    assert len(judged(ontology, base, now)) == 1


def test_a_base_null_becoming_another_null_is_refused(ontology: Ontology) -> None:
    base = options(a=f"{{{X}: null}}", b=f"{{{X}: {{says: New.}}, {Y}: {{says: Other.}}}}")
    now = options(a=f"{{{Y}: null}}", b=f"{{{X}: {{says: New.}}, {Y}: {{says: Other.}}}}")
    found = judged(ontology, base, now)  # the dropped null of x is the difference; y, gained as a null beside a sibling, is not
    assert len(found) == 1 and X in found[0]
