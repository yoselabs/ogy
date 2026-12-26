"""An operation-based oracle for switches: replay what happened without the displaced answer (ogy-zl2fy).

The oracle shares no code and no representation with `ogy.review.transitions`. It keeps the real timeline of one target as
operations (answers and independent edits), then asks what the target would be had the answer chain never happened:
start from the state before the first answer and replay every independent edit as the change it made. A removed fact is
the one thing never replayed back (ogy-hsyb3): see `Removed`.
"""

import copy
import random

import pytest
from tests.review.test_v3_receipts import persist_snapshot, shop
from tests.v3_records import choose, command_answer, tomorrow
from tests.write.test_v3_mutations import inspected
from tests.write.test_v3_switches import CAP, edit

from ogy.adapters.cli import run
from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, Value, record_data
from ogy.entries.records import thaw_value
from ogy.review.review_cards import review_cards
from ogy.storage.snapshot import Snapshot, load
from ogy.storage.storage import read_baseline
from ogy.write.answers import answer_batch
from ogy.write.writer import save_batch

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


def merged(tree: Tree | None, patch: Tree | None) -> Tree | None:
    """Apply a patch; None as a patch removes the whole entry, `area` places the entry and is not content."""
    if patch is None:
        return None
    result = copy.deepcopy(tree) if tree is not None else {}
    for key, value in patch.items():
        if key == "area":
            continue
        if value is None:
            result.pop(key, None)
        elif isinstance(value, dict):
            base = result.get(key)
            result[key] = merged(base if isinstance(base, dict) else {}, value)
        else:
            result[key] = value
    return result


def nodes(tree: Tree | None, path: tuple[str, ...] = ()) -> dict[tuple[str, ...], tuple[str, Value]]:
    """Every node with its state: a present mapping or a value; an absent node has no entry."""
    found: dict[tuple[str, ...], tuple[str, Value]] = {}
    if tree is None:
        return found
    if not path:
        found[()] = ("map", None)
    for key, value in tree.items():
        if isinstance(value, dict):
            found[(*path, key)] = ("map", None)
            found.update(nodes(value, (*path, key)))
        else:
            found[(*path, key)] = ("val", value)
    return found


def change(before: Tree | None, after: Tree | None) -> Diff:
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


def realize(tree: Tree | None, diff: Diff) -> Tree | None:
    """Make one recorded change happen on a different base: ancestors are created, deletions drop the subtree."""
    if diff.get(()) is None and () in diff:
        return None
    result: Tree = {} if tree is None else tree
    for path in sorted((path for path in diff if path), key=len):
        state = diff[path]
        if state is None:
            if any(path[:cut] in diff and diff[path[:cut]] is None for cut in range(1, len(path))):
                continue
            parent: Value = result
            for key in path[:-1]:
                parent = parent.get(key) if isinstance(parent, dict) else None
            if isinstance(parent, dict):
                parent.pop(path[-1], None)
        elif state[0] == "map":
            parent = holder(result, path)
            if not isinstance(parent.get(path[-1]), dict):
                parent[path[-1]] = {}
        else:
            holder(result, path)[path[-1]] = copy.deepcopy(state[1])
    return result


def content(root) -> Tree | None:
    entry = load(root).entries.get(TARGET)
    if entry is None:
        return None
    value = dict(thaw_value(record_data(entry)))  # type: ignore[arg-type]
    return {key: item for key, item in value.items() if key not in {"id", "kind", "area"}}


def world(rng: random.Random) -> tuple[Tree, dict[str, Tree | None]]:
    start = merged(None, random_patch(rng))
    assert start is not None
    patches: dict[str, Tree | None] = {f"o{index}": random_patch(rng) for index in range(4)}
    return start, patches | {"omit": {}}


DEFAULT = "policy"


def split(name: str) -> tuple[str, str]:
    """`option` is on the default decision; `decision:option` names another one."""
    decision, _, option = name.rpartition(":")
    return decision or DEFAULT, option


def ask(root, name: str, *, pending: bool):
    decision, option = split(name)
    if not pending:
        return choose(root, option, decision=f"decision/{decision}")
    display = review_cards(load(root), [f"decision/{decision}"])
    choice: Value = [{"decision": f"decision/{decision}", "option": option, "until": tomorrow()}]
    return answer_batch(root, choice, display.fingerprint, said="Not yet.", by="owner")


def seeded(root, start: Tree | None, patches: dict[str, Tree | None]) -> None:
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "area", "id": "shop", "area": "shop", "says": "Shop."}))
    if start is not None:
        snapshot.add(Record({"kind": "term", "id": "animal", "area": "shop", **start}))
    options: dict[str, list[Value]] = {}
    for name, patch in patches.items():
        decision, option = split(name)
        if option != "omit":
            options.setdefault(decision, [{"id": "omit"}]).append({"id": option, "sets": {TARGET: patch}})
    for decision, choices in options.items():
        snapshot.add(Record({"kind": "decision", "id": decision, "area": "shop", "options": choices}))
    persist_snapshot(root, snapshot)


def replayed(start: Tree | None, entries: list[tuple], current: dict[str, int], patches: dict[str, Tree | None]) -> Tree | None:
    """The target had the displaced answers never happened: the start, every independent edit as the change it made,
    and each decision's latest answer in the order the answers were given."""
    state = merged(None, start) if start is not None else None
    for index, entry in enumerate(entries):
        if entry[0] == "put":
            state = realize(state, entry[1])
        elif current[entry[1]] == index:
            state = merged(state, patches[entry[2]])
    return state


def facts(tree: Tree | None) -> set[str]:
    found = (tree or {}).get("facts")
    return set(found) if isinstance(found, dict) else set()


def nulls(patch: Tree | None, name: str) -> bool:
    """Whether a patch removes the fact by `null`, at it or above it."""
    if patch is None:
        return True
    if "facts" not in patch:
        return False
    found = patch["facts"]
    return found is None or (isinstance(found, dict) and name in found and found[name] is None)


class Removed:
    """Which facts are out. One a `null` or an edit took stays out. One a decision's change of answer undid comes back when the
    decision chooses an option that had it."""

    def __init__(self) -> None:
        self.dead: set[str] = set()
        self.undone: dict[str, str] = {}  # fact -> the decision that may bring it back
        self.holders: dict[tuple[str, str], set[str]] = {}
        self.created: set[tuple[str, str]] = set()

    def answer(self, decision: str, option: str, patch: Tree | None, before: Tree | None, expected: Tree | None) -> Tree | None:
        """`expected` from the replay, without what stays out."""
        for name, owner in list(self.undone.items()):
            if owner == decision and option in self.holders.get((decision, name), ()) and not nulls(patch, name):
                del self.undone[name]
        out = self.dead | self.undone.keys()
        if expected is not None and isinstance(found := expected.get("facts"), dict) and found.keys() & out:
            kept = {name: value for name, value in found.items() if name not in out}
            expected = {key: value for key, value in expected.items() if key != "facts"}
            # An empty mapping stays where one was, or where the option writes one without writing what is out.
            wrote = patch.get("facts") if patch else None
            empty = isinstance(wrote, dict) and all(wrote[name] is None for name in wrote.keys() & out)
            if kept or empty or (before is not None and "facts" in before):
                expected["facts"] = kept
        for name in facts(before) - facts(expected):
            if (decision, name) in self.created and not nulls(patch, name):
                self.undone[name] = decision
            else:
                self.dead.add(name)
        for name in facts(expected):
            self.holders.setdefault((decision, name), set()).add(option)
            if name not in facts(before):
                self.created.add((decision, name))
        return expected


def run_ops(
    root, start: Tree | None, patches: dict[str, Tree | None], ops: list[tuple[str, str | Tree]], *, strict: bool = False
) -> list[str]:
    """Play puts and answers through ogy; every expectation comes from the operations alone, never from ogy's output."""
    seeded(root, start, patches)
    patches = {f"{split(name)[0]}:{split(name)[1]}": patch for name, patch in patches.items()}
    patches |= {f"{decision}:omit": {} for decision in {name.rpartition(":")[0] for name in patches}}
    actual = merged(None, start) if start is not None else None
    assert content(root) == actual
    log: list[str] = []
    entries: list[tuple] = []  # ("put", diff) or ("answer", decision, qualified option)
    current: dict[str, int] = {}
    removed = Removed()
    for step, (kind, argument) in enumerate(ops):
        if kind == "put":
            assert isinstance(argument, dict)
            baseline = read_baseline(root)
            result = save_batch(root, baseline, inspected(baseline.snapshot, TARGET, "patch", argument))
            assert result.can_save or not strict, (log, argument, [finding.text for finding in result.findings])
            if not result.can_save:
                log.append(f"{step} refused put {argument}")
                continue
            after = merged(actual, argument)
            assert content(root) == after, (log, "put", argument, "expected", after, "got", content(root))
            entries.append(("put", change(actual, after)))
            removed.dead |= facts(actual) - facts(after)
            actual = after
            log.append(f"{step} put {argument}")
            continue
        assert isinstance(argument, str)
        decision, option = split(argument)
        pending = kind == "pending"
        result = ask(root, argument, pending=pending)
        assert result.can_save or not strict, (log, argument, [finding.text for finding in result.findings])
        if not result.can_save:
            log.append(f"{step} refused answer {argument}: {[finding.text for finding in result.findings][:1]}")
            continue
        if pending:
            log.append(f"{step} pending {argument}")
            assert content(root) == actual, (log, "a pending answer changed the target")
            continue
        entries.append(("answer", decision, f"{decision}:{option}"))
        current[decision] = len(entries) - 1
        replay = replayed(start, entries, current, patches)
        expected = removed.answer(decision, option, patches[f"{decision}:{option}"], actual, replay)
        log.append(f"{step} answer {argument}")
        assert content(root) == expected, (log, "expected", expected, "got", content(root))
        actual = expected
    return log


def random_ops(rng: random.Random, patches: dict[str, Tree | None], steps: int) -> list[tuple[str, str | Tree]]:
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


SCRIPTS: dict[str, tuple[Tree | None, dict[str, Tree | None], list[tuple[str, str | Tree]]]] = {
    "independent-put-before-first-answer": (
        {},
        {"o0": {"facts": {"f1": {"reads": []}}}},
        [("put", {"facts": {"f1": {"says": "a"}}}), ("answer", "o0"), ("answer", "omit")],
    ),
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
    # Retained events that are not the answer's (a removal) still show what was edited independently.
    "independent-removal-event-keeps-emptied-fact": (
        {"facts": {"f2": {"says": "b"}}},
        {"o0": {"facts": {"f1": {"reads": []}}}},
        [
            ("answer", "o0"),
            ("put", {"facts": {"f1": {"says": "a"}}}),
            ("put", {"facts": {"f1": {"says": None}, "f2": None}}),
            ("answer", "omit"),
        ],
    ),
    # A pending answer shows the target between independent edits; it never applies.
    "pending-answer-keeps-independent-entry": (
        None,
        {"o0": {"area": "shop", "facts": {"f1": {"reads": []}}}, "hold": None},
        [
            ("answer", "o0"),
            ("put", {"facts": {"f1": {"says": "a"}}}),
            ("pending", "hold"),
            ("put", {"facts": {"f1": {"says": None}}}),
            ("answer", "omit"),
        ],
    ),
    # The same, with the pending answer choosing an option that has no effects at all.
    "pending-omit-keeps-independent-entry": (
        None,
        {"o0": {"area": "shop", "facts": {"f1": {"reads": []}}}},
        [
            ("answer", "o0"),
            ("put", {"facts": {"f1": {"says": "a"}}}),
            ("pending", "omit"),
            ("put", {"facts": {"f1": {"says": None}}}),
            ("answer", "omit"),
        ],
    ),
    # Two independent edits that undo each other leave no event of their own; the entry must still survive.
    "put-and-revert-keeps-independent-entry": (
        None,
        {"o0": {"area": "shop", "facts": {"f1": {"reads": []}}}},
        [
            ("answer", "o0"),
            ("put", {"facts": {"f1": {"says": "a"}}}),
            ("put", {"facts": {"f1": {"says": None}}}),
            ("answer", "omit"),
        ],
    ),
    # Two decisions on one term; the facts mapping is deleted independently between their answers.
    "two-decisions-independent-delete-a-first": (
        {"facts": {"f2": {"says": "x"}}},
        {"a:o0": {"facts": {"f1": {"says": "a"}}}, "b:o0": {"facts": {"f1": {"reads": []}}}},
        [("answer", "a:o0"), ("answer", "b:o0"), ("put", {"facts": {"f2": None}}), ("answer", "a:omit"), ("answer", "b:omit")],
    ),
    "two-decisions-independent-delete-early": (
        {"facts": {"f2": {"says": "x"}}},
        {"a:o0": {"facts": {"f1": {"says": "a"}}}, "b:o0": {"facts": {"f1": {"reads": []}}}},
        [("answer", "a:o0"), ("put", {"facts": {"f2": None}}), ("answer", "b:o0"), ("answer", "a:omit"), ("answer", "b:omit")],
    ),
    "two-decisions-independent-delete-b-first": (
        {"facts": {"f2": {"says": "x"}}},
        {"a:o0": {"facts": {"f1": {"says": "a"}}}, "b:o0": {"facts": {"f1": {"reads": []}}}},
        [("answer", "a:o0"), ("answer", "b:o0"), ("put", {"facts": {"f2": None}}), ("answer", "b:omit"), ("answer", "a:omit")],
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
def test_scripted_switches_match_the_replay_oracle(tmp_path, name):
    start, patches, ops = SCRIPTS[name]
    run_ops(tmp_path / "entries", start, {**patches, "omit": {}}, ops, strict=True)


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


@pytest.mark.parametrize("block", range(8))
def test_switches_match_the_replay_oracle(tmp_path, block):
    covered = 0
    for seed in range(block * 8, block * 8 + 8):
        covered += reconstructions(run_case(tmp_path / str(seed) / "entries", seed, 10))
    assert covered >= 4, "the generator no longer reaches switches after independent edits"


def switching(tmp_path, *options: dict[str, Value]):
    """A shop whose decision/policy offers `options` as a, b, c, with a in force."""
    root = tmp_path / "entries"
    snapshot = shop()
    offered: list[Value] = [{"id": name, "sets": sets} if sets else {"id": name} for name, sets in zip("abc", options, strict=False)]
    snapshot.entries["decision/policy"].write("options", offered)
    persist_snapshot(root, snapshot)
    assert choose(root, "a").can_save
    return root


CREATES: dict[str, Value] = {CAP: {"area": "shop", "value": 9, "unit": "days"}}


def test_what_something_else_removed_is_not_written_back_by_another_decision(tmp_path, capsys):
    # Given an option writes into an entry, and another decision removed that entry
    root = switching(tmp_path, {}, {"parameter/hold": {"value": 4}})
    snapshot = load(root)
    snapshot.add(Record({"kind": "decision", "id": "drop", "area": "shop", "options": [{"id": "gone", "sets": {"parameter/hold": None}}]}))
    persist_snapshot(root, snapshot, history=False)
    assert choose(root, "b").can_save
    assert choose(root, "a").can_save
    assert choose(root, "gone", decision="decision/drop").can_save
    capsys.readouterr()
    # When the person asks for that option again
    assert run(["show", "decision/policy", str(root), "--view", "impact"]) == 0
    preview = capsys.readouterr().out
    result = choose(root, "b")
    # Then it is refused, and the preview said so
    assert "cannot be chosen" in preview, preview
    assert not result.can_save
    assert "parameter/hold" not in load(root).entries


@pytest.mark.parametrize("moved", [False, True])
def test_an_edited_created_entry_leaves_whole_and_comes_back_with_the_edit(tmp_path, capsys, moved):
    # Given b created an entry that was then edited by hand, or moved
    root = switching(tmp_path, {}, CREATES)
    assert choose(root, "b").can_save
    address = CAP
    if moved:
        live = load(root)
        member: Value = {"address": CAP, "move": {"id": "cap2"}}
        seen: list[Value] = [{"address": CAP, "seen": fingerprint(record_data(live.entries[CAP]))}]
        result = save_batch(root, read_baseline(root), {"members": [member], "inspection": {"targets": seen}})
        assert result.can_save, result.findings
        address = "parameter/cap2"
    else:
        edit(root, CAP, "says", "Edited by hand.")
    # When the person confirms it, changes away and back, twice
    for round_ in range(2):
        for option in ("b", "a"):
            result = choose(root, option)
            assert result.can_save, (round_, option, result.findings)
        # Then it is out whole, its kept copy holds the edit, and nothing else can take its id
        assert address not in load(root).entries
        capsys.readouterr()
        assert run(["show", address, str(root)]) == 0
        assert moved or "Edited by hand." in capsys.readouterr().out
        assert run(["show", "decision/policy", str(root), "--view", "impact", "--option", "b"]) == 0
        preview = capsys.readouterr().out
        assert moved or "is back, with what was edited in it: says" in preview, preview
        assert command_answer(root, "decision/policy", "b") == 0, (round_, capsys.readouterr().out)
        assert moved or load(root).entries[address].value("says") == "Edited by hand."
        assert not load(root).errors
        assert run(["check", str(root)]) == 0


def test_find_lists_a_removed_entry_once_and_show_prints_a_live_part(tmp_path, capsys):
    root = switching(tmp_path, {}, CREATES)
    for option in ("b", "a", "b", "a"):
        assert choose(root, option).can_save
    capsys.readouterr()
    assert run(["find", str(root), "cap"]) == 0
    found = capsys.readouterr().out
    assert found.count(f"removed: {CAP}:") == 1, found
    snapshot = load(root)
    snapshot.add(Record({"kind": "term", "id": "animal", "area": "shop", "facts": {"age": {"says": "Its age."}}}))
    persist_snapshot(root, snapshot, history=False)
    assert run(["show", "term/animal#facts/age", str(root)]) == 0
    assert "Its age." in capsys.readouterr().out
