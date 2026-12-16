"""Owner answers as v3 answer events (ogy-0h5fu): emitted only where Git proves the before-image, listed with the reason otherwise."""

from typing import cast
lazy from collections.abc import Mapping, Sequence
lazy from pathlib import Path

import any_yaml
from tests.test_convert import small

from ogy.convert import convert_kb
from ogy.convert.coerce import mapping, sequence
from ogy.convert.plan import converted_context
from ogy.v3.answers import answer_batch
from ogy.v3.history_events import read_event
from ogy.v3.review_cards import review_cards
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch
lazy from ogy.convert.model import Conversion, V1History
lazy from ogy.v3.values import Value

HOLD = "product/shop/decision/hold.yml"
HOLD_QUANTITY = "product/shop/quantities.yml"
ASKED: Mapping[str, object] = {
    "question": "How long is a hold?",
    "because": [],
    "options": {
        "long": {
            "label": "Five days",
            "sets": {"product/shop/quantity/hold-days": {"says": "Days a hold lasts.", "is": 5, "unit": "days"}},
        },
        "short": {
            "label": "Three days",
            "sets": {"product/shop/quantity/hold-days": {"says": "Days a hold lasts.", "is": 3, "unit": "days"}},
        },
        "none": {"label": "No hold", "sets": {"product/shop/quantity/hold-days": None}},
    },
}
ANSWER = {"chose": "long", "said": "Five days.", "at": "2026-12-01T22:16:34+01:00", "where": "ai:claude/session-1"}
QUANTITY = {"id": "hold-days", "says": "Days a hold lasts.", "is": 5, "unit": "days"}


class Fake:
    """`V1History` over files by revision: `rev` holds each path's text, `<rev>^` the state before it."""

    def __init__(self, files: dict[str, Mapping[str, object]], commits: dict[str, list[tuple[str, int]]], *, moved: bool = False) -> None:
        self.files, self.commits, self.was_moved = files, commits, moved

    def moved(self, path: str) -> bool:
        return self.was_moved

    def answer_commits(self, path: str) -> list[tuple[str, int]]:
        return self.commits.get(path, [("c1", 1)])

    def read(self, rev: str, path: str) -> str | None:
        if rev not in self.files:
            raise LookupError(rev)
        data = self.files[rev].get(path)
        return None if data is None else data if isinstance(data, str) else any_yaml.dump(data)


def history(*, before: Mapping[str, object] | None = None, commits: Mapping[str, list[tuple[str, int]]] | None = None) -> V1History:
    """One commit `c1` writes the answered decision and the quantity it creates."""
    after = {HOLD: {**ASKED, "answers": [ANSWER]}, HOLD_QUANTITY: [QUANTITY]}
    return Fake({"c1": after, "c1^": before or {HOLD: ASKED}}, dict(commits or {}))


def history_with(answer: Mapping[str, object], proposal: Mapping[str, object] | None = None) -> V1History:
    """A history whose answer commit holds `answer` (and, when given, a proposal the parent did not have)."""
    asked = {**ASKED, **({"proposal": proposal} if proposal else {})}
    after = {HOLD: {**asked, "answers": [answer]}, HOLD_QUANTITY: [QUANTITY]}
    return Fake({"c1": after, "c1^": {HOLD: ASKED}}, {})


def proposed() -> V1History:
    return history_with(ANSWER, {"chose": "long", "why": "Five days."})


def kb(tmp_path: Path, answers: Sequence[Mapping[str, object]] | None = None, **decision: object) -> Path:
    return small(
        tmp_path,
        {HOLD: {**ASKED, "answers": answers if answers is not None else [ANSWER], **decision}, HOLD_QUANTITY: [QUANTITY]},
    )


def test_an_answer_that_creates_its_target_is_an_event_with_an_absent_base(tmp_path: Path) -> None:
    conversion = convert_kb(kb(tmp_path), history=history())
    assert conversion.invalid == []
    (key, data), *rest = conversion.events.items()
    assert not rest
    event = read_event(key, data)
    assert event.text("operation") == "answer"
    assert event.text("by") == "owner"
    assert event.text("at") == "2026-12-01T22:16:34+01:00"
    assert event.text("where") == "ai:claude/session-1"
    assert event.text("said") == "Five days."
    assert event.child("base").data == {"parameter/hold-days": None}
    assert event.child("before").data["parameter/hold-days"] is None
    assert [(row.v1, row.emitted) for row in conversion.answers] == [("product/shop/decision/hold", True)]
    waiting = {(row.v1, row.name) for row in conversion.fields if row.status == "awaiting-4b"}
    assert ("product/shop/decision/hold", "answers") not in waiting


def chosen(conversion: Conversion, option: str) -> dict[str, Value]:
    options = (mapping(item) for item in sequence(conversion.entries["decision/hold"]["options"]))
    return next(item for item in options if item["id"] == option)


def test_the_creating_option_states_the_placement(tmp_path: Path) -> None:
    conversion = convert_kb(kb(tmp_path), history=history())
    assert mapping(mapping(chosen(conversion, "long")["sets"])["parameter/hold-days"])["area"] == "shop"


def test_an_answer_that_sets_nothing_is_an_event_on_the_decision_alone(tmp_path: Path) -> None:
    asked = {"question": "Keep it small?", "options": {"yes": {"label": "Yes"}, "no": {"label": "No"}}}
    answer = {"chose": "yes", "said": "Yes.", "at": "2026-12-02T10:00:00+00:00", "where": "ai:claude/s"}
    files = {HOLD: {**asked, "answers": [answer]}}
    fake = Fake({"c1": files, "c1^": {HOLD: asked}}, {})
    conversion = convert_kb(small(tmp_path, cast("dict[str, object]", files)), history=fake)
    (data,) = conversion.events.values()
    assert set(mapping(data["before"])) == {"decision/hold"}
    assert "base" not in data


def test_listed_answers_carry_the_reason(tmp_path: Path) -> None:
    cases = {
        "a chain of switches": (kb(tmp_path / "chain", [ANSWER, {**ANSWER, "chose": "short"}]), history()),
        "a delegation": (kb(tmp_path / "delegated", [{**ANSWER, "delegated": "product/shop/decision/other"}]), history()),
        "edited": (kb(tmp_path / "edited", question="How many days is a hold?"), history()),
        "existed": (kb(tmp_path / "existed"), history(before={HOLD: ASKED, HOLD_QUANTITY: [{**QUANTITY, "is": 4}]})),
        "no parent": (kb(tmp_path / "root"), Fake({"c1": {HOLD: {**ASKED, "answers": [ANSWER]}, HOLD_QUANTITY: [QUANTITY]}}, {})),
        "proposed in the answer commit": (kb(tmp_path / "proposed"), proposed()),
        "another answer then": (kb(tmp_path / "other"), history_with({**ANSWER, "chose": "short"})),
        "two in one commit": (kb(tmp_path / "two"), history(commits={HOLD: [("c1", 2)]})),
    }
    for name, (root, fake) in cases.items():
        conversion = convert_kb(root, history=fake)
        assert conversion.events == {}, name
        assert conversion.invalid == [], name
        assert all(not row.emitted and row.reason for row in conversion.answers), name
        assert {row.v1 for row in conversion.answers} == {"product/shop/decision/hold"}, name


def test_without_history_no_answer_is_converted(tmp_path: Path) -> None:
    conversion = convert_kb(kb(tmp_path))
    assert conversion.events == {}
    assert [row.reason for row in conversion.answers] == ["no Git history was given"]


def imported(conversion: Conversion, root: Path) -> None:
    """The converted base and its answer events written through the v3 writer, as the switch will write them."""
    members = [
        {"address": address, "create": {key: item for key, item in data.items() if key not in {"id", "kind"}}}
        for address, data in sorted(conversion.entries.items())
    ]
    batch = {"members": members, "inspection": {"absent": [member["address"] for member in members]}}
    result = save_batch(
        root,
        read_baseline(root, bootstrap=True),
        cast("Value", batch),
        events=cast("dict[str, Value]", conversion.events),
        content=cast("dict[str, Value]", conversion.content),
    )
    assert result.can_save, result.findings


def choose(root: Path, option: str) -> None:
    display = review_cards(load(root), ["decision/hold"])
    result = answer_batch(root, [{"decision": "decision/hold", "option": option}], display.fingerprint, said="Switch.", by="owner")
    assert result.can_save, result.findings


def test_a_converted_answer_can_be_switched_and_withdrawn(tmp_path: Path) -> None:
    conversion = convert_kb(kb(tmp_path / "kb"), history=history())
    root = tmp_path / "v3/entries"
    root.mkdir(parents=True)
    imported(conversion, root)
    assert load(root).entries["parameter/hold-days"].value("value") == 5
    choose(root, "short")
    assert load(root).entries["parameter/hold-days"].value("value") == 3
    choose(root, "none")
    assert "parameter/hold-days" not in load(root).entries


def test_a_chain_back_to_a_creating_option_is_refused_by_v3_and_leaves_the_option_as_converted(tmp_path: Path) -> None:
    back = {**ANSWER, "at": "2026-12-04T09:00:00+00:00"}
    answers = [ANSWER, SWITCH, back]
    five, three = [{**QUANTITY, "is": 5}], [{**QUANTITY, "is": 3}]
    files: dict[str, Mapping[str, object]] = {
        "c1": {HOLD: {**ASKED, "answers": answers[:1]}, HOLD_QUANTITY: five},
        "c1^": {HOLD: ASKED},
        "c2": {HOLD: {**ASKED, "answers": answers[:2]}, HOLD_QUANTITY: three},
        "c2^": {HOLD: {**ASKED, "answers": answers[:1]}, HOLD_QUANTITY: five},
        "c3": {HOLD: {**ASKED, "answers": answers}, HOLD_QUANTITY: five},
        "c3^": {HOLD: {**ASKED, "answers": answers[:2]}, HOLD_QUANTITY: three},
    }
    fake = Fake(files, {HOLD: [("c1", 1), ("c2", 1), ("c3", 1)]})
    conversion = convert_kb(small(tmp_path, {HOLD: {**ASKED, "answers": answers}, HOLD_QUANTITY: five}), history=fake)
    assert conversion.events == {}
    assert {"could not replay"} == {"could not replay" for row in conversion.answers if "could not replay" in row.reason}
    assert "area" not in mapping(mapping(chosen(conversion, "long")["sets"])["parameter/hold-days"])


SWITCH = {"chose": "short", "said": "Three days.", "at": "2026-12-03T09:00:00+00:00", "where": "ai:claude/session-2"}


def chain_history(*, lost: bool = False, between: bool = False, first_is: float = 5, middle_is: float = 5) -> V1History:
    """Two commits: the first answers `long` and creates the quantity, the second switches to `short` (the quantity then says 3)."""
    first = {HOLD: {**ASKED, "answers": [ANSWER]}, HOLD_QUANTITY: [{**QUANTITY, "is": first_is}]}
    second = {HOLD: {**ASKED, "answers": [ANSWER, SWITCH]}, HOLD_QUANTITY: [{**QUANTITY, "is": 3}]}
    middle = {**first, HOLD_QUANTITY: [{**QUANTITY, "is": 9 if between else middle_is}]}
    files: dict[str, Mapping[str, object]] = {"c1": first, "c1^": {HOLD: ASKED}, "c2": {} if lost else second, "c2^": middle}
    return Fake(files, {HOLD: [("c1", 1), ("c2", 1)]})


def chain_kb(tmp_path: Path) -> Path:
    return small(
        tmp_path,
        {HOLD: {**ASKED, "answers": [ANSWER, SWITCH]}, HOLD_QUANTITY: [{**QUANTITY, "is": 3}]},
    )


def test_a_chain_of_switches_is_one_event_per_answer_that_follows_the_one_before(tmp_path: Path) -> None:
    conversion = convert_kb(chain_kb(tmp_path), history=chain_history())
    assert conversion.invalid == []
    assert [row.emitted for row in conversion.answers] == [True, True]
    first, second = sorted((read_event(key, data) for key, data in conversion.events.items()), key=lambda event: event.text("at"))
    assert first.text("said") == "Five days." and second.text("said") == "Three days."
    assert first.child("base").data == {"parameter/hold-days": None}
    assert second.records("supersedes")
    root = tmp_path / "v3"
    root.mkdir()
    imported(conversion, root)
    assert load(root).entries["parameter/hold-days"].value("value") == 3
    choose(root, "none")
    assert "parameter/hold-days" not in load(root).entries


def test_a_chain_is_listed_whole_when_one_answer_is_unproven(tmp_path: Path) -> None:
    conversion = convert_kb(chain_kb(tmp_path), history=chain_history(lost=True))
    assert conversion.events == {}
    assert all(not row.emitted and row.reason for row in conversion.answers)
    assert len(conversion.answers) == 2


def test_a_target_edited_between_two_answers_lists_the_chain(tmp_path: Path) -> None:
    conversion = convert_kb(chain_kb(tmp_path), history=chain_history(between=True))
    assert conversion.events == {}
    first, second = conversion.answers
    assert "edited between" in second.reason
    assert "superseded by the owner's answer 2" in first.reason


def test_a_delegation_removed_from_an_answer_since_still_lists_it(tmp_path: Path) -> None:
    delegated = {**ANSWER, "delegated": "product/shop/decision/other"}
    fake = Fake({"c1": {HOLD: {**ASKED, "answers": [delegated]}, HOLD_QUANTITY: [QUANTITY]}, "c1^": {HOLD: ASKED}}, {})
    conversion = convert_kb(kb(tmp_path), history=fake)
    assert conversion.events == {}
    assert "Git does not show" in conversion.answers[0].reason


def test_a_sibling_option_edited_since_lists_the_answer(tmp_path: Path) -> None:
    options = {**cast("Mapping[str, object]", ASKED["options"]), "none": {"label": "Destroy everything"}}
    conversion = convert_kb(kb(tmp_path, options=options), history=history())
    assert conversion.events == {}
    assert "edited after the answer" in conversion.answers[0].reason


def test_an_option_added_since_the_answer_is_not_on_its_receipt(tmp_path: Path) -> None:
    options = {**cast("Mapping[str, object]", ASKED["options"]), "later": {"label": "Added after the answer", "sets": {}}}
    conversion = convert_kb(kb(tmp_path / "kb", options=options), history=history())
    assert conversion.invalid == []
    (data,) = conversion.events.values()
    assert "Added after the answer" not in str(data["receipt"])
    assert "Five days" in str(data["receipt"])
    assert [row.emitted for row in conversion.answers] == [True]
    root = tmp_path / "v3"
    root.mkdir()
    imported(conversion, root)
    assert load(root).entries["parameter/hold-days"].value("value") == 5


def test_a_chain_whose_decision_gained_an_option_between_answers_imports(tmp_path: Path) -> None:
    later = {**cast("Mapping[str, object]", ASKED["options"]), "later": {"label": "Added after both answers", "sets": {}}}
    first = {HOLD: {**ASKED, "answers": [ANSWER]}, HOLD_QUANTITY: [{**QUANTITY, "is": 5}]}
    second = {HOLD: {**ASKED, "answers": [ANSWER, SWITCH]}, HOLD_QUANTITY: [{**QUANTITY, "is": 3}]}
    fake = Fake({"c1": first, "c1^": {HOLD: ASKED}, "c2": second, "c2^": first}, {HOLD: [("c1", 1), ("c2", 1)]})
    conversion = convert_kb(
        small(tmp_path / "kb", {HOLD: {**ASKED, "options": later, "answers": [ANSWER, SWITCH]}, HOLD_QUANTITY: [{**QUANTITY, "is": 3}]}),
        history=fake,
    )
    assert [row.emitted for row in conversion.answers] == [True, True]
    root = tmp_path / "v3"
    root.mkdir()
    imported(conversion, root)
    assert load(root).entries["parameter/hold-days"].value("value") == 3
    choose(root, "none")


def test_an_option_edited_or_removed_since_still_lists_the_answer(tmp_path: Path) -> None:
    options = dict(cast("Mapping[str, object]", ASKED["options"]))
    removed = {key: item for key, item in options.items() if key != "none"}
    for name, changed in {"removed": removed, "edited": {**options, "short": {"label": "Four days"}}}.items():
        conversion = convert_kb(kb(tmp_path / name, options=changed), history=history())
        assert conversion.events == {}, name
        assert "edited after the answer" in conversion.answers[0].reason, name


def test_a_target_left_other_than_the_option_prescribes_lists_the_chain(tmp_path: Path) -> None:
    for name, fake in {
        "edited in the answer commit": chain_history(first_is=9, middle_is=9),
        "retyped between": chain_history(middle_is=5.0),
    }.items():
        conversion = convert_kb(chain_kb(tmp_path / name.replace(" ", "-")), history=fake)
        assert conversion.events == {}, name
        assert all(row.reason for row in conversion.answers), name


def test_an_option_meaning_edited_since_the_answer_lists_it(tmp_path: Path) -> None:
    """`delegates` is meaning beside `label` and `sets` (src/ogy/meaning.py): adding it later changes what choosing the option does."""
    options = {**cast("Mapping[str, object]", ASKED["options"])}
    options["long"] = {**cast("Mapping[str, object]", options["long"]), "delegates": ["product/shop/decision/other"]}
    conversion = convert_kb(kb(tmp_path, options=options), history=history())
    assert conversion.events == {}
    assert "edited after the answer" in conversion.answers[0].reason


def test_a_chosen_option_with_meaning_v3_does_not_hold_is_listed(tmp_path: Path) -> None:
    options = {**cast("Mapping[str, object]", ASKED["options"])}
    options["long"] = {**cast("Mapping[str, object]", options["long"]), "delegates": ["product/shop/decision/other"]}
    asked = {**ASKED, "options": options}
    files: dict[str, Mapping[str, object]] = {
        "c1": {HOLD: {**asked, "answers": [ANSWER]}, HOLD_QUANTITY: [QUANTITY]},
        "c1^": {HOLD: asked},
    }
    conversion = convert_kb(kb(tmp_path, options=options), history=Fake(files, {}))
    assert conversion.events == {}
    assert "does not hold" in conversion.answers[0].reason


def test_a_moved_decision_is_listed(tmp_path: Path) -> None:
    after = {HOLD: {**ASKED, "answers": [ANSWER]}, HOLD_QUANTITY: [QUANTITY]}
    conversion = convert_kb(kb(tmp_path), history=Fake({"c1": after, "c1^": {HOLD: ASKED}}, {}, moved=True))
    assert conversion.events == {}
    assert "was moved" in conversion.answers[0].reason


def test_a_question_edited_in_the_answer_commit_is_listed(tmp_path: Path) -> None:
    older = {**ASKED, "question": "How long is a hold, in days?"}
    files: dict[str, Mapping[str, object]] = {
        "c1": {HOLD: {**ASKED, "answers": [ANSWER]}, HOLD_QUANTITY: [QUANTITY]},
        "c1^": {HOLD: older},
    }
    conversion = convert_kb(kb(tmp_path), history=Fake(files, {}))
    assert conversion.events == {}
    assert "also edited the question" in conversion.answers[0].reason


def test_a_decision_created_in_the_answer_commit_is_listed(tmp_path: Path) -> None:
    """With no parent there is nothing to compare: a later option squashed into the same commit would pass as seen."""
    files: dict[str, Mapping[str, object]] = {"c1": {HOLD: {**ASKED, "answers": [ANSWER]}, HOLD_QUANTITY: [QUANTITY]}, "c1^": {}}
    conversion = convert_kb(kb(tmp_path), history=Fake(files, {}))
    assert conversion.events == {}
    assert "also created the decision" in conversion.answers[0].reason


def test_a_proposal_changed_in_the_answer_commit_lists_even_an_answer_that_sets_nothing(tmp_path: Path) -> None:
    asked = {**CHOICE, "proposal": {"chose": "yes", "why": "Small."}}
    parent = {**CHOICE, "proposal": {"chose": "no", "why": "Big."}}
    files: dict[str, Mapping[str, object]] = {"c1": {HOLD: {**asked, "answers": [OWNER_YES]}}, "c1^": {HOLD: parent}}
    conversion = convert_kb(small(tmp_path, {HOLD: {**asked, "answers": [OWNER_YES]}}), history=Fake(files, {}))
    assert conversion.events == {}
    assert "also edited the question, an option or the proposal" in conversion.answers[0].reason


def decided_case(tmp_path: Path, *, then: str | None, now: str, parent: str | bool | None = False) -> Conversion:
    """A choice-only answer to `yes`: its decided line reads `then` at the answer commit (`parent` before it) and `now` today."""

    def asked(line: str | None) -> dict[str, object]:
        yes = {"label": "Yes", **({"decided": line} if line else {})}
        return {**CHOICE, "options": {**CHOICE["options"], "yes": yes}}

    before = asked(then if parent is False else (None if parent is None or parent is True else parent))
    files: dict[str, Mapping[str, object]] = {"c1": {HOLD: {**asked(then), "answers": [OWNER_YES]}}, "c1^": {HOLD: before}}
    return convert_kb(small(tmp_path, {HOLD: {**asked(now), "answers": [OWNER_YES]}}), history=Fake(files, {}))


def test_a_decided_line_reworded_since_the_answer_lists_it(tmp_path: Path) -> None:
    reworded = decided_case(tmp_path / "reworded", then="The starter card.", now="The starter review card.")
    assert reworded.events == {}
    assert "decided line" in reworded.answers[0].reason
    assert decided_case(tmp_path / "dropped", then="The starter card.", now="").events == {}


def test_a_decided_line_the_answer_commit_changed_lists_it(tmp_path: Path) -> None:
    """`ogy answer --decided` may write a line the option lacked; it must not rewrite one the owner already read."""
    changed = decided_case(
        tmp_path, then="Retire only after a replacement ships.", now="Retire only after a replacement ships.", parent="Retire."
    )
    assert changed.events == {}
    assert "also edited" in changed.answers[0].reason


def test_an_agents_answer_beside_a_listed_owner_answer_does_not_claim_it_stays_in_force(tmp_path: Path) -> None:
    agent = {**OWNER_YES, "at": "2026-12-09T10:00:00+00:00", "delegated": "product/shop/decision/grant"}
    both = cast("dict[str, object]", {HOLD: {**CHOICE, "answers": [OWNER_YES, agent], "question": "Edited since?"}})
    conversion = convert_kb(small(tmp_path, both), history=choice_history([OWNER_YES, agent]))
    owner, listed = conversion.answers
    assert not owner.emitted
    assert "no v3 effect" in listed.reason
    assert "stays in force" not in listed.reason


def test_a_decided_line_written_with_or_after_the_answer_is_not_a_change(tmp_path: Path) -> None:
    assert decided_case(tmp_path / "later", then=None, now="Written later.").events
    assert decided_case(tmp_path / "with", then="Written with the answer.", now="Written with the answer.", parent=None).events


def test_answers_out_of_time_order_are_listed(tmp_path: Path) -> None:
    earlier = {**SWITCH, "at": "2026-11-30T09:00:00+00:00"}
    kb_root = small(tmp_path, {HOLD: {**ASKED, "answers": [ANSWER, earlier]}, HOLD_QUANTITY: [{**QUANTITY, "is": 3}]})
    conversion = convert_kb(kb_root, history=chain_history())  # SWITCH is later than ANSWER; `earlier` is not
    assert conversion.events == {}
    assert all("order of their times" in row.reason for row in conversion.answers)


def test_malformed_history_is_listed_not_raised(tmp_path: Path) -> None:
    fake = Fake({"c1": {HOLD: "answers: [unclosed"}, "c1^": {HOLD: ASKED}}, {})
    conversion = convert_kb(kb(tmp_path), history=fake)
    assert conversion.events == {}
    assert "could not be read or parsed" in conversion.answers[0].reason


AGENT = {**SWITCH, "delegated": "product/shop/decision/grant"}


def test_an_agents_answer_whose_option_changes_the_targets_leaves_the_owners_answer_listed_and_no_proposal(tmp_path: Path) -> None:
    root = small(tmp_path, {HOLD: {**ASKED, "answers": [ANSWER, AGENT]}, HOLD_QUANTITY: [{**QUANTITY, "is": 3}]})
    conversion = convert_kb(root, history=chain_history())
    owner, agent = (row.reason for row in conversion.answers)
    assert conversion.events == {}
    assert (
        "reads otherwise today" in owner
    )  # the agent's change must not be attributed to the owner, even where v3 cannot tell the two apart
    assert "reads otherwise today" in agent
    assert "proposal" not in conversion.entries["decision/hold"]


CHOICE = {"question": "Keep it small?", "options": {"yes": {"label": "Yes"}, "no": {"label": "No"}}}
OWNER_YES = {"chose": "yes", "said": "Yes.", "at": "2026-12-02T10:00:00+00:00", "where": "ai:claude/s"}


def choice_history(answers: Sequence[Mapping[str, object]], *, lost: int | None = None) -> V1History:
    """One commit per answer of a choice-only decision; commit `lost` has no decision in it."""
    files: dict[str, Mapping[str, object]] = {}
    for number in range(1, len(answers) + 1):
        files[f"c{number}"] = {} if lost == number else {HOLD: {**CHOICE, "answers": answers[:number]}}
        files[f"c{number}^"] = {HOLD: {**CHOICE, "answers": answers[: number - 1]}}
    return Fake(files, {HOLD: [(f"c{number}", 1) for number in range(1, len(answers) + 1)]})


def test_an_agents_answer_that_sets_what_the_owners_set_writes_nothing(tmp_path: Path) -> None:
    agent = {**OWNER_YES, "at": "2026-12-09T10:00:00+00:00", "delegated": "product/shop/decision/grant"}
    root = small(tmp_path, {HOLD: {**CHOICE, "answers": [OWNER_YES, agent]}})
    conversion = convert_kb(root, history=choice_history([OWNER_YES, agent]))
    assert len(conversion.events) == 1
    owner, listed = conversion.answers
    assert owner.emitted and not listed.emitted
    assert "no v3 effect" in listed.reason
    assert "proposal" not in conversion.entries["decision/hold"]


def test_an_agents_answer_alone_is_the_decisions_pending_proposal(tmp_path: Path) -> None:
    agent = {**OWNER_YES, "chose": "no", "delegated": "product/shop/decision/grant"}
    asked = {**CHOICE, "proposal": {"chose": "yes", "why": "Small is easy."}}
    root = small(tmp_path, {HOLD: {**asked, "answers": [agent]}})
    fake = Fake({"c1": {HOLD: {**asked, "answers": [agent]}}, "c1^": {HOLD: asked}}, {})
    conversion = convert_kb(root, history=fake)
    assert conversion.events == {}
    proposal = mapping(conversion.entries["decision/hold"]["proposal"])
    assert proposal["chose"] == "no"
    assert proposal["why"] == "Small is easy."  # the reason v1 gave for `yes` is kept as written
    assert any("answered no under product/shop/decision/grant" in note.text and "v1 proposed yes" in note.text for note in conversion.notes)
    assert "pending proposal" in conversion.answers[0].reason


def test_an_owner_answer_that_follows_an_unproven_one_is_carried_alone(tmp_path: Path) -> None:
    second = {**OWNER_YES, "chose": "no", "at": "2026-12-03T10:00:00+00:00"}
    root = small(tmp_path, {HOLD: {**CHOICE, "answers": [OWNER_YES, second]}})
    conversion = convert_kb(root, history=choice_history([OWNER_YES, second], lost=1))
    assert [row.emitted for row in conversion.answers] == [False, True]
    assert "superseded by the owner's answer 2" in conversion.answers[0].reason
    assert len(conversion.events) == 1


def test_two_answers_in_one_commit_are_unproven_but_the_agents_beside_one_is_not_the_owners(tmp_path: Path) -> None:
    agent = {**OWNER_YES, "chose": "no", "at": "2026-12-03T10:00:00+00:00", "delegated": "product/shop/decision/grant"}
    both = cast("dict[str, object]", {HOLD: {**CHOICE, "answers": [OWNER_YES, agent]}})
    root = small(tmp_path, both)
    conversion = convert_kb(root, history=Fake({"c1": both, "c1^": {HOLD: CHOICE}}, {HOLD: [("c1", 2)]}))
    assert conversion.events == {}
    assert "shares its commit" in conversion.answers[0].reason


def test_the_answer_receipts_name_the_constitution_area_the_base_will_have(tmp_path: Path) -> None:
    """The snapshot an event is built against reads the converted `base.yml` (area/principles), never v3's default area/constitution."""
    assert convert_kb(kb(tmp_path), history=history()).events
    assert converted_context().constitution == "area/principles"


STAMPED = {**QUANTITY, "agreed": {"at": "2026-12-01T22:16:34+01:00", "where": "ai:claude/session-1", "said": "Five days.", "hash": "abc"}}


def confirmed_history(*, after: Mapping[str, object]) -> V1History:
    """The quantity stood as the option prescribes before the answer; the answer commit changed `after` in it."""
    first = {HOLD: {**ASKED, "answers": [ANSWER]}, HOLD_QUANTITY: [after]}
    return Fake({"c1": first, "c1^": {HOLD: ASKED, HOLD_QUANTITY: [QUANTITY]}}, {})


def test_a_target_the_answer_only_stamped_is_confirmed_not_created(tmp_path: Path) -> None:
    conversion = convert_kb(kb(tmp_path), history=confirmed_history(after=STAMPED))
    (event,) = (mapping(item) for item in conversion.events.values())
    target = "quantity/hold-days"
    assert mapping(event["before"]).get(target) == mapping(event["after"]).get(target)
    assert conversion.answers[0].emitted


def test_a_target_the_answer_commit_changed_beyond_its_stamp_lists_the_answer(tmp_path: Path) -> None:
    conversion = convert_kb(kb(tmp_path), history=confirmed_history(after={**STAMPED, "unit": "weeks"}))
    assert conversion.events == {}
    assert "more than its stamp" in conversion.answers[0].reason


def test_a_target_that_stood_otherwise_before_the_answer_lists_the_answer(tmp_path: Path) -> None:
    older = {**QUANTITY, "is": 9}
    first = {HOLD: {**ASKED, "answers": [ANSWER]}, HOLD_QUANTITY: [STAMPED]}
    conversion = convert_kb(kb(tmp_path), history=Fake({"c1": first, "c1^": {HOLD: ASKED, HOLD_QUANTITY: [older]}}, {}))
    assert conversion.events == {}
    assert "more than its stamp" in conversion.answers[0].reason


PART = "product/shop/workflow/keeping/step/check"


WORKFLOW = "product/shop/workflow/keeping.yml"


def part_case(tmp_path: Path, *, left: str, now: str = "Check the hold.") -> Conversion:
    """The answer sets a workflow step (a part: no v3 entry of its own); the step reads `left` at the answer commit and `now` today."""
    options = {**cast("Mapping[str, object]", ASKED["options"])}
    long = cast("Mapping[str, Mapping[str, object]]", options["long"])
    options["long"] = {**long, "sets": {**long["sets"], PART: {"says": "Check the hold."}}}
    asked = {**ASKED, "options": options}

    def flow(says: str) -> dict[str, object]:
        return {"says": "Hold a pet.", "start": "check", "steps": {"check": {"says": says, "actor": "product/shared/actor/owner"}}}

    files: dict[str, Mapping[str, object]] = {
        "c1": {HOLD: {**asked, "answers": [ANSWER]}, HOLD_QUANTITY: [QUANTITY], WORKFLOW: flow(left)},
        "c1^": {HOLD: asked, WORKFLOW: flow("Before.")},
    }
    root = small(tmp_path, {HOLD: {**asked, "answers": [ANSWER]}, HOLD_QUANTITY: [QUANTITY], WORKFLOW: flow(now)})
    return convert_kb(root, history=Fake(files, {}))


def test_an_effect_the_converted_option_does_not_hold_is_skipped(tmp_path: Path) -> None:
    """A part has no entry of its own in v3: the answer is carried with the targets that do, once Git shows the part as prescribed."""
    assert part_case(tmp_path, left="Check the hold.").answers[0].emitted


def test_a_workflow_part_is_proven_like_an_entry(tmp_path: Path) -> None:
    assert "independent edit" in part_case(tmp_path / "left", left="Something else.").answers[0].reason
    assert "no longer reads" in part_case(tmp_path / "now", left="Check the hold.", now="Edited later.").answers[0].reason
