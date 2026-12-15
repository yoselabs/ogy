"""Seeded leaf timelines exercise the reconstruction definition independently."""

import random

from ogy.v3.history import History
from ogy.v3.model import Record, Value
from ogy.v3.snapshot import Snapshot
from ogy.v3.transitions import flattened, restored_leaves, restored_value
from ogy.v3.values import Unresolved


def flat_image(value):
    # Iterative oracle: empty tuples tag EMPTY, lists remain literal leaves.
    result = {}
    pending: list[tuple[tuple[str, ...], Value]] = [((), value)]
    while pending:
        path, item = pending.pop()
        if item is Unresolved.MISSING:
            continue
        if isinstance(item, dict) and item:
            pending.extend(((*path, key), child) for key, child in item.items())
        else:
            result[path] = () if item == {} else item
    return result


def oracle(chain, live):
    current = flat_image(live)
    images = [(flat_image(before), flat_image(after)) for before, after in chain]
    paths = set(current).union(*(set(side) for pair in images for side in pair))
    result = {}
    for path in paths:
        value = current.get(path, Unresolved.MISSING)
        for before, after in images:
            if value != after.get(path, Unresolved.MISSING):
                break
            value = before.get(path, Unresolved.MISSING)
        result[path] = value
    return result, paths


def random_tree(rng, depth=0) -> dict[str, Value]:
    result: dict[str, Value] = {}
    for key in ("a", "b", "c"):
        choice = rng.randrange(5)
        if choice == 0:
            continue
        if key != "c" and depth < 2:
            result[key] = {} if choice == 1 else random_tree(rng, depth + 1)
        else:
            result[key] = rng.choice([1, 2, [], [1, 2]])
    return result


def random_image(rng) -> Value:
    if rng.randrange(5) == 0:
        return Unresolved.MISSING
    return {"id": "animal", "kind": "term", **random_tree(rng)}


def timeline_snapshot(chain, live):
    events, images = {}, {}
    for index, pair in enumerate(reversed(chain)):
        sides = {}
        for side, image in zip(("before", "after"), pair, strict=True):
            ref = f"{side}-{index}"
            if image is Unresolved.MISSING:
                sides[side] = {"term/animal": None}
            else:
                images[ref] = Record(image)
                sides[side] = {"term/animal": ref}
        events[str(index)] = Record(
            {
                **sides,
                "choice": {"decision": "decision/policy"},
                "supersedes": [{"event": str(index - 1), "target": "term/animal"}] if index else [],
            }
        )
    entries = {} if live is Unresolved.MISSING else {"term/animal": Record(live)}
    return Snapshot(entries=entries, history=History(events=events, content=images)), str(len(chain) - 1)


def test_random_leaf_timelines_match_oracle_and_invariants():
    rng = random.Random(815032)
    for case in range(300):
        outside = case % 3 != 0
        before = random_image(rng)
        chronological = []
        for _ in range(rng.randint(1, 5)):
            if outside and rng.randrange(2):
                before = random_image(rng)
            after = random_image(rng)
            chronological.append((before, after))
            before = after
        live = random_image(rng) if outside else chronological[-1][1]
        chain = list(reversed(chronological))
        expected, universe = oracle(chain, live)
        rolled = restored_leaves(flattened(live), [(flattened(b), flattened(a)) for b, a in chain])
        actual_leaves = {path: () if value == {} else value for path, value in rolled.items()}
        assert actual_leaves == expected, case
        surviving = {path: value for path, value in expected.items() if value is not Unresolved.MISSING}
        canonical = {
            path: value
            for path, value in surviving.items()
            if value != () or not any(other[: len(path)] == path and len(other) > len(path) for other in surviving)
        }
        snapshot, latest = timeline_snapshot(chain, live)
        actual = flat_image(restored_value(snapshot, latest, "term/animal"))
        assert actual == canonical, case
        if not outside:
            assert actual == flat_image(chronological[0][0]), case
        last, current = flat_image(chain[0][1]), flat_image(live)
        for path in universe:
            if current.get(path, Unresolved.MISSING) != last.get(path, Unresolved.MISSING):
                assert actual_leaves[path] == current.get(path, Unresolved.MISSING), (case, path)
        assert actual.keys() <= universe, case
