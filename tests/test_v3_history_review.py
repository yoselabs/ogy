"""Reviewed history is coherent at import, projection and locked publication."""

import json
from dataclasses import replace
from itertools import permutations
from pathlib import Path
from shutil import copytree
from typing import cast

import any_yaml
import pytest
from tests.snapshot_templates import copy_template
from tests.test_v3_writer import contents, creates, edit

from ogy.v3 import publication_recovery, writer
from ogy.v3.assignments import effective_answers, prescriptions, projection
from ogy.v3.bases import event_bases
from ogy.v3.candidates import reviewed_history
from ogy.v3.checks import check
from ogy.v3.fingerprints import fingerprint
from ogy.v3.history import History
from ogy.v3.history_events import read_event, seal_answer
from ogy.v3.inspections import binding_value
from ogy.v3.model import EffectiveAnswer, Record, Value, record_data
from ogy.v3.review_cards import review_cards
from ogy.v3.review_display import build_receipt
from ogy.v3.snapshot import load
from ogy.v3.storage import read_baseline
from ogy.v3.transactions import preview_batch
from ogy.v3.work import Status, computed_work
from ogy.v3.writer import save_batch


def seed(root: Path, *, options: list[Value] | None = None) -> None:
    copy_template(root, build_seed, json.dumps(options))


def build_seed(root: Path, options_json: str) -> None:
    options = cast("list[Value] | None", json.loads(options_json))
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(root / "pain/need.yml", {"kind": "pain", "id": "need", "area": "work", "says": "Need a hold policy."})
    policy: dict[str, Value] = {
        "kind": "decision",
        "id": "policy",
        "area": "work",
        "because": ["pain/need"],
        "options": options
        if options is not None
        else [{"id": "five", "sets": {"parameter/duration": {"value": 5}}}, {"id": "three", "sets": {"parameter/duration": {"value": 3}}}],
    }
    any_yaml.replace(root / "decision/policy.yml", policy)


def account(
    snapshot, *, identity="approved", decision="decision/policy", chose="five", pending=False, include_duration=True
) -> dict[str, Value]:
    targets = [decision, *(["parameter/duration"] if include_duration else [])]
    before: dict[str, Value] = {target: fingerprint(record_data(snapshot.entries[target])) for target in targets}
    return seal_answer(
        identity,
        {
            "operation": "answer",
            "at": "2026-12-14T12:00:00+00:00",
            "where": "unknown",
            "by": "owner",
            "before": before,
            "after": dict(before),
            "choice": {"decision": decision, "option": chose},
            "said": "Use the reviewed option.",
            "condition": "pending" if pending else "effective",
            "receipt": build_receipt(review_cards(snapshot, [decision])),
        },
    )


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("imported", ["none", "replay", "unrelated"])
@pytest.mark.parametrize("stale", [False, True])
def test_imports_never_authorize_changes_against_locked_approved_meaning(tmp_path, layout, imported, stale):
    root = tmp_path / layout
    seed(root)
    older = read_baseline(root)
    approved = account(older.snapshot)
    assert save_batch(root, older, {"members": [], "inspection": {}}, events={"approved": approved}).can_save
    baseline = older if stale else read_baseline(root)
    events: dict[str, Value] = {}
    if imported == "replay":
        events["approved"] = approved
    elif imported == "unrelated":
        ref = fingerprint(record_data(baseline.snapshot.entries["area/work"]))
        events["unrelated"] = {
            "operation": "put",
            "at": "2026-12-14T12:00:00+00:00",
            "where": "unknown",
            "by": "agent",
            "before": {"area/work": ref},
            "after": {"area/work": ref},
        }
    before = contents(root)
    result = save_batch(root, baseline, edit(baseline.snapshot, 3), events=events)
    assert not result.can_save and any(f.check == "R3" and "direct replacement of approved meaning" in f.text for f in result.findings), (
        result.findings
    )
    assert contents(root) == before
    assert load(root).entries["parameter/duration"].value("value") == 5


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("pending", [False, True])
@pytest.mark.parametrize("recorded,effect", [(5, 3), (1, True), (5, None), ([1, 2], [2, 1])])
def test_inconsistent_effective_answer_results_are_refused(tmp_path, layout, pending, recorded, effect):
    root = tmp_path / layout
    seed(root, options=[{"id": "choose", "sets": {"parameter/duration": {"value": effect}}}])
    any_yaml.replace(root / "parameter/duration.yml", {"kind": "parameter", "id": "duration", "area": "work", "value": recorded})
    baseline = read_baseline(root)
    event = account(baseline.snapshot, identity="imported", chose="choose", pending=pending)
    before = contents(root)
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"imported": event})
    assert result.can_save is pending
    if not pending:
        assert any("answer effect contradicts recorded result: parameter/duration" in f.text for f in result.findings), result.findings
        assert contents(root) == before
    else:
        assert not effective_answers(load(root))
        assert save_batch(root, read_baseline(root), {"members": [], "inspection": {}}).can_save
        assert load(root).entries["parameter/duration"].value("value") == recorded


@pytest.mark.parametrize("value", [3, True, [2, 1]])
def test_consistent_effective_answer_transition_round_trips(tmp_path, value):
    root = tmp_path / "entries"
    seed(root, options=[{"id": "choose", "sets": {"parameter/duration": {"value": value}}}])
    baseline = read_baseline(root)
    event = account(baseline.snapshot, chose="choose")
    after = event["after"]
    assert isinstance(after, dict)
    result_entry = {**record_data(baseline.snapshot.entries["parameter/duration"]), "value": value}
    after["parameter/duration"] = fingerprint(result_entry)
    event = seal_answer("accepted", event)
    result = save_batch(root, baseline, edit(baseline.snapshot, value), events={"accepted": event})
    assert result.can_save, result.findings
    loaded = load(root)
    assert len(effective_answers(loaded)) == 1
    assert loaded.entries["parameter/duration"].value("value") == value


def test_effect_target_must_be_part_of_recorded_transition(tmp_path):
    root = tmp_path / "entries"
    seed(root)
    baseline = read_baseline(root)
    event = account(baseline.snapshot, identity="incomplete", include_duration=False)
    before = contents(root)
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"incomplete": event})
    assert not result.can_save and any("receipt missing set target: parameter/duration" in f.text for f in result.findings)
    assert contents(root) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("pending", [False, True])
@pytest.mark.parametrize("fill", ["missing", "null", "mapping", "valid"])
def test_unresolved_or_invalid_history_fills_cannot_grant_gaps(tmp_path, layout, pending, fill):
    root = tmp_path / layout
    copytree(Path("tests/fixtures/v3/delegate-missing"), root)
    policy = cast("dict[str, Value]", any_yaml.load_plain(Path("tests/fixtures/v3/gap-decisions/accepted.yml").read_text(encoding="utf-8")))
    policy.update(
        id="policy",
        options=[
            {
                **record_data(Record(policy).options()[0]),
                "sets": {"parameter/duration": {"value": {"fill": "duration"}}},
                "defers": ["pain/work-needed"],
            }
        ],
    )
    any_yaml.replace(root / "decision/policy.yml", policy)
    any_yaml.replace(root / "parameter/duration.yml", {"kind": "parameter", "id": "duration", "area": "shop", "value": 5})
    snapshot = load(root)
    event = account(snapshot, chose="accept", pending=pending)
    supplied: dict[str, Value] = {"null": None, "mapping": {}, "valid": 5}
    if fill != "missing":
        event["choice"] = {"decision": "decision/policy", "option": "accept", "fills": {"duration": supplied[fill]}}
    if fill == "valid":
        event["receipt"] = build_receipt(review_cards(snapshot, ["decision/policy"], fills={"decision/policy": {"duration": 5}}))
    valid = fill == "valid" or (pending and fill == "missing")
    event = seal_answer("reviewed", event)
    expected = (
        "effective answer requires a fully resolved reviewed option"
        if fill == "missing"
        else "entry.sets/parameter/duration.value: expected value"
    )
    before = contents(root)
    imported = save_batch(root, read_baseline(root), {"members": [], "inspection": {}}, events={"reviewed": event})
    assert imported.can_save is valid, imported.findings
    if not valid:
        assert any(expected in f.text for f in imported.findings), imported.findings
        assert contents(root) == before
        any_yaml.replace(root / "history/events/reviewed.yml", event)
    loaded = load(root)
    assert bool(loaded.errors) is not valid
    if not valid:
        assert any(expected in error.text for error in loaded.errors), loaded.errors
    answers = effective_answers(loaded)
    assert bool(answers) is (valid and not pending)
    gaps = [f for f in check(loaded) if f.subject == "flow/launch#steps/spawn" and f.check in {"C5d", "C5f"}]
    assert gaps and all(bool(f.accepted_by) is (valid and not pending) for f in gaps)
    assert not pending or not prescriptions(loaded)
    if not valid:
        broken = contents(root)
        saved = save_batch(root, read_baseline(root), {"members": [], "inspection": {}})
        assert not saved.can_save and any(expected in f.text for f in saved.findings)
        assert contents(root) == broken


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("replacement", [False, True])
def test_pending_work_agrees_after_load_preview_save_and_reopen(tmp_path, layout, replacement):
    root = tmp_path / layout
    seed(root)
    snapshot = load(root)
    if replacement:
        any_yaml.replace(root / "history/events/approved.yml", account(snapshot))
    pending = account(snapshot, chose="three", pending=True)
    if replacement:
        pending["supersedes"] = [
            {"event": "approved", "target": target, "fields": []} for target in ("decision/policy", "parameter/duration")
        ]
    any_yaml.replace(root / "history/events/pending.yml", seal_answer("pending", pending))
    baseline = read_baseline(root)
    preview = preview_batch(baseline.snapshot, [])
    assert preview.snapshot is not None
    saved = save_batch(root, baseline, {"members": [], "inspection": {}})
    assert saved.snapshot is not None, saved.findings
    for current in (baseline.snapshot, preview.snapshot, saved.snapshot, load(root)):
        work = computed_work(current, check(current))
        assert any(item.subject == "decision/policy#pending/pending" and Status.WAITING in item.labels for item in work.items)
        assert not any(item.subject == "decision/policy#question" for item in work.items)
        assert bool(effective_answers(current)) is replacement


@pytest.mark.parametrize("replacement", ["empty", "different"])
def test_warm_projection_observes_history_replacement_without_following_candidate_edits(tmp_path, replacement):
    root = tmp_path / "facts"
    seed(root)
    snapshot = load(root)
    first = account(snapshot, identity="first")
    any_yaml.replace(root / "history/events/first.yml", first)
    snapshot = load(root)
    original = projection(snapshot)
    changed = account(snapshot, chose="three")
    result_entry = {**record_data(snapshot.entries["parameter/duration"]), "value": 3}
    after = changed["after"]
    assert isinstance(after, dict)
    after["parameter/duration"] = fingerprint(result_entry)
    retained = {**snapshot.history.content, **snapshot.history.baseline, fingerprint(result_entry): Record(result_entry, readonly=True)}
    snapshot.entries["decision/policy"].write("options", [])
    assert projection(snapshot) is original
    snapshot.history = (
        History()
        if replacement == "empty"
        else History({"replacement": read_event("replacement", seal_answer("replacement", changed))}, retained)
    )
    assert bool(effective_answers(snapshot)) is (replacement == "different")
    if replacement == "different":
        assert {p.value for p in prescriptions(snapshot) if p.path == ("value",)} == {3}
    assert projection(snapshot) is not original


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_all_independent_exception_evidence_survives_enumeration_and_save(tmp_path, layout):
    root = tmp_path / layout
    copytree(Path("tests/fixtures/v3/delegate-missing"), root)
    raw = cast("dict[str, Value]", any_yaml.load_plain(Path("tests/fixtures/v3/gap-decisions/accepted.yml").read_text(encoding="utf-8")))
    for name in ("a", "b", "c"):
        any_yaml.replace(root / f"decision/{name}.yml", {**raw, "id": name})
    snapshot = load(root)
    for name in ("a", "b", "c"):
        any_yaml.replace(
            root / f"history/events/event-{name}.yml",
            account(snapshot, identity=f"event-{name}", decision=f"decision/{name}", chose="accept", include_duration=False),
        )
    loaded = load(root)
    assert not loaded.errors
    expected = {("event-a", "decision/a"), ("event-b", "decision/b"), ("event-c", "decision/c")}
    meaning = None
    for order in permutations(loaded.history.events):
        current = replace(loaded, history=History({key: loaded.history.events[key] for key in order}, loaded.history.content))
        gaps = [f for f in check(current) if f.subject == "flow/launch#steps/spawn" and f.check in {"C5d", "C5f"}]
        assert gaps
        assert all(set(getattr(f, "accepted_answers", ())) == expected for f in gaps)
        actual = [(f.identity, f.accepted_by, f.line()) for f in gaps]
        assert meaning is None or meaning == actual
        meaning = actual
    for _ in range(3):
        saved = save_batch(root, read_baseline(root), {"members": [], "inspection": {}})
        assert saved.can_save, saved.findings


def replay_or_unrelated(snapshot, kind) -> dict[str, Value]:
    if kind == "none":
        return {}
    if kind == "replay":
        return {key: record_data(event) for key, event in snapshot.history.events.items()}
    target = next(address for address in snapshot.entries if address.startswith("area/"))
    ref = fingerprint(record_data(snapshot.entries[target]))
    return {
        "unrelated": {
            "operation": "put",
            "at": "2026-12-15T12:00:00+00:00",
            "where": "unknown",
            "by": "agent",
            "before": {target: ref},
            "after": {target: ref},
        }
    }


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("imported", ["none", "replay", "unrelated"])
@pytest.mark.parametrize("explicit", ["effective", "pending", "empty", "matching"])
@pytest.mark.parametrize("stale", [False, True])
def test_writes_require_explicit_checking_inputs_to_match_durable_answers(tmp_path, layout, imported, explicit, stale):
    """S1: unrecorded effects and silently lost pending/empty inputs never reach storage."""
    root = tmp_path / layout
    seed(root)
    any_yaml.replace(root / "parameter/duration.yml", {"kind": "parameter", "id": "duration", "area": "work", "value": 5, "unit": "days"})
    baseline = read_baseline(root)
    assert save_batch(root, baseline, {"members": [], "inspection": {}}, events={"approved": account(baseline.snapshot)}).can_save
    baseline = baseline if stale else read_baseline(root)
    choices: dict[str, Value] = {"id": "remove", "sets": {"parameter/duration": {"unit": None}}}
    baseline.snapshot.answers = {
        "effective": (EffectiveAnswer("not-recorded", "decision/policy", Record(choices)),),
        "pending": (EffectiveAnswer("not-recorded", "decision/policy", Record(choices), effective=False),),
        "empty": (),
        "matching": reviewed_history(baseline.snapshot),
    }[explicit]
    before = contents(tmp_path)
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events=replay_or_unrelated(baseline.snapshot, imported))
    accepted = explicit == "matching" and not stale
    assert result.can_save is accepted, result.findings
    if not accepted:
        assert any(f.check == "R1" and "durable history cannot rebuild reviewed prescriptions" in f.text for f in result.findings)
        assert contents(tmp_path) == before
    else:
        assert result.snapshot is not None and result.snapshot.answers is None


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("imported", ["none", "replay", "unrelated"])
@pytest.mark.parametrize("racing", [False, True])
def test_carried_bindings_use_locked_history_even_with_imports(tmp_path, monkeypatch, layout, imported, racing):
    """A1: a carried pre-answer binding is stale even if entry content did not change."""
    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    batch: Value = {
        "members": [{"address": "area/work", "patch": {"says": "Updated."}}],
        "inspection": {
            "targets": [{"address": "area/work", "seen": fingerprint(record_data(baseline.snapshot.entries["area/work"]))}],
            "bindings": [{"address": "decision/policy", "seen": fingerprint(binding_value(baseline.snapshot, "decision/policy"))}],
        },
    }
    event = account(baseline.snapshot)
    original = writer.acquire
    before = []

    def approve():
        any_yaml.replace(root / "history/events/approved.yml", event)
        before.append(contents(tmp_path))

    def acquire(*args):
        approve()
        return original(*args)

    if racing:
        monkeypatch.setattr(writer, "acquire", acquire)
    else:
        approve()
        assert any(f.check == "R2" and "displayed binding is missing or stale" in f.text for f in preview_batch(load(root), batch).findings)
    events: dict[str, Value] = {"approved": event} if imported == "replay" else replay_or_unrelated(baseline.snapshot, imported)
    saved = save_batch(root, baseline, batch, events=events)
    assert not saved.can_save and any(f.check == "R2" and "displayed binding is missing or stale" in f.text for f in saved.findings)
    assert contents(tmp_path) == before[-1]


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("imported", [False, True])
def test_returned_save_projection_tracks_history_replacement(tmp_path, layout, imported):
    """A2: returned snapshots have the same evidence lifetime as reopened snapshots."""
    root = tmp_path / layout
    copytree(Path("tests/fixtures/v3/delegate-missing"), root)
    raw = cast("dict[str, Value]", any_yaml.load_plain(Path("tests/fixtures/v3/gap-decisions/accepted.yml").read_text(encoding="utf-8")))
    any_yaml.replace(root / "decision/policy.yml", {**raw, "id": "policy"})
    any_yaml.replace(root / "history/events/approved.yml", account(load(root), chose="accept", include_duration=False))
    baseline = read_baseline(root)
    result = save_batch(
        root, baseline, {"members": [], "inspection": {}}, events=replay_or_unrelated(baseline.snapshot, "unrelated") if imported else {}
    )
    assert result.snapshot is not None, result.findings
    snapshot = result.snapshot
    assert effective_answers(snapshot)
    assert any(f.accepted_by for f in check(snapshot))
    snapshot.history = History()
    assert not effective_answers(snapshot)
    assert not any(f.accepted_by for f in check(snapshot))
    assert snapshot.answers is None


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("key", [1, ("parameter", "duration")])
def test_non_text_imported_fill_keys_refuse_integrity(tmp_path, layout, key):
    """C1: programmatic fill data is refused through the same integrity boundary."""
    root = tmp_path / layout
    seed(root, options=[{"id": "fill", "sets": {"fill": "effects"}}])
    baseline = read_baseline(root)
    event = account(baseline.snapshot, chose="fill", include_duration=False)
    event["choice"] = {"decision": "decision/policy", "option": "fill", "fills": {"effects": {key: {}}}}
    with pytest.raises(ValueError, match="answer binding requires canonical event content"):
        seal_answer("malformed", event)
    before = contents(tmp_path)
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"malformed": event})
    assert not result.can_save and any("answer binding requires canonical event content" in f.text for f in result.findings)
    assert contents(tmp_path) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("imported", ["none", "replay", "unrelated"])
def test_unrecorded_withdrawal_never_reaches_publication(tmp_path, layout, imported):
    """S1: an unapproved parameter cannot be withdrawn by a checking-only choice."""
    root = tmp_path / layout
    seed(root, options=[{"id": "remove", "sets": {"parameter/duration": None}}])
    baseline = read_baseline(root)
    unrelated = replay_or_unrelated(baseline.snapshot, "unrelated")
    assert save_batch(root, baseline, {"members": [], "inspection": {}}, events=unrelated).can_save
    baseline = read_baseline(root)
    baseline.snapshot.answers = (EffectiveAnswer("fake", "decision/policy", baseline.snapshot.entries["decision/policy"].options()[0]),)
    before = contents(tmp_path)
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events=replay_or_unrelated(baseline.snapshot, imported))
    assert not result.can_save and any(
        f.check == "R1" and "durable history cannot rebuild reviewed prescriptions" in f.text for f in result.findings
    )
    assert contents(tmp_path) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("pending", [False, True])
def test_reconstructible_empty_and_pending_checking_inputs_save_as_history(tmp_path, layout, pending):
    """S1 controls: the boundary compares complete accounts, including pending and empty."""
    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    if pending:
        assert save_batch(
            root,
            baseline,
            {"members": [], "inspection": {}},
            events={"pending": account(baseline.snapshot, identity="pending", pending=True)},
        ).can_save
        baseline = read_baseline(root)
    baseline.snapshot.answers = reviewed_history(baseline.snapshot)
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events=replay_or_unrelated(baseline.snapshot, "unrelated"))
    assert result.snapshot is not None and result.can_save, result.findings
    assert result.snapshot.answers is None
    assert reviewed_history(result.snapshot) == baseline.snapshot.answers


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("binding", [False, True])
def test_new_imports_participate_in_carried_binding_validation(tmp_path, layout, binding):
    """A1 controls: combined imported history governs explicit bindings, not implicit read sets."""
    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    batch: Value = {
        "members": [{"address": "area/work", "patch": {"says": "Updated."}}],
        "inspection": {
            "targets": [{"address": "area/work", "seen": fingerprint(record_data(baseline.snapshot.entries["area/work"]))}],
            "bindings": [{"address": "decision/policy", "seen": fingerprint(binding_value(baseline.snapshot, "decision/policy"))}]
            if binding
            else [],
        },
    }
    before = contents(tmp_path)
    result = save_batch(root, baseline, batch, events={"approved": account(baseline.snapshot)})
    assert result.can_save is not binding, result.findings
    if binding:
        assert any(f.check == "R2" and "displayed binding is missing or stale" in f.text for f in result.findings)
        assert contents(tmp_path) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("supplied", [False, True])
def test_explicit_assertion_can_match_a_complete_imported_account(tmp_path, layout, supplied):
    """Complete imports, rather than checker overrides, authorize their recorded projection."""
    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    event = account(baseline.snapshot, chose="three")
    result_entry = {**record_data(baseline.snapshot.entries["parameter/duration"]), "value": 3}
    ref = fingerprint(result_entry)
    after = event["after"]
    assert isinstance(after, dict)
    after["parameter/duration"] = ref
    event = seal_answer("accepted", event)
    baseline.snapshot.answers = (EffectiveAnswer("accepted", "decision/policy", baseline.snapshot.entries["decision/policy"].options()[1]),)
    saved = save_batch(
        root, baseline, edit(baseline.snapshot, 3), events={"accepted": event}, content={ref: result_entry} if supplied else {}
    )
    assert saved.snapshot is not None and saved.can_save, saved.findings
    assert saved.snapshot.answers is None
    assert reviewed_history(saved.snapshot) == baseline.snapshot.answers
    assert ref not in saved.snapshot.history.content


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("imported", ["none", "replay", "unrelated"])
@pytest.mark.parametrize("change", ["protected", "rewrite", "unrelated"])
def test_inspected_durable_prescriptions_detect_conflicts_before_locked_projection(tmp_path, monkeypatch, layout, imported, change):
    """S1: projection cannot repair away a concurrent protected edit; unrelated changes remain valid."""
    root = tmp_path / layout
    seed(root)
    initial = read_baseline(root)
    assert save_batch(root, initial, {"members": [], "inspection": {}}, events={"approved": account(initial.snapshot)}).can_save
    for target in ("parameter/duration", "decision/policy"):
        data = record_data(load(root).entries[target])
        any_yaml.replace(root / "history/content" / f"{fingerprint(data)}.yml", data)
    baseline = read_baseline(root)
    batch: Value = {
        "members": [{"address": "area/work", "patch": {"says": "Updated."}}],
        "inspection": {"targets": [{"address": "area/work", "seen": fingerprint(record_data(baseline.snapshot.entries["area/work"]))}]},
    }
    original = writer.acquire
    concurrent = []

    def acquire(*args):
        if change == "protected":
            data = {**record_data(baseline.snapshot.entries["parameter/duration"]), "value": 7}
            any_yaml.replace(root / "parameter/duration.yml", data)
        elif change == "rewrite":
            data = {
                **record_data(baseline.snapshot.entries["decision/policy"]),
                "options": [{"id": "five", "sets": {"parameter/duration": {"value": 3}}}],
            }
            any_yaml.replace(root / "decision/policy.yml", data)
        else:
            any_yaml.replace(root / "term/other.yml", {"kind": "term", "id": "other", "area": "work", "says": "Other."})
        concurrent.append(contents(tmp_path))
        return original(*args)

    monkeypatch.setattr(writer, "acquire", acquire)
    result = save_batch(root, baseline, batch, events=replay_or_unrelated(baseline.snapshot, imported))
    assert result.can_save is (change != "protected"), result.findings
    if change == "protected":
        assert any(f.check == "R3" and "direct replacement of approved meaning" in f.text for f in result.findings)
        assert contents(tmp_path) == concurrent[-1]
    else:
        assert load(root).entries["parameter/duration"].value("value") == 5


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("binding", [False, True])
@pytest.mark.parametrize("context", ["fresh", "replay", "supersede", "replay-at-lock", "supersede-at-lock"])
@pytest.mark.parametrize("aligned", [False, True])
def test_unchanged_import_cannot_discard_different_live_content(tmp_path, monkeypatch, layout, binding, context, *, aligned):
    """S2/S3: existing policy cannot erase the live before-image used to validate an import."""
    root = tmp_path / layout
    seed(root, options=[{"id": "strip", "sets": {"parameter/duration": {"unit": None}}}])
    retained: dict[str, Value] = {"kind": "parameter", "id": "duration", "area": "work", "value": 5}
    live = dict(retained) if aligned else {**retained, "unit": "days"}
    any_yaml.replace(root / "parameter/duration.yml", live)
    baseline = read_baseline(root)
    event = account(baseline.snapshot, chose="strip")
    ref = fingerprint(retained)
    for side in ("before", "after"):
        event[side] = {"decision/policy": fingerprint(record_data(baseline.snapshot.entries["decision/policy"])), "parameter/duration": ref}
    recorded = replace(baseline.snapshot, entries={**baseline.snapshot.entries, "parameter/duration": Record(retained)})
    event = event_bases(recorded, event, initializes=frozenset({"parameter/duration"}))
    event = seal_answer("strip", event)

    def install():
        any_yaml.replace(root / "history/events/strip.yml", event)
        any_yaml.replace(root / "history/content" / f"{ref}.yml", retained)

    if context in {"replay", "supersede"}:
        install()
        baseline = read_baseline(root)
    original = writer.acquire
    before = []

    def acquire(*args):
        if context.endswith("-at-lock"):
            install()
        before.append(contents(tmp_path))
        return original(*args)

    monkeypatch.setattr(writer, "acquire", acquire)
    incoming = dict(event)
    key = "strip"
    if context.startswith("supersede"):
        key = "replacement"
        incoming["follows"] = [{"event": "strip", "target": "parameter/duration"}]
        incoming["supersedes"] = [
            {"event": "strip", "target": target, "fields": []} for target in ("decision/policy", "parameter/duration")
        ]
    incoming = seal_answer(key, incoming)
    path: Value = ["value"] if aligned else ["unit"]
    value: Value = 5 if aligned else "days"
    batch: Value = {
        "members": [],
        "inspection": {"bindings": [{"address": "parameter/duration", "path": path, "seen": fingerprint(value)}] if binding else []},
    }
    saved = save_batch(root, baseline, batch, events={key: incoming}, content={ref: retained})
    assert saved.can_save is aligned, saved.findings
    if not aligned:
        assert any(
            "imported answer would replace live content outside its recorded transition: parameter/duration" in f.text
            for f in saved.findings
        )
        assert contents(tmp_path) == before[-1]
    else:
        assert record_data(load(root).entries["parameter/duration"]) == retained


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("explicit", [False, True])
def test_malformed_imported_choice_is_a_structured_refusal(tmp_path, layout, explicit):
    """C1: structural validation precedes decoding a choice, with or without checking inputs."""
    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    event = account(baseline.snapshot)
    if explicit:
        baseline.snapshot.answers = ()
    ref = fingerprint(record_data(baseline.snapshot.entries["parameter/duration"]))
    event.update(before={"parameter/duration": ref}, after={"parameter/duration": ref})
    event = seal_answer("bad", event)
    before = contents(tmp_path)
    result = save_batch(root, baseline, {"members": [], "inspection": {}}, events={"bad": event})
    assert not result.can_save and any("answer choice requires its retained decision baseline" in f.text for f in result.findings)
    assert contents(tmp_path) == before


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("absence", [False, True])
def test_imported_reservations_precede_carried_absence_validation(tmp_path, layout, absence):
    """A1: the permanent id is reserved across kinds before checking carried absence."""
    root = tmp_path / layout
    seed(root)
    baseline = read_baseline(root)
    old: dict[str, Value] = {"kind": "term", "id": "old", "area": "work", "says": "Retired."}
    ref = fingerprint(old)
    removed: dict[str, Value] = {
        "operation": "remove",
        "at": "2026-12-15T12:00:00+00:00",
        "where": "unknown",
        "by": "agent",
        "before": {"term/old": ref},
        "after": {"term/old": None},
        "reason": "Retire the old draft.",
    }
    batch: Value = {
        "members": [{"address": "area/work", "patch": {"says": "Updated."}}],
        "inspection": {
            "targets": [{"address": "area/work", "seen": fingerprint(record_data(baseline.snapshot.entries["area/work"]))}],
            "absent": ["actor/old"] if absence else [],
        },
    }
    before = contents(tmp_path)
    saved = save_batch(root, baseline, batch, events={"removed": removed}, content={ref: old})
    assert saved.can_save is not absence, saved.findings
    if absence:
        assert any(f.check == "R2" and "asserted absence now collides" in f.text for f in saved.findings)
        assert contents(tmp_path) == before
    else:
        assert "old" in load(root).reserved_ids


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("field", ["events", "content", "baseline"])
@pytest.mark.parametrize("mutation", ["public", "aliased"])
def test_history_mappings_cannot_change_a_warm_projection_in_place(tmp_path, layout, field, mutation):
    """A2: exposed maps and constructor aliases cannot mutate retained review evidence."""
    root = tmp_path / layout
    copytree(Path("tests/fixtures/v3/delegate-missing"), root)
    raw = cast("dict[str, Value]", any_yaml.load_plain(Path("tests/fixtures/v3/gap-decisions/accepted.yml").read_text(encoding="utf-8")))
    any_yaml.replace(root / "decision/policy.yml", {**raw, "id": "policy"})
    any_yaml.replace(root / "history/events/approved.yml", account(load(root), chose="accept", include_duration=False))
    snapshot = load(root)
    history = snapshot.history.reviewed(snapshot.entries)
    maps = {name: dict(getattr(history, name)) for name in ("events", "content", "baseline")}
    if not maps["content"]:
        data = record_data(snapshot.entries["decision/policy"])
        maps["content"][fingerprint(data)] = Record(data)
    snapshot.history = History(maps["events"], maps["content"], maps["baseline"])
    before = {name: dict(getattr(snapshot.history, name)) for name in maps}
    assert any(f.accepted_by for f in check(snapshot))
    if mutation == "public":
        with pytest.raises(TypeError):
            getattr(snapshot.history, field)["unrecorded"] = Record({})
    else:
        maps[field].clear()
    assert {name: dict(getattr(snapshot.history, name)) for name in maps} == before
    assert any(f.accepted_by for f in check(snapshot))
    snapshot.history = History()
    assert not any(f.accepted_by for f in check(snapshot))


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("retention", ["new", "existing", "at-lock"])
def test_final_projection_retains_the_same_files_as_an_explicit_edit(tmp_path, monkeypatch, layout, retention):
    """ogy-rh55: retain displaced content, pruning only newly supplied content that becomes live."""
    versions: dict[Path, tuple[str, dict[str, Value]]] = {}
    protected: dict[Path, tuple[bytes, int]] = {}
    write_new = publication_recovery.write_new_bytes

    def create(path, raw):
        assert path not in protected
        write_new(path, raw)

    monkeypatch.setattr(publication_recovery, "write_new_bytes", create)

    def install(root):
        ref, three = versions[root]
        any_yaml.replace(
            root / "history/events/kept.yml",
            {
                "operation": "put",
                "at": "2026-12-15T12:00:00+00:00",
                "where": "unknown",
                "by": "agent",
                "before": {"parameter/duration": ref},
                "after": {"parameter/duration": ref},
            },
        )
        path = root / "history/content" / f"{ref}.yml"
        any_yaml.replace(path, three)
        path.write_text("# Previously retained content.\n" + path.read_text(encoding="utf-8"), encoding="utf-8")
        path.chmod(0o640)
        for item in (root / "history").rglob("*.yml"):
            protected[item] = (item.read_bytes(), item.stat().st_mode)

    original_acquire = writer.acquire

    def acquire(root, operation):
        if retention == "at-lock" and root in versions:
            install(root)
        return original_acquire(root, operation)

    monkeypatch.setattr(writer, "acquire", acquire)
    outputs = []
    expected: set[str] = set()
    for authored in (False, True):
        root = tmp_path / ("explicit" if authored else "import") / layout
        seed(root)
        initial = read_baseline(root)
        five = record_data(initial.snapshot.entries["parameter/duration"])
        three = {**five, "value": 3}
        ref = fingerprint(three)
        versions[root] = ref, three
        expected = {fingerprint(five), ref} if retention != "new" else {fingerprint(five)}
        if retention == "existing":
            install(root)
        baseline = read_baseline(root)
        transition = account(baseline.snapshot, chose="three")
        transition["after"] = {**cast("dict[str, Value]", transition["after"]), "parameter/duration": ref}
        if retention != "new":
            transition["supersedes"] = [{"event": "kept", "target": "parameter/duration", "fields": [["says"]]}]
        transition = seal_answer("accepted", transition)
        batch: Value = edit(baseline.snapshot, 3) if authored else {"members": [], "inspection": {}}
        saved = save_batch(root, baseline, batch, events={"accepted": transition}, content={ref: three})
        assert saved.can_save, saved.findings
        loaded = load(root)
        assert not loaded.errors and record_data(loaded.entries["parameter/duration"]) == three
        assert loaded.history.resolve("parameter/duration", fingerprint(five), loaded.entries) == five
        outputs.append(
            {path.relative_to(root / "history"): (path.read_bytes(), path.stat().st_mode) for path in (root / "history").rglob("*.yml")}
        )
    assert outputs[0] == outputs[1]
    assert {path.stem for path in outputs[0] if path.parent == Path("content")} == expected
    assert all((path.read_bytes(), path.stat().st_mode) == before for path, before in protected.items())
