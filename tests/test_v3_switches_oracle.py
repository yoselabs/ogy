"""An operation-based oracle for switches: replay what happened without the displaced answer (ogy-zl2fy).

The oracle shares no code and no representation with `ogy.v3.transitions`. It keeps the real timeline of one target as
operations (answers and independent edits), then asks what the target would be had the answer chain never happened:
start from the state before the first answer and replay every independent edit as the change it made.
"""

import copy
import random

import pytest
from tests.test_v3_mutations import inspected
from tests.test_v3_receipts import persist_snapshot
from tests.test_v3_switches import LAYOUTS, choose

from ogy.v3.model import Record, Value, record_data
from ogy.v3.records import thaw_value
from ogy.v3.snapshot import Snapshot, load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch

Tree = dict[str, Value]
TARGET = "term/animal"
Diff = dict[tuple[str, ...], tuple[str, Value] | None]


def random_fact(rng: random.Random) -> Tree:
    fact: Tree = {}
    if rng.randrange(3):
        fact["says"] = rng.choice(["a", "b", "c"])
    if rng.randrange(3) == 0:
        fact["reads"] = []
    return fact


PATHS = [
    ("says",),
    ("facts",),
    ("facts", "f1"),
    ("facts", "f1", "says"),
    ("facts", "f1", "reads"),
    ("facts", "f2"),
    ("facts", "f2", "says"),
]


def single_patch(rng: random.Random) -> Tree:
    """One edit at one node: a value, an empty mapping or a deletion."""
    path = rng.choice(PATHS)
    value: Value = rng.choice([None, None, {}, "x", "y"]) if len(path) < 3 or path[-1] == "says" else rng.choice([None, []])
    if path == ("facts",):
        value = rng.choice([None, {}, {"f1": {"says": "a"}}, {"f2": {"reads": []}}])
    elif len(path) == 2:
        value = rng.choice([None, {}, {"says": "a"}, {"says": "b", "reads": []}])
    if path[-1] == "says" and value == {}:
        value = "x"
    result: Tree = {path[-1]: value}
    for key in reversed(path[:-1]):
        result = {key: result}
    return result


def random_patch(rng: random.Random) -> Tree:
    """A patch over `says` and `facts.f1/f2`: sets, empty mappings and deletions at every depth."""
    if rng.randrange(10) < 7:
        return single_patch(rng)
    patch: Tree = {}
    if rng.randrange(3) == 0:
        patch["says"] = rng.choice(["x", "y", None])
    kind = rng.randrange(5)
    if kind == 0:
        patch["facts"] = None
    elif kind == 1:
        patch["facts"] = {}
    else:
        facts: Tree = {}
        for name in ("f1", "f2"):
            choice = rng.randrange(4)
            if choice == 0:
                facts[name] = None
            elif choice == 1:
                facts[name] = random_fact(rng)
            elif choice == 2:
                facts[name] = {key: (None if rng.randrange(2) else value) for key, value in random_fact(rng).items()}
        patch["facts"] = facts
    return patch


def merged(tree: Tree, patch: Tree) -> Tree:
    result = copy.deepcopy(tree)
    for key, value in patch.items():
        if value is None:
            result.pop(key, None)
        elif isinstance(value, dict):
            base = result.get(key)
            result[key] = merged(base if isinstance(base, dict) else {}, value)
        else:
            result[key] = value
    return result


def nodes(tree: Tree, path: tuple[str, ...] = ()) -> dict[tuple[str, ...], tuple[str, Value]]:
    """Every node with its state: a present mapping or a value; an absent node has no entry."""
    found: dict[tuple[str, ...], tuple[str, Value]] = {}
    for key, value in tree.items():
        if isinstance(value, dict):
            found[(*path, key)] = ("map", None)
            found.update(nodes(value, (*path, key)))
        else:
            found[(*path, key)] = ("val", value)
    return found


def change(before: Tree, after: Tree) -> Diff:
    """What one independent edit did: each node whose state differs, None meaning it became absent."""
    old, new = nodes(before), nodes(after)
    return {path: new.get(path) for path in old.keys() | new.keys() if old.get(path) != new.get(path)}


def holder(tree: Tree, path: tuple[str, ...]) -> Tree:
    for key in path[:-1]:
        child = tree.get(key)
        if not isinstance(child, dict):
            child = tree[key] = {}
        tree = child
    return tree


def realize(tree: Tree, diff: Diff) -> None:
    """Make one recorded change happen on a different base: ancestors are created, deletions drop the subtree."""
    for path in sorted(diff, key=len):
        state = diff[path]
        if state is None:
            if any(path[:cut] in diff and diff[path[:cut]] is None for cut in range(1, len(path))):
                continue
            holder(tree, path).pop(path[-1], None)
        elif state[0] == "map":
            parent = holder(tree, path)
            if not isinstance(parent.get(path[-1]), dict):
                parent[path[-1]] = {}
        else:
            holder(tree, path)[path[-1]] = copy.deepcopy(state[1])


def content(root) -> Tree:
    value = dict(thaw_value(record_data(load(root).entries[TARGET])))  # type: ignore[arg-type]
    return {key: item for key, item in value.items() if key not in {"id", "kind", "area"}}


def world(rng: random.Random):
    start = merged({}, random_patch(rng))
    patches = {f"o{index}": random_patch(rng) for index in range(4)}
    return start, patches | {"omit": {}}


def run_ops(root, start: Tree, patches: dict[str, Tree], ops: list[tuple[str, str | Tree]], *, strict: bool = False) -> list[str]:
    """Play puts and answers through ogy and check each answer against the replay oracle."""
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop", "says": "Shop."}))
    snapshot.add(Record({"kind": "term", "id": "animal", "area": "shop", **start}))
    options = [{"id": name, "sets": {TARGET: patch}} for name, patch in patches.items() if name != "omit"]
    choices: Value = [*options, {"id": "omit"}]  # pyrefly: ignore[bad-assignment]
    snapshot.add(Record({"kind": "decision", "id": "policy", "area": "shop", "options": choices}))
    persist_snapshot(root, snapshot)
    state = merged({}, start)
    assert content(root) == state
    log: list[str] = []
    first: Tree | None = None  # the state before the first answer
    independent: list[Diff] = []
    for step, (kind, argument) in enumerate(ops):
        if kind == "put":
            assert isinstance(argument, dict)
            baseline = read_baseline(root)
            result = save_batch(root, baseline, inspected(baseline.snapshot, TARGET, "patch", argument))
            assert result.can_save or not strict, (log, argument, [finding.text for finding in result.findings])
            if not result.can_save:
                log.append(f"{step} refused put {argument}")
                continue
            after = content(root)
            log.append(f"{step} put {argument}")
            if first is not None and after != state:
                independent.append(change(state, after))
            state = after
            continue
        assert isinstance(argument, str)
        result = choose(root, argument)
        assert result.can_save or not strict, (log, argument, [finding.text for finding in result.findings])
        if not result.can_save:
            log.append(f"{step} refused answer {argument}: {[finding.text for finding in result.findings][:1]}")
            continue
        if first is None:
            first, expected = copy.deepcopy(state), merged(state, patches[argument])
        else:
            replayed = copy.deepcopy(first)
            for diff in independent:
                realize(replayed, diff)
            expected = merged(replayed, patches[argument])
        log.append(f"{step} answer {argument}")
        assert content(root) == expected, (log, "expected", expected, "got", content(root))
        state = expected
    return log


def random_ops(rng: random.Random, patches: dict[str, Tree], steps: int) -> list[tuple[str, str | Tree]]:
    ops: list[tuple[str, str | Tree]] = []
    current = None
    for _ in range(steps):
        if rng.randrange(2):
            ops.append(("put", random_patch(rng)))
        else:
            current = rng.choice([name for name in patches if name != current])
            ops.append(("answer", current))
    return ops


def run_case(root, seed: int, steps: int) -> list[str]:
    rng = random.Random(seed)
    start, patches = world(rng)
    return run_ops(root, start, patches, random_ops(rng, patches, steps))


SCRIPTS: dict[str, tuple[Tree, dict[str, Tree], list[tuple[str, str | Tree]]]] = {
    # An answer adds a field to a fact; an independent edit removes its other field; the answer is withdrawn.
    "fact-emptied-independently": (
        {"facts": {"f1": {"says": "a"}}},
        {"o0": {"facts": {"f1": {"reads": []}}}},
        [("answer", "o0"), ("put", {"facts": {"f1": {"says": None}}}), ("answer", "omit")],
    ),
    # An answer creates the term's only fact content; an independent edit adds a fact; the answer is withdrawn.
    "answer-created-fact-keeps-independent-fact": (
        {},
        {"o0": {"facts": {"f1": {"reads": []}}}},
        [("answer", "o0"), ("put", {"facts": {"f2": {"says": "b"}}}), ("answer", "omit")],
    ),
    # An independently deleted mapping stays deleted when the answer is withdrawn.
    "empty-mapping-restored": (
        {"facts": {}},
        {"o0": {"facts": {"f1": {"says": "a"}}}},
        [("answer", "o0"), ("answer", "omit")],
    ),
    "mapping-deleted-independently": (
        {"facts": {"f1": {"says": "a"}, "f2": {"says": "b"}}},
        {"o0": {"facts": {"f1": {"reads": []}}}},
        [("answer", "o0"), ("put", {"facts": {"f2": None}}), ("answer", "omit")],
    ),
    "independent-fact-emptied-then-switch-away": (
        {},
        {"o0": {"facts": {"f1": {"reads": []}}}, "o1": {"says": "x"}},
        [
            ("answer", "o0"),
            ("put", {"facts": {"f1": {"says": "a"}}}),
            ("answer", "o1"),
            ("put", {"facts": {"f1": {"says": None}}}),
            ("answer", "omit"),
        ],
    ),
    "mapping-deleted-after-switch": (
        {"facts": {"f1": {"says": "a"}}},
        {"o0": {"facts": {"f1": {"reads": []}}}, "o1": {"says": "x"}},
        [("answer", "o0"), ("answer", "o1"), ("put", {"facts": None}), ("answer", "omit")],
    ),
}


@pytest.mark.parametrize("name", sorted(SCRIPTS))
@LAYOUTS
def test_scripted_switches_match_the_replay_oracle(tmp_path, layout, name):
    start, patches, ops = SCRIPTS[name]
    run_ops(tmp_path / layout, start, {**patches, "omit": {}}, ops, strict=True)


def reconstructions(log: list[str]) -> int:
    """Answers that undid an earlier answer after an accepted independent edit: the cases that exercise reconstruction."""
    count, answered, edited = 0, False, False
    for line in log:
        kind = line.split()[1]
        if kind == "answer":
            count += answered and edited
            answered, edited = True, False
        elif kind == "put":
            edited = True
    return count


@LAYOUTS
@pytest.mark.parametrize("block", range(8))
def test_switches_match_the_replay_oracle(tmp_path, layout, block):
    covered = 0
    for seed in range(block * 8, block * 8 + 8):
        covered += reconstructions(run_case(tmp_path / str(seed) / layout, seed, 10))
    assert covered >= 4, "the generator no longer reaches switches after independent edits"
