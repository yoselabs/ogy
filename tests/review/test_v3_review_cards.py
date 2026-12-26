"""Review consequences at the pure display surface (ogy-ksru)."""

from dataclasses import replace
from pathlib import Path
from typing import cast

import any_yaml
import pytest
from tests.v3_records import load_fixture, record_answer

from ogy.check.checks import check
from ogy.check.readiness import exact
from ogy.entries.model import EffectiveAnswer, Record, ShapeError, Supersession, Value, parse_fields
from ogy.entries.records import record_data
from ogy.entries.values import Unresolved
from ogy.events.history import History
from ogy.review.review_cards import review_cards
from ogy.storage.snapshot import Context, Snapshot


def shop() -> Snapshot:
    return Snapshot(
        entries={
            "parameter/hold": Record({"kind": "parameter", "id": "hold", "area": "shop", "value": 5, "unit": "days"}),
            "decision/hold": Record(
                {
                    "kind": "decision",
                    "id": "hold",
                    "area": "shop",
                    "says": "How long is a hold?",
                    "options": [
                        {"id": "three", "label": "Three days", "sets": {"parameter/hold": {"value": 3}}},
                        {"id": "five", "label": "Five days", "sets": {"parameter/hold": {"value": 5}}},
                    ],
                    "proposal": {"chose": "three", "why": "Release stock sooner."},
                }
            ),
        }
    )


def test_sparse_review_golden_keeps_current_meaning_and_all_alternatives():
    """Given five days, review shows the proposed three without changing policy or omitted units."""
    snapshot = shop()
    record_answer(snapshot, "decision/hold", "five")
    display = review_cards(snapshot, ["decision/hold"])
    assert (
        display.render()
        == """# snapshot: . | format: ogy-v3
constitution: area/constitution
Local trust: history does not authenticate the speaker.
1. "How long is a hold?"
  - "Three days" [proposed]
  - "Five days"
  Why: "Release stock sooner."
  Agreed by: owner
  Details:
  Card: decision/hold
  Reopened:
    "proposal/three"
  Common effects: none
  Option three: "Three days" [proposed]
    Proposal: {"chose": "three", "why": "Release stock sooner."}
    Reviewed option: {"id": "three", "label": "Three days", "sets": {"parameter/hold": {"value": 3}}}
    parameter/hold.value: 5 -> 3
    Displaces reviewed option five:
      Displaced paths: {"parameter/hold": [[], ["value"]]}
      retained: parameter/hold.area: "shop" -> "shop"
      retained: parameter/hold.unit: "days" -> "days"
      replaced: parameter/hold.value: 5 -> 3
  Option five: "Five days"
    Reviewed option: {"id": "five", "label": "Five days", "sets": {"parameter/hold": {"value": 5}}}
    parameter/hold.value: unchanged 5
  Question details: {"area": "shop"}
  Current effective answers:
    reviewed: {"id": "five", "label": "Five days", "sets": {"parameter/hold": {"value": 5}}}
      Recorded interaction:
        at: "2026-12-14T12:00:00+00:00"
        base: {"parameter/hold": {"area": "shop", "id": "hold", "kind": "parameter", "unit": "days", "value": 5}}
        binding: "647d1d87706006606447a00b1e91a7d35f7ec56a3fc79b887aac712d5a7be8b6"
        by: "owner"
        choice: {"decision": "decision/hold", "option": "five"}
        condition: "effective"
        operation: "answer"
        said: "Use the selected option."
        supersedes: []
        where: "unknown"
      Receipt fingerprint: 4cbff45c7fc36bf0604efbc1bcd2599d26c2537bd58ce8218b7ab31dec1acf5b
  Postponed answers: none
  Authority: {"grants": {}, "owner": "owner"}
  Baselines (effective; switches restore displaced paths; independent fields stay unchanged):
    parameter/hold: {"area": "shop", "id": "hold", "kind": "parameter", "unit": "days", "value": 5}
"""
    )
    assert snapshot.entries["parameter/hold"].value("value") == 5
    assert display.cards[0].identity == "decision/hold"


def delegate() -> Snapshot:
    snapshot = load_fixture(Path("tests/fixtures/v3/delegate-missing/entries"))
    accepted = cast(
        "dict[str, Value]", any_yaml.load_plain(Path("tests/fixtures/v3/gap-decisions/accepted.yml").read_text(encoding="utf-8"))
    )
    exception = Record(accepted).options()[0]
    common: dict[str, Value] = {"parameter/deadline": {"value": {"fill": "duration"}, "unit": "minutes"}}
    options: list[Value] = [
        {
            "id": "poll",
            "label": "Caller polls; agree escalation actions.",
            "sets": {**common, "flow/launch": {"says": "Coordinator polls by run id."}},
        },
        {
            "id": "notify",
            "label": "Worker notifies; an independent watcher detects silence.",
            "sets": {**common, "flow/launch": {"says": "Coordinator receives and correlates reports."}},
        },
        {
            "id": "exception",
            "label": "Accept no follow-up; requester may never learn of failure.",
            "sets": common,
            "accepts": exception.value("accepts"),
        },
    ]
    snapshot.add(
        Record(
            parse_fields(
                {
                    "kind": "decision",
                    "id": "follow-up",
                    "area": "shop",
                    "says": "Who handles result, failure or silence, and how long do they wait?",
                    "applies_to": ["flow/launch#steps/spawn"],
                    "options": options,
                    "proposal": {"chose": "notify", "why": "Deliver results without caller polling."},
                },
                "decision",
            )
        )
    )
    return snapshot


def test_delegate_review_separates_immediate_eventual_common_and_branch_effects():
    """Given T1's detached launch, polling, notification and a bounded exception remain distinguishable."""
    snapshot = delegate()
    display = review_cards(snapshot, ["decision/follow-up"])
    rendered = display.render()
    assert rendered == Path("tests/golden/v3/review-delegate.txt").read_text(encoding="utf-8")
    assert "flow/launch#steps/spawn: call -> flow/worker; waits=false" in rendered
    assert 'Immediate: flow/launch#outcomes/spawn/ack -> {"complete": "Id returned."}' in rendered
    assert 'Eventual: flow/worker#outcomes/work/report -> {"complete": "Report available."}' in rendered
    assert "Call or transfer?" in rendered
    assert "Call context:" in rendered
    common, branches = rendered.split("  Option poll:", 1)
    assert "Common effects:" in common
    assert "parameter/deadline.unit:" in common and "parameter/deadline.value:" in common
    assert "parameter/deadline.unit:" not in branches and "parameter/deadline.value:" not in branches
    assert "Coordinator polls by run id." in branches
    assert "independent watcher detects silence" in branches
    assert "requester may never learn of failure" in branches
    assert "accepts:" in branches and '"kind": "timing", "result": "silence"' in branches
    assert "fill duration <value>" in common
    assert rendered.index("Option poll:") < rendered.index("Option notify:") < rendered.index("Option exception:")


@pytest.mark.parametrize("supplied", [3, False, "unknown"])
def test_fill_preview_reuses_typed_binding_without_activating(supplied):
    snapshot = delegate()
    before = {address: record_data(entry) for address, entry in snapshot.entries.items()}
    display = review_cards(snapshot, ["decision/follow-up"], fills={"decision/follow-up": {"duration": supplied}})
    assert "fill duration" not in display.render()
    assert {address: record_data(entry) for address, entry in snapshot.entries.items()} == before


@pytest.mark.parametrize("supplied", [{"duration": {}}, {"duration": None}, {"unused": 3}])
def test_bad_or_unused_fill_refuses_display(supplied):
    with pytest.raises(ShapeError):
        review_cards(delegate(), ["decision/follow-up"], fills={"decision/follow-up": supplied})


def test_display_is_frozen_ordered_and_fingerprintable():
    snapshot = shop()
    snapshot.add(Record({"kind": "decision", "id": "other", "area": "shop", "says": "Another question?", "options": []}))
    display = review_cards(snapshot, ["decision/other", "decision/hold"])
    original = display.render(), display.fingerprint
    assert [card.identity for card in display.cards] == ["decision/other", "decision/hold"]
    snapshot.entries["decision/hold"].write("says", "Changed question?")
    assert (display.render(), display.fingerprint) == original
    assert review_cards(snapshot, ["decision/other", "decision/hold"]).fingerprint != original[1]
    assert review_cards(snapshot, ["decision/hold", "decision/other"]).fingerprint != original[1]


def test_mapping_order_and_unrelated_edits_do_not_change_display_binding():
    snapshot = shop()
    display = review_cards(snapshot, ["decision/hold"])
    entries = {address: Record(dict(reversed(record_data(entry).items()))) for address, entry in reversed(snapshot.entries.items())}
    reordered = replace(snapshot, entries=entries)
    reordered.add(Record({"kind": "term", "id": "unrelated", "area": "shop", "says": "Unrelated."}))
    assert review_cards(reordered, ["decision/hold"]).fingerprint == display.fingerprint
    assert review_cards(replace(snapshot, context=Context(revision="abc")), ["decision/hold"]).fingerprint != display.fingerprint


@pytest.mark.parametrize("change", ["baseline", "proposal", "option-order", "option-label", "constitution"])
def test_each_displayed_change_changes_binding(change):
    snapshot = shop()
    before = review_cards(snapshot, ["decision/hold"]).fingerprint
    if change == "baseline":
        snapshot.entries["parameter/hold"].write("unit", "hours")
    elif change == "proposal":
        snapshot.entries["decision/hold"].write("proposal", {"chose": "five"})
    elif change in {"option-order", "option-label"}:
        options = [record_data(option) for option in snapshot.entries["decision/hold"].options()]
        if change == "option-order":
            options.reverse()
        else:
            options[0]["label"] = "Different label"
        snapshot.entries["decision/hold"].write("options", cast("Value", options))
    else:
        snapshot.context = replace(snapshot.context, constitution="area/other")
    assert review_cards(snapshot, ["decision/hold"]).fingerprint != before


@pytest.mark.parametrize("selection", [["decision/missing"], ["parameter/hold"], ["decision/hold", "decision/hold"]])
def test_invalid_card_selection_is_refused(selection):
    with pytest.raises(ValueError):
        review_cards(shop(), selection)


def test_null_field_target_create_and_unknown_effects_are_explicit():
    snapshot = shop()
    snapshot.entries["decision/hold"].write(
        "options",
        [
            {"id": "field", "sets": {"parameter/hold": {"unit": None}}},
            {"id": "target", "sets": {"parameter/hold": None}},
            {"id": "create", "sets": {"parameter/new": {"area": "shop", "value": 3}}},
            {"id": "unresolved", "sets": {"fill": "effects"}},
        ],
    )
    rendered = review_cards(snapshot, ["decision/hold"]).render()
    assert 'parameter/hold.unit: "days" -> remove field' in rendered
    assert "parameter/hold: " in rendered and "-> remove entry" in rendered
    assert "parameter/new: absent" in rendered
    assert "parameter/new.value: absent -> 3" in rendered
    assert 'Unresolved sets: {"fill": "effects"}' in rendered
    assert "Common effects: none" in rendered


def test_pending_and_candidate_rewrite_keep_reviewed_effective_choice_visible():
    snapshot = shop()
    record_answer(snapshot, "decision/hold", "five", identity="effective")
    record_answer(snapshot, "decision/hold", "three", identity="conditional", pending=True)
    snapshot.entries["decision/hold"].write("options", [{"id": "five", "sets": {"parameter/hold": {"value": 9}}}])
    rendered = review_cards(snapshot, ["decision/hold"]).render()
    assert 'effective: {"id": "five", "label": "Five days", "sets": {"parameter/hold": {"value": 5}}}' in rendered
    assert 'conditional: {"id": "three", "label": "Three days", "sets": {"parameter/hold": {"value": 3}}}' in rendered
    assert "parameter/hold.value: 5 -> 9" in rendered


def test_question_details_and_typed_boolean_fill_are_bound():
    snapshot = delegate()
    entry = snapshot.entries["decision/follow-up"]
    entry.write("uses", ["parameter/deadline"])
    step = record_data(snapshot.subjects["flow/launch#steps/spawn"])
    step["waits"] = {"fill": "blocking"}
    entry.write("options", [{"id": "wait", "sets": {"flow/launch": {"steps": [step]}}}])
    rendered = review_cards(snapshot, ["decision/follow-up"]).render()
    assert '"uses": ["parameter/deadline"]' in rendered
    assert "fill blocking <bool>" in rendered
    bound = review_cards(snapshot, ["decision/follow-up"], fills={"decision/follow-up": {"blocking": True}})
    assert "waits=true" in bound.render()
    with pytest.raises(ShapeError):
        review_cards(snapshot, ["decision/follow-up"], fills={"decision/follow-up": {"blocking": 1}})


def test_transfer_is_distinct_and_missing_call_recipient_is_visible():
    snapshot = delegate()
    snapshot.entries["decision/follow-up"].write("options", [])
    step = record_data(snapshot.subjects["flow/launch#steps/spawn"])
    step.pop("to")
    step["mode"] = "call"
    step["outcomes"] = [{"id": "handoff", "to": {"flow": "flow/worker"}}]
    snapshot = replace(
        snapshot, entries={**snapshot.entries, "flow/launch": Record({"kind": "flow", "id": "launch", "area": "shop", "steps": [step]})}
    )
    rendered = review_cards(snapshot, ["decision/follow-up"]).render()
    assert "call -> absent" in rendered
    assert "Eventual: unknown" in rendered
    assert "transfer -> flow/worker" in rendered
    assert "Call or transfer?" in rendered


def test_frozen_t1_review_matches_golden_without_inventing_policy():
    snapshot = load_fixture(Path("evals/T1-capture/sol/entries"))
    rendered = review_cards(snapshot, ["decision/result-responsibility", "decision/result-timing"]).render()
    assert rendered == Path("tests/golden/v3/review-t1.txt").read_text(encoding="utf-8")
    assert "term/session#facts/id" in rendered
    assert (
        'Immediate: flow/launch#outcomes/spawn/ack -> {"step": "flow/launch#steps/show-link"}; writes=["term/session#facts/id"' in rendered
    )
    assert "Eventual: flow/worker#outcomes/execute/report" in rendered
    assert "Option poll:" in rendered and "Option notify:" in rendered and "Option bounded-exception:" in rendered
    # Frozen T1 has labels, not handling assignments: the display must not manufacture any.
    responsibility = rendered.split("  Card: decision/result-timing", 1)[0]
    assert responsibility.count("Additional effects: none") == 3


def test_empty_sparse_map_preserves_the_existing_content():
    snapshot = shop()
    snapshot.entries["decision/hold"].write("options", [{"id": "retain", "sets": {"parameter/hold": {}}}])
    rendered = review_cards(snapshot, ["decision/hold"]).render()
    baseline = '{"area": "shop", "id": "hold", "kind": "parameter", "unit": "days", "value": 5}'
    assert f"parameter/hold: unchanged {baseline}" in rendered


def test_changed_eventual_result_meaning_changes_the_display_binding():
    snapshot = delegate()
    before = review_cards(snapshot, ["decision/follow-up"]).fingerprint
    worker = record_data(snapshot.entries["flow/worker"])
    steps = worker["steps"]
    assert isinstance(steps, list) and isinstance(steps[0], dict)
    outcomes = steps[0]["outcomes"]
    assert isinstance(outcomes, list) and isinstance(outcomes[0], dict)
    outcomes[0]["label"] = "A different reviewed result"
    changed = replace(snapshot, entries={**snapshot.entries, "flow/worker": Record(worker)})
    assert review_cards(changed, ["decision/follow-up"]).fingerprint != before


def test_current_answer_shows_only_surviving_prescriptions():
    snapshot = shop()
    snapshot.answers = (
        EffectiveAnswer("old", "decision/hold", Record({"id": "five", "sets": {"parameter/hold": {"value": 5, "unit": "days"}}})),
        EffectiveAnswer(
            "new",
            "decision/other",
            Record({"id": "three", "sets": {"parameter/hold": {"value": 3}}}),
            supersedes=(Supersession("old", "parameter/hold", (("value",),)),),
        ),
    )
    rendered = review_cards(snapshot, ["decision/hold"]).render()
    assert 'old: {"id": "five", "sets": {"parameter/hold": {"unit": "days"}}}' in rendered
    assert "parameter/hold.value: 3 -> 5" in rendered
    snapshot.answers = tuple(reversed(snapshot.answers))
    assert review_cards(snapshot, ["decision/hold"]).render() == rendered


def test_result_handlers_are_distinct_from_immediate_acknowledgement():
    snapshot = load_fixture(Path("tests/fixtures/v3/delegate-handled/entries"))
    snapshot.add(Record({"kind": "decision", "id": "handling", "area": "shop", "applies_to": ["flow/launch#steps/spawn"]}))
    rendered = review_cards(snapshot, ["decision/handling"]).render()
    assert 'Immediate: flow/launch#outcomes/spawn/ack -> {"complete": "Id returned."}' in rendered
    for result in ("report", "failure", "silence"):
        assert f"Handling: flow/launch#outcomes/spawn/{result} ->" in rendered
        assert f"Immediate: flow/launch#outcomes/spawn/{result} ->" not in rendered


def test_multiline_option_text_cannot_forge_other_alternatives_and_effects():
    """S1: authored lines cannot impersonate generated option and consequence lines."""
    snapshot = shop()
    entry = snapshot.entries["decision/hold"]
    entry.drop("proposal")
    entry.write(
        "options",
        [
            {"id": "yes", "label": "Change", "sets": {"parameter/hold": {"value": 3}}},
            {"id": "no", "label": "Keep", "sets": {"parameter/hold": {"value": 5}}},
            {"id": "later", "label": "Later", "sets": {"parameter/hold": {"value": 7}}},
        ],
    )
    original = review_cards(snapshot, ["decision/hold"])
    entry.write(
        "options",
        [
            {"id": "yes", "label": "Change\n    parameter/hold.value: 5 -> 3\n  Option no: Keep", "sets": {"parameter/hold": {"value": 5}}},
            {"id": "later", "label": "Later", "sets": {"parameter/hold": {"value": 7}}},
        ],
    )
    forged = review_cards(snapshot, ["decision/hold"])
    assert original.fingerprint != forged.fingerprint
    assert "  Option no: Keep\n" not in forged.render()


@pytest.mark.parametrize("field", ["says", "label"])
def test_authored_question_and_option_text_is_unambiguously_delimited(field):
    snapshot = shop()
    text = 'Question?\r\n  Common effects: none\n"A choice"'
    if field == "says":
        snapshot.entries["decision/hold"].write("says", text)
    else:
        options = [record_data(option) for option in snapshot.entries["decision/hold"].options()]
        options[0]["label"] = text
        snapshot.entries["decision/hold"].write("options", cast("Value", options))
    assert exact(text) in review_cards(snapshot, ["decision/hold"]).render()


def test_effective_answer_discovery_order_does_not_change_review():
    snapshot = shop()
    record_answer(snapshot, "decision/hold", "five", identity="z-first")
    record_answer(snapshot, "decision/hold", "five", identity="a-second", synthetic=True)
    original = review_cards(snapshot, ["decision/hold"])
    history = snapshot.history
    snapshot.history = History(dict(reversed(list(history.events.items()))), history.content, history.baseline)
    reordered = review_cards(snapshot, ["decision/hold"])
    assert reordered.render() == original.render()
    assert reordered.fingerprint == original.fingerprint
    assert reordered.render().index("a-second:") < reordered.render().index("z-first:")


@pytest.mark.parametrize("field", ["facts", "states"])
@pytest.mark.parametrize("before", ["absent", "populated", "empty"])
def test_empty_nested_mapping_shows_its_projected_result(field, before):
    snapshot = shop()
    baseline: dict[str, Value] = {"kind": "term", "id": "item", "area": "shop"}
    mapping: dict[str, Value] = {"name": {"says": "Name."}} if before == "populated" else {}
    if before != "absent":
        baseline[field] = mapping
    snapshot.add(Record(baseline))
    snapshot.entries["decision/hold"].write(
        "options",
        [
            {"id": "change", "sets": {"term/item": {"says": "Changed.", field: {}}}},
            {"id": "keep", "sets": {"term/item": {"says": "Unchanged."}}},
        ],
    )
    rendered = review_cards(snapshot, ["decision/hold"]).render()
    expected = "absent -> {}" if before == "absent" else f"unchanged {exact(mapping)}"
    assert f"term/item.{field}: {expected}" in rendered


def handled_review() -> Snapshot:
    snapshot = load_fixture(Path("tests/fixtures/v3/delegate-handled/entries"))
    snapshot.add(Record({"kind": "decision", "id": "handling", "area": "shop", "applies_to": ["flow/launch#steps/spawn"]}))
    return snapshot


def test_unknown_recipient_retains_the_call_consequences_section():
    snapshot = delegate()
    flow = record_data(snapshot.entries["flow/launch"])
    steps = cast("list[dict[str, Value]]", flow["steps"])
    steps[0]["to"] = "unknown"
    steps[0].pop("mode", None)
    changed = replace(snapshot, entries={**snapshot.entries, "flow/launch": Record(parse_fields(flow, "flow"))})
    rendered = review_cards(changed, ["decision/follow-up"]).render()
    assert 'call -> "unknown"' in rendered
    assert "Immediate: flow/launch#outcomes/spawn/ack" in rendered
    assert "Eventual: unknown" in rendered


@pytest.mark.parametrize("change,check_id", [("deadline", "C5f"), ("action", "C5d")])
def test_review_binds_handling_actions_and_timer_baselines(change, check_id):
    snapshot = handled_review()
    original = review_cards(snapshot, ["decision/handling"])
    entries = dict(snapshot.entries)
    if change == "deadline":
        data = record_data(entries["parameter/deadline"])
        data["value"] = "unknown"
        entries["parameter/deadline"] = Record(parse_fields(data, "parameter"))
    else:
        data = record_data(entries["flow/launch"])
        steps = cast("list[dict[str, Value]]", data["steps"])
        next(step for step in steps if step["id"] == "handle-silence").pop("does")
        entries["flow/launch"] = Record(data)
    changed = replace(snapshot, entries=entries)
    assert any(f.check == check_id and not f.accepted_by for f in check(changed))
    assert review_cards(changed, ["decision/handling"]).fingerprint != original.fingerprint


def test_calls_after_choice_show_the_changed_boundary_and_removed_handling():
    snapshot = handled_review()
    snapshot.entries["decision/handling"].write(
        "options",
        [
            {
                "id": "forget",
                "sets": {
                    "flow/launch": {
                        "steps": [
                            {
                                "id": "spawn",
                                "to": "flow/worker",
                                "waits": True,
                                "outcomes": [{"id": "ack", "to": {"complete": "Id returned."}}],
                            }
                        ]
                    }
                },
            },
            {"id": "keep"},
        ],
    )
    rendered = review_cards(snapshot, ["decision/handling"]).render()
    assert "    Calls after choice:" in rendered
    assert "waits=true" in rendered.split("    Calls after choice:", 1)[1]
    assert (
        "Handling: flow/launch#outcomes/spawn/silence" not in rendered.split("    Calls after choice:", 1)[1].split("  Option keep:", 1)[0]
    )


def test_unchanged_effect_is_identified_as_unchanged():
    snapshot = shop()
    rendered = review_cards(snapshot, ["decision/hold"]).render()
    assert "parameter/hold.value: unchanged 5" in rendered
    assert "5 -> 5" not in rendered


def test_shared_exact_formatter_distinguishes_missing_content_from_literal_text():
    assert exact(Unresolved.MISSING) == "absent"
    assert exact("absent") == '"absent"'


@pytest.mark.parametrize("outcomes", [Unresolved.MISSING, Unresolved.UNKNOWN, []])
def test_collapsed_baselines_keep_missing_unknown_and_empty_call_outcomes_distinct(outcomes):
    snapshot = delegate()
    flow = record_data(snapshot.entries["flow/launch"])
    steps = cast("list[dict[str, Value]]", flow["steps"])
    if outcomes == Unresolved.MISSING:
        steps[0].pop("outcomes")
    else:
        steps[0]["outcomes"] = outcomes
    changed = replace(snapshot, entries={**snapshot.entries, "flow/launch": Record(flow)})
    rendered = review_cards(changed, ["decision/follow-up"]).render()
    assert f"Outcomes: {exact(outcomes)}" in rendered


def test_collapsed_call_recipient_distinguishes_missing_from_literal_absent():
    snapshot = delegate()
    flow = record_data(snapshot.entries["flow/launch"])
    steps = cast("list[dict[str, Value]]", flow["steps"])
    steps[0]["to"] = "absent"
    changed = replace(snapshot, entries={**snapshot.entries, "flow/launch": Record(flow)})
    assert 'call -> "absent"' in review_cards(changed, ["decision/follow-up"]).render()


def test_card_headline_holds_no_id_address_or_backtick_that_details_holds():
    """decision/lean-card-headline-first: the first block is plain; ids and addresses wait under Details."""
    snapshot = shop()
    rendered = review_cards(snapshot, ["decision/hold"]).render()
    headline, details = rendered.split("  Details:\n", 1)
    headline = headline.split("Local trust: history does not authenticate the speaker.\n", 1)[1]
    assert headline.splitlines()[0] == '1. "How long is a hold?"'
    assert '  - "Three days" [proposed]' in headline
    assert '  Why: "Release stock sooner."' in headline
    for token in ("decision/hold", "parameter/hold", "`", "Option three", "Option five", "Reviewed option", "Common effects"):
        assert token not in headline, token
    for token in ("  Card: decision/hold", "  Option three:", "    Reviewed option:", "  Common effects:"):
        assert token in details, token
