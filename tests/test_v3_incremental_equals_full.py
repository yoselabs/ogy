"""ogy-m36w: projected option links agree with resolving every option afresh."""

import random

import pytest
from tests.test_v3_check_scaling import grown_shop, listed, store

from ogy.v3 import checks, links
from ogy.v3.checks import check
from ogy.v3.model import Record, Value
from ogy.v3.snapshot import Snapshot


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
