"""ogy-m36w: projected option links agree with resolving every option afresh."""

import random

import pytest
from tests.check.test_v3_check_scaling import grown_shop, listed, store

from ogy.check import checks
from ogy.check.checks import check
from ogy.check.graph import by_flow
from ogy.effective import links
from ogy.entries.model import Record, Value
from ogy.entries.reference_walk import Link
from ogy.storage.snapshot import Snapshot


def patched_shop(seed):
    """Given random additions, removals and collisions, including links across independent projections."""
    rng = random.Random(seed)
    snapshot = grown_shop(1)
    snapshot.add(Record({"id": "item", "kind": "term", "area": "shop", "says": "An item.", "facts": {"old": {"says": "Old."}}}))
    patches: list[dict[str, Value]] = [
        {"term/item": {"facts": {"new": {"says": "New."}, "old": None}}},
        {"term/item": None},
        {"parameter/hold": {"value": rng.randrange(1, 9)}},
        {"flow/launch": {"steps": [{"id": "new", "says": "New step.", "outcomes": []}]}},
        {"decision/policy-0": {"says": "Another policy?"}},
        {"term/absent": {"says": "Absent item.", "facts": {"new": {"says": "New."}}}},
        {"term/item#facts/new": {}, "term/item": {"facts": {"new": {"says": "New."}}}},
        {"term/item": {"facts": {"new": {"says": "New."}}}, "term/item#facts/new": {}},
        {"": {"says": "Empty target."}},
        {"flow/launch": None},
        {"decision/absent": None},
        {"term/item": {"facts": None}},
        {"parameter/hold": None},
    ]
    targets = ["term/item#facts/new", "term/item#facts/old", "term/absent#facts/new", "flow/launch#steps/new", "parameter/hold"]
    watcher = snapshot.entries["decision/hold-policy"]
    options = listed(watcher, "options")
    for option in options:
        option["defers"] = [rng.choice(targets)]
        option["sets"] = rng.choice(patches)
    store(watcher, "options", options)
    producer = snapshot.entries["decision/policy-0"]
    options = listed(producer, "options")
    # Always exercise membership changing while the watching option and its baselines stay identical.
    options[0]["sets"] = patches[0]
    options[1]["sets"] = rng.choice(patches)
    store(producer, "options", options)
    return snapshot


def details(snapshot):
    return [(finding.identity, finding.line(), finding.details()) for finding in check(snapshot)]


def assert_full_resolution(snapshot, monkeypatch):
    incremental = details(snapshot)
    memo = links.per_record

    def uncached(snapshot, record, key, compute):
        return compute() if key[0] == "resolve" else memo(snapshot, record, key, compute)

    monkeypatch.setattr(links, "per_record", uncached)
    assert incremental == details(snapshot)


@pytest.mark.parametrize("seed", range(300))
def test_random_patches_resolve_like_full_projection(monkeypatch, seed):
    """When each state is checked, then memoised resolutions equal freshly built option snapshots, including every detail."""
    assert_full_resolution(patched_shop(seed), monkeypatch)


@pytest.mark.parametrize("nested_first", [False, True])
def test_colliding_subjects_keep_full_projection_results(monkeypatch, nested_first):
    """Given two effects producing one subject, then rebuilding after the collision preserves every resolution and detail."""
    snapshot = grown_shop(1)
    decision = snapshot.entries["decision/hold-policy"]
    options = listed(decision, "options")
    effects: dict[str, Value] = {"term/animal": {"facts": {"new": {"says": "New."}}}, "term/animal#facts/new": {}}
    options[0]["sets"] = dict(reversed(list(effects.items()))) if nested_first else effects
    options[0]["defers"] = ["term/animal#facts/new", "term/animal#facts/contact"]
    store(decision, "options", options)
    collisions = []
    add = Snapshot.add

    def counted(self, *args, **kwargs):
        result = add(self, *args, **kwargs)
        if not result:
            collisions.append(1)
        return result

    monkeypatch.setattr(Snapshot, "add", counted)
    assert_full_resolution(snapshot, monkeypatch)
    assert collisions


def test_unchanged_options_are_not_projected_in_every_state(monkeypatch):
    """Given many independent choices, checking their states builds far fewer option snapshots than options times states."""
    snapshot = grown_shop(15)
    calls, states = [], []
    project, plain = links.option_snapshot, checks.plain_check
    monkeypatch.setattr(links, "option_snapshot", lambda *args: (calls.append(1), project(*args))[1])
    monkeypatch.setattr(checks, "plain_check", lambda *args, **kwargs: (states.append(1), plain(*args, **kwargs))[1])
    check(snapshot)
    options = sum(len(entry.options()) for entry in snapshot.entries.values())
    assert len(states) > 20
    assert len(calls) < options * len(states) // 4


def resolution_builds(effects, monkeypatch):
    """How many projections two resolutions of one option build within one check scope."""
    snapshot = grown_shop(1)
    option = snapshot.entries["decision/hold-policy"].options()[0]
    target = Link("term/animal#facts/new", ("term",), "facts")
    built = []
    project = links.option_snapshot
    monkeypatch.setattr(links, "option_snapshot", lambda *args: (built.append(1), project(*args))[1])
    with snapshot.trusted_index() as indexed:
        for _ in range(2):
            links.option_resolution(indexed, option, [("x", target)], effects)
    return len(built)


def test_a_resolution_is_reused_when_nothing_it_depends_on_changed(monkeypatch):
    """Given an effect that produces a free subject, then the second resolution in a scope builds no second projection."""
    assert resolution_builds({"term/animal": {"facts": {"new": {"says": "New."}}}}, monkeypatch) == 1


def test_a_resolution_is_rebuilt_when_effects_produce_a_taken_subject(monkeypatch):
    """Given two effects that produce one subject, then which entry survives depends on order, so nothing is reused."""
    effects = {"term/animal": {"facts": {"new": {"says": "New."}}}, "term/animal#facts/new": {}}
    assert resolution_builds(effects, monkeypatch) == 2
    assert resolution_builds(dict(reversed(list(effects.items()))), monkeypatch) == 2


def test_a_resolution_is_rebuilt_when_an_effect_produces_a_subject_an_untouched_entry_holds(monkeypatch):
    """Given a nested target naming a fact that another entry's record already holds, then that clash is never reused."""
    assert resolution_builds({"term/animal#facts/contact": {}}, monkeypatch) == 2


def test_a_flow_owns_every_reachable_step_whose_subject_starts_with_its_address():
    """Given a flow whose id looks like a step of another, then both own the step under it, as when each flow was traced alone."""
    outer, inner = Record({"id": "b", "kind": "flow"}), Record({"id": "b#steps/x", "kind": "flow"})
    owned = by_flow({"flow/b#steps/x#steps/b", "flow/b#steps/x"}, [outer, inner])
    assert owned["flow/b"] == {"flow/b#steps/x#steps/b", "flow/b#steps/x"}
    assert owned["flow/b#steps/x"] == {"flow/b#steps/x#steps/b"}
