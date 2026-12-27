"""Merged session histories remain readable and refuse every ordinary write (ogy-fbnnc)."""

from pathlib import Path
from shutil import copytree
from types import SimpleNamespace

import any_yaml
import pytest
from tests.events.test_v3_base_evidence import create, seed
from tests.review.test_v3_receipts import shop
from tests.write.test_v3_mutations import inspected
from tests.write.test_v3_switches import choose
from tests.write.test_v3_switches_chain import patch
from tests.write.test_v3_switches_oracle import TARGET, ask
from tests.write.test_v3_writer import contents

from ogy.adapters.cli import run
from ogy.check.checks import check
from ogy.check.work import computed_work
from ogy.effective.assignments import effective_answers, pending_answers, prescriptions
from ogy.entries.fingerprints import fingerprint
from ogy.entries.forks import implicated
from ogy.entries.model import Record, record_data
from ogy.entries.rules import Rule
from ogy.events.history import validate_history
from ogy.events.history_chain import head
from ogy.events.history_events import new_event
from ogy.review.review_cards import card_authority, review_cards
from ogy.review.review_display import build_receipt
from ogy.review.review_output import show_review
from ogy.show.find import render, search
from ogy.show.show_readback import readback_view
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write.answers import answer_batch
from ogy.write.publication import stage_candidate
from ogy.write.transactions import preview_batch
from ogy.write.writer import save_batch
lazy from ogy.entries.model import Value


def merged_fork(tmp_path, variant):
    root, session = tmp_path / "entries", tmp_path / "session" / "entries"
    effect = {"avoid": ["beast"]}
    seed(root, {}, effect)
    if variant == "heads":
        patch(root, "decision/policy", {"options": [{"id": option, "sets": {TARGET: effect}} for option in ("apply", "omit")]})
    if variant == "decisions":  # competing answers whose options set nothing: only the decision forks
        patch(root, "decision/policy", {"options": [{"id": option} for option in ("apply", "omit")]})
    create(root, {"area/work": {"area": "work", "says": "Work."}})
    if variant == "successors":
        patch(root, TARGET, {"says": "Independent."})
    copytree(root, session)
    if variant in {"heads", "decisions", "differ"}:
        # "heads": identical images preserve both accounts while the choices differ; "differ": the images differ, so one dangles.
        assert choose(root, "omit").can_save
        assert choose(session, "apply").can_save
    elif variant == "roots":
        patch(root, TARGET, effect)
        assert choose(session, "apply").can_save
    else:
        patch(root, TARGET, effect)
        patch(session, TARGET, effect)
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    return root


@pytest.mark.parametrize("variant", ["heads", "roots", "successors"])
def test_merged_forks_are_readable_and_writes_refuse(tmp_path, variant, capsys):
    root = merged_fork(tmp_path, variant)
    snapshot = load(root)
    assert not snapshot.errors
    assert TARGET in snapshot.forks
    assert all(tuple(sorted(keys)) == keys and len(keys) >= 2 for keys in snapshot.forks.values())
    findings = check(snapshot)
    forks = [finding for finding in findings if finding.variant == Rule.HISTORY_FORK]
    assert len(forks) == len(snapshot.forks)
    assert all(finding.category == "integrity" and finding.responsible_party == "owner" for finding in forks)
    assert not effective_answers(snapshot)
    assert not pending_answers(snapshot)
    assert not prescriptions(snapshot)
    with pytest.raises(ValueError, match="fork"):
        head(snapshot.history.ledger({}), TARGET)
    with pytest.raises(ValueError, match="fork"):
        validate_history(snapshot.history, snapshot.entries)
    assert "clash" in str(show_review(snapshot, TARGET))
    assert "clash" in render(search(snapshot, (TARGET,)))
    display = review_cards(snapshot, ["decision/policy"])
    assert "clash" in display.render()
    assert not display.history_backed
    with pytest.raises(ValueError, match="receipt displays require durable history"):
        build_receipt(display)
    assert "history-fork" not in computed_work(snapshot, findings).render()
    if variant != "successors":
        assert "in a clash" in readback_view(snapshot)
    for arguments in (
        ["show", TARGET, str(root)],
        ["show", str(root), "--view", "context"],
        ["show", str(root), "--view", "readback"],
        ["find", str(root), TARGET],
        ["review", str(root)],
    ):
        assert run(arguments) == 0, capsys.readouterr().out
        assert "clash" in capsys.readouterr().out
    # The commit hook and the gate run plain check: a fork fails them, while every read above still works.
    assert run(["check", str(root)]) == 1
    assert "clash on" in capsys.readouterr().out
    assert run(["check", str(root), "--ready", "area/work"]) == 3
    capsys.readouterr()
    assert_writes_refuse(root, snapshot, "unavailable")


def assert_writes_refuse(root, snapshot, meaning):
    before = contents(root)
    baseline = read_baseline(root)
    operations: tuple[tuple[str, Value], ...] = (
        ("patch", {"says": "Updated."}),
        ("move", {"area": "work"}),
        ("withdraw", {"reason": "Retire the term."}),
        ("convert", {"says": "Converted."}),
    )
    for operation, fields in operations:
        reason: dict[str, Value] = {"reason": "Independent change."} if operation == "convert" else {}
        batch = inspected(snapshot, TARGET, operation, fields, **reason)
        for result in (preview_batch(snapshot, batch), save_batch(root, baseline, batch)):
            assert not result.can_save
            assert all(f.variant == Rule.HISTORY_FORK for f in result.findings)
            assert any(TARGET in f.text for f in result.findings)
            assert contents(root) == before
    batch: Value = {"members": [], "inspection": {}}
    result = save_batch(root, baseline, batch, events={key: record_data(event) for key, event in snapshot.history.events.items()})
    assert not result.can_save
    assert any(TARGET in f.text for f in result.findings)
    replies: list[Value] = [[{"decision": "decision/policy", "option": option}] for option in ("omit", "apply")]
    for choices in replies:
        result = answer_batch(root, choices, meaning, said="Use that policy.", by="owner")
        assert not result.can_save
        assert any(f.variant == Rule.HISTORY_FORK and TARGET in f.text for f in result.findings)
        assert contents(root) == before


def test_healthy_fixture_has_no_forks(tmp_path):
    root = copytree(Path("tests/fixtures/v3/pet-shop/entries"), tmp_path / "entries")
    assert not load(root).forks


def test_unrelated_forks_are_all_reported_and_a_stale_writer_reloads_them(tmp_path):
    root, session = tmp_path / "entries", tmp_path / "session" / "entries"
    seed(root, {})
    create(
        root,
        {
            "term/other": {"area": "shop"},
            "decision/other-policy": {
                "area": "shop",
                "options": [{"id": "apply", "sets": {"term/other": {"says": "Other."}}}, {"id": "omit"}],
            },
        },
    )
    baseline = read_baseline(root)
    copytree(root, session)
    for address in (TARGET, "term/other"):
        patch(root, address, {"avoid": ["beast"]})
        patch(session, address, {"avoid": ["beast"]})
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    snapshot = load(root)
    assert not snapshot.errors
    assert set(snapshot.forks) == {TARGET, "term/other"}
    findings = [f for f in check(snapshot) if f.variant == Rule.HISTORY_FORK]
    assert {f.subject for f in findings} == set(snapshot.forks)
    before = contents(root)
    result = save_batch(root, baseline, inspected(baseline.snapshot, "area/shop", "patch", {"says": "Updated."}))
    assert not result.can_save
    assert {f.subject for f in result.findings} == set(snapshot.forks)
    assert contents(root) == before


def test_competing_creations_do_not_choose_a_side(tmp_path):
    root, session = tmp_path / "entries", tmp_path / "session" / "entries"
    seed(root, effect={"area": "shop", "says": "Created."})
    copytree(root, session)
    reworded = {"id": "apply", "label": "Reworded", "sets": {TARGET: {"area": "shop", "says": "Created."}}}
    patch(session, "decision/policy", {"options": [reworded, {"id": "omit"}]})  # not the answer the other side gave
    assert choose(root, "apply").can_save
    assert choose(session, "apply").can_save
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    snapshot = load(root)
    assert not snapshot.errors
    assert TARGET in snapshot.forks
    assert not effective_answers(snapshot)
    assert not prescriptions(snapshot)
    assert "clash" in review_cards(snapshot, ["decision/policy"]).render()
    assert any(f.variant == Rule.HISTORY_FORK for f in check(snapshot))


@pytest.mark.parametrize("pending", [False, True])
def test_forks_suppress_earlier_connected_choices_but_keep_unrelated_answers(tmp_path, pending):
    root, session = tmp_path / "entries", tmp_path / "session" / "entries"
    seed(root, {})
    create(
        root,
        {
            "term/side": {"area": "shop"},
            "decision/side-policy": {"area": "shop", "options": [{"id": "apply", "sets": {"term/side": {"says": "Side."}}}]},
        },
    )
    assert choose(root, "apply", decision="decision/side-policy").can_save
    assert ask(root, "omit", pending=pending).can_save
    copytree(root, session)
    assert choose(root, "apply").can_save
    assert choose(session, "omit").can_save
    copytree(session / "history", root / "history", dirs_exist_ok=True)
    snapshot = load(root)
    assert not snapshot.errors
    assert {answer.decision for answer in effective_answers(snapshot)} == {"decision/side-policy"}
    assert not pending_answers(snapshot)
    assert {item.target for item in prescriptions(snapshot)} == {"term/side"}
    assert "Unanswered [clash]" in review_cards(snapshot, ["decision/policy"]).render()


@pytest.mark.parametrize(
    "fault", ["malformed", "dangling", "forged", "receipt", "cycle", "predecessor", "multiple-predecessors", "missing-base"]
)
def test_forks_do_not_hide_hard_history_errors(tmp_path, fault):
    root = merged_fork(tmp_path, "successors")
    snapshot = load(root)
    assert not snapshot.errors
    key, event = next(iter(snapshot.history.events.items()))
    data = record_data(event)
    if fault == "malformed":
        data["operation"] = "forget"
        expected = "event operation"
    elif fault == "dangling":
        data["after"] = {TARGET: "0" * 64}
        expected = "dangling history reference"
    elif fault == "forged":
        data["base"] = {TARGET: {"says": "Forged."}}
        expected = "stored independent base differs"
    elif fault == "cycle":
        data["follows"] = [{"event": key, "target": TARGET}]
        expected = "history precedence cycle"
    elif fault == "predecessor":
        data["follows"] = [{"event": "missing", "target": TARGET}]
        expected = "dangling follows reference"
    elif fault == "multiple-predecessors":
        key, event = next((key, event) for key, event in snapshot.history.events.items() if event.records("follows"))
        data = record_data(event)
        data["follows"] = [{"event": other, "target": TARGET} for other in snapshot.history.events if other != key]
        expected = "multiple predecessors"
    elif fault == "missing-base":
        key, event = next((key, event) for key, event in snapshot.history.events.items() if event.records("follows"))
        data = record_data(event)
        data.pop("base")
        data.pop("follows")
        expected = "missing its base"
    else:
        root = merged_fork(tmp_path / "answers", "heads")
        key, event = next(iter(load(root).history.events.items()))
        data = record_data(event)
        data["said"] = "Altered without resealing."
        expected = "answer binding mismatch"
    any_yaml.replace(root / f"history/events/{key}.yml", data)
    assert any(expected in error.text for error in load(root).errors)


def test_retirement_violation_remains_a_hard_error_beside_a_fork(tmp_path):
    root = merged_fork(tmp_path, "successors")
    old: dict[str, Value] = {"kind": "term", "id": "retired", "area": "shop", "says": "Retired."}
    ref = fingerprint(old)
    first, removed = new_event(
        {
            "operation": "remove",
            "reason": "Retire this term.",
            "where": "unknown",
            "by": "owner",
            "before": {"term/retired": ref},
            "after": {"term/retired": None},
        }
    )
    second, restored = new_event(
        {
            "operation": "put",
            "where": "unknown",
            "by": "agent",
            "before": {"term/retired": None},
            "after": {"term/retired": ref},
            "supersedes": [{"event": first, "target": "term/retired", "fields": []}],
        }
    )
    any_yaml.replace(root / f"history/content/{ref}.yml", old)
    any_yaml.replace(root / f"history/events/{first}.yml", record_data(removed))
    any_yaml.replace(root / f"history/events/{second}.yml", record_data(restored))
    assert any("history resurrects retired identity" in error.text for error in load(root).errors)


def test_an_event_after_a_parts_removal_that_still_holds_it_is_a_hard_error(tmp_path):
    root = merged_fork(tmp_path, "successors")
    whole: dict[str, Value] = {"kind": "term", "id": "parted", "area": "shop", "facts": {"age": {"says": "Age."}}}
    bare: dict[str, Value] = {"kind": "term", "id": "parted", "area": "shop", "facts": {}}
    before, after = fingerprint(whole), fingerprint(bare)
    common: dict[str, Value] = {"where": "unknown", "by": "owner"}
    removed, removal = new_event(
        {
            **common,
            "operation": "remove",
            "reason": "Retire the fact.",
            "before": {"term/parted": before},
            "after": {"term/parted": after},
        }
    )
    later, restored = new_event(
        {
            **common,
            "operation": "put",
            "before": {"term/parted": after},
            "after": {"term/parted": before},
            "supersedes": [{"event": removed, "target": "term/parted", "fields": []}],
        }
    )
    any_yaml.replace(root / f"history/content/{before}.yml", whole)
    any_yaml.replace(root / f"history/content/{after}.yml", bare)
    any_yaml.replace(root / f"history/events/{removed}.yml", record_data(removal))
    any_yaml.replace(root / f"history/events/{later}.yml", record_data(restored))
    assert any("history resurrects retired identity" in error.text for error in load(root).errors)


def test_fork_guards_run_before_preparation_and_receipt_rendering(tmp_path, monkeypatch):
    root = merged_fork(tmp_path, "roots")
    baseline = read_baseline(root)
    before = contents(root)

    def fail(*args, **kwargs):
        message = "fork reached preparation or receipt rendering"
        raise AssertionError(message)

    monkeypatch.setattr("ogy.write.writer.prepare_locked", fail)
    result = save_batch(root, baseline, {"members": [], "inspection": {}})
    assert not result.can_save
    assert all(f.variant == Rule.HISTORY_FORK for f in result.findings)
    monkeypatch.setattr("ogy.review.receipts.review_cards", fail)
    result = answer_batch(root, [{"decision": "decision/policy", "option": "apply"}], "stale", said="Use this policy.", by="owner")
    assert not result.can_save
    assert all(f.variant == Rule.HISTORY_FORK for f in result.findings)
    assert contents(root) == before


def test_cli_put_single_answer_and_ordered_reply_refuse_without_writes(tmp_path, capsys):
    root = merged_fork(tmp_path, "heads")
    snapshot = load(root)
    before = contents(root)
    batch = tmp_path / "put.yml"
    any_yaml.replace(batch, inspected(snapshot, TARGET, "patch", {"says": "Updated."}))
    reply = tmp_path / "reply.yml"
    any_yaml.replace(reply, [{"decision": "decision/policy", "option": "apply"}])
    for arguments in (
        ["put", str(root), "--file", str(batch)],
        ["put", str(root), "--file", str(batch), "--preview"],
        ["answer", str(root), "decision/policy", "apply", "--seen", "stale", "--said", "Use this policy.", "--by", "owner"],
        ["answer", str(root), "--file", str(reply), "--seen", "stale", "--said", "Use this policy.", "--by", "owner"],
    ):
        assert run(arguments) == 3
        output = capsys.readouterr().err
        assert "clash on" in output and TARGET in output
        assert contents(root) == before


def test_publication_staging_keeps_strict_history_validation(tmp_path):
    root = merged_fork(tmp_path, "roots")
    snapshot = load(root)
    before = contents(root)
    with pytest.raises(ValueError, match="fork"):
        stage_candidate(root, {}, set(), snapshot, tuple(check(snapshot)))
    assert contents(root) == before


def test_a_fork_closure_includes_agent_answers_resting_on_a_forked_grant():
    events = {
        "grant-a": Record({"operation": "answer", "before": {"decision/grant": "a"}, "choice": {"decision": "decision/grant"}}),
        "agent": Record(
            {
                "operation": "answer",
                "before": {"decision/policy": "p", "term/animal": "t"},
                "choice": {"decision": "decision/policy"},
                "delegated": "grant-a",
            }
        ),
        "other": Record({"operation": "answer", "before": {"decision/else": "e"}, "choice": {"decision": "decision/else"}}),
    }
    snapshot = SimpleNamespace(forks={"decision/grant": ("grant-a", "grant-b")}, history=SimpleNamespace(events=events))
    targets, keys = implicated(snapshot)
    assert {"decision/grant", "decision/policy", "term/animal"} <= targets
    assert {"agent"} <= keys
    assert "other" not in keys


def test_a_forked_decision_card_shows_no_grants():
    snapshot = shop()
    snapshot.forks["decision/policy"] = ("x", "y")
    assert card_authority(snapshot, "decision/policy").child("grants").data == {}
