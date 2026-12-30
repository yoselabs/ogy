from __future__ import annotations

import os
import random
from collections import Counter
from shutil import copytree
lazy from collections.abc import Iterator
lazy from pathlib import Path

import pytest
from git_porcelain import run_git
from tests.conftest import commit_files, init_repo
from tests.events.settling import answer, clash, paths, settle, write
from tests.events.test_v3_base_evidence import create
from tests.write.test_v3_mutations import inspected

from ogy.adapters.cli import run
from ogy.effective.assignments import effective_answers, given_as
from ogy.entries.model import Value, record_data
from ogy.review.review_cards import review_cards
from ogy.storage.git_reader import reading_objects
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write.answers import answer_batch
from ogy.write.writer import save_batch
lazy from ogy.storage.snapshot import Snapshot

TERMS = ("term/animal", "term/visitor")
CARDS: dict[str, tuple[str, Value]] = {
    "says": ("term/animal", {"says": "A living one."}),
    "says-too": ("term/animal", {"says": "A creature."}),
    "says-same": ("term/animal", {"says": "Animal."}),
    "avoid": ("term/animal", {"avoid": ["beast"]}),
    "size": ("term/animal", {"facts": {"size": {"says": "Size."}}}),
    "guest": ("term/visitor", {"says": "A guest."}),
}


def base(repo: Path, repository_templates: Path) -> Path:
    template = repository_templates / "merge-property"
    if template.exists():
        copytree(template, repo, dirs_exist_ok=True)
        return repo / "entries"
    init_repo(repo)
    root = repo / "entries"
    create(root, {"area/shop": {"area": "shop", "says": "Shop."}})
    term = {"area": "shop", "says": "Animal.", "avoid": ["pet"], "facts": {"age": {"says": "Age."}, "coat": {"says": "Coat."}}}
    create(root, dict.fromkeys(TERMS, term))
    create(
        root,
        {
            f"decision/{name}": {"area": "shop", "options": [{"id": "apply", "sets": {target: patch}}, {"id": "omit"}]}
            for name, (target, patch) in CARDS.items()
        },
    )
    commit_files(repo, "base")
    copytree(repo, template)
    return root


def fields(value: Value, path: tuple[str, ...] = ()) -> Iterator[tuple[tuple[str, ...], str]]:
    if isinstance(value, dict):
        for key, child in value.items():
            yield from fields(child, (*path, key))
    else:
        yield path, repr(value)


def state(root: Path, *, snapshot: Snapshot | None = None) -> dict[tuple[str, tuple[str, ...]], str]:
    snapshot = load(root) if snapshot is None else snapshot
    return {(address, path): value for address, entry in snapshot.entries.items() for path, value in fields(record_data(entry))}


@reading_objects()
def random_write(rng, root):
    if rng.random() < 0.5:
        card, option = rng.choice(list(CARDS)), rng.choice(["apply", "apply", "omit"])
        snapshot = load(root)
        shown = review_cards(snapshot, [f"decision/{card}"]).fingerprint
        choice: Value = [{"decision": f"decision/{card}", "option": option}]
        saved = answer_batch(root, choice, shown, said="This one.", by="owner", known=snapshot).can_save
        target, patch = CARDS[card]
        held = {(target, path) for path, _ in fields(patch)} if saved and option == "apply" else set()
        return f"answer {card} {option}", card if saved else None, held
    target = rng.choice(TERMS)
    patch = rng.choice(
        [
            {"says": rng.choice(["One.", "Two."])},
            {"avoid": [rng.choice(["critter", "monster"])]},
            {"facts": {"age": {"says": rng.choice(["Years.", "Months."])}}},
            {"facts": {"coat": None}},
            {"facts": {rng.choice(["tail", "name"]): {"says": "New."}}},
        ]
    )
    baseline = read_baseline(root)
    save_batch(root, baseline, inspected(baseline.snapshot, target, "patch", patch))
    return f"edit {target} {patch}", None, set()


def side(repo, name, rng):
    root = repo / "entries"
    run_git(repo, "checkout", "-q", "-b", name, "main", ambient=os.environ)
    touched, cards, log, held, edited, seen = set(), set(), [], set(), set(), set()
    before = state(root)
    for _ in range(rng.randint(1, 3)):
        what, card, holds = random_write(rng, root)
        held |= holds
        after = state(root)
        seen |= set(after.items())
        changed = {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
        touched |= changed
        edited |= changed if what.startswith("edit") else set()
        cards |= {card} - {None}
        log.append(what)
        before = after
    commit_any(repo, name)
    snapshot = load(root)
    return touched, cards, log, state(root, snapshot=snapshot), {a.id for a in effective_answers(snapshot)}, held, edited, seen


def commit_any(repo, name):
    if run_git(repo, "status", "--porcelain", ambient=os.environ).strip():
        commit_files(repo, name)


def counted(snapshot) -> set[str]:
    return {key for answer in effective_answers(snapshot) for key in given_as(snapshot, answer.id)}


def same_answers(left: list[str], right: list[str]) -> set[str]:
    given = [Counter(tuple(line.split()[1:3]) for line in log if line.startswith("answer ")) for log in (left, right)]
    once = [{card: option for card, option in side if sum(n for (c, _), n in side.items() if c == card) == 1} for side in given]
    return {card for card, option in once[0].items() if once[1].get(card) == option}


def overlap(left, right) -> bool:
    return any(a == b and (p == q[: len(p)] or q == p[: len(q)]) for a, p in left for b, q in right)


PAIR_PINNED, GRAPH_PINNED = (209, 265), (31, 38, 57, 76, 221, 272, 319, 375)


def seeds(variable: str, count: int, pinned: tuple[int, ...]):
    return range(int(os.environ[variable])) if variable in os.environ else (*range(count), *pinned)


@pytest.mark.parametrize("seed", seeds("OGY_MERGE_SEEDS", 50, PAIR_PINNED))
def test_two_random_branches_never_lose_a_change_silently(tmp_path, seed, capsys, repository_templates: Path):
    rng = random.Random(seed)  # noqa: S311
    root = base(tmp_path, repository_templates)
    alice = side(tmp_path, "alice", rng)
    bob = side(tmp_path, "bob", rng)
    story = f"seed {seed}: alice {alice[2]} bob {bob[2]}"
    run_git(tmp_path, "checkout", "-q", "alice", ambient=os.environ)
    try:
        run_git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", "bob", ambient=os.environ)
    except Exception:  # noqa: BLE001
        assert run_git(tmp_path, "diff", "--name-only", "--diff-filter=U", ambient=os.environ).strip(), story
        run_git(tmp_path, "checkout", "-q", "--ours", "--", "entries", ambient=os.environ)
        commit_any(tmp_path, "ours")
        picked = load(root)
        assert not picked.errors, f"{story}: unloadable: {picked.errors}"
        every_path_loses_nothing_unasked(tmp_path, (alice, bob), story)
        return
    snapshot = load(root)
    assert not snapshot.errors, f"{story}: unloadable: {snapshot.errors}"
    code = run(["check", str(root)])
    output = capsys.readouterr().out
    if snapshot.forks:
        assert code == 1 and "clash on" in output, f"{story}: {code}"
        every_path_loses_nothing_unasked(tmp_path, (alice, bob), story)
        return
    assert code == 0, f"{story}: {output}"
    assert "incompatible effective prescriptions" not in output, f"{story}: two answers apart and no fork: {output}"
    both = same_answers(alice[2], bob[2])
    theirs = {(CARDS[card][0], path) for card in both for path, _ in fields(CARDS[card][1])}
    alike = {key for key in theirs if alice[3].get(key) == bob[3].get(key)}
    for one, other in ((alice, bob), (bob, alice)):
        written = (other[0] | other[5]) - alike
        assert not overlap(one[0] - alike, written), f"{story}: a field changed on one side, written on both, without a fork"
    assert alice[1] & bob[1] <= both, f"{story}: one card answered on both sides without a fork"
    now = state(root)
    for touched, _, _, theirs, *_ in (alice, bob):
        assert {key: now.get(key) for key in touched} == {key: theirs.get(key) for key in touched}, f"{story}: a change is lost"
    assert (alice[4] | bob[4]) <= counted(snapshot) | superseded(snapshot), f"{story}: an answer is lost"
    baseline = read_baseline(root)
    fresh = inspected(baseline.snapshot, "term/animal", "patch", {"facts": {"later": {"says": "Later."}}})
    result = save_batch(root, baseline, fresh)
    assert result.can_save, f"{story}: the next write is refused: {result.findings}"
    random_write(rng, root)
    after = load(root)
    assert not after.errors and not after.forks, f"{story}: the next write: {after.errors} {after.forks}"


def every_path_loses_nothing_unasked(repo, sides, story):
    found = clash(repo / "entries")
    offered = paths(found)
    for number, picks in enumerate(random.Random(len(offered)).sample(offered, min(4, len(offered)))):  # noqa: S311
        copy = repo.parent / f"{repo.name}-{number}"
        copytree(repo, copy)
        root = copy / "entries"
        resolve(root, picks, story, seen=found.fingerprint)
        now = state(root)
        for one, other in (sides, sides[::-1]):
            for field in one[6]:
                kept = now.get(field) == one[3].get(field)
                assert kept or overlap({field}, other[0] | other[5]), f"{story}: {picks} dropped {field} unasked"


def resolve(root, picks, story, *, seen: str | None = None):
    result = settle(root, picks, seen=seen)
    assert result.can_save, f"{story}: {picks} refused: {result.findings}"
    after = load(root)
    assert not after.errors and not after.forks, f"{story}: {picks}: {after.errors} {after.forks}"
    cards = [answer.decision for answer in effective_answers(after)]
    assert len(cards) == len(set(cards)), f"{story}: {picks}: two answers to one card"


def superseded(snapshot) -> set[str]:
    return {edge.text("event") for event in snapshot.history.events.values() for edge in event.records("supersedes")}


def merge_taking(repo, other, take_side):
    try:
        run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", other, ambient=os.environ)
    except Exception:  # noqa: BLE001
        run_git(repo, "checkout", "-q", f"--{take_side}", "--", "entries", ambient=os.environ)
        run_git(repo, "add", "-A", ambient=os.environ)
        run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "--no-edit", "-q", ambient=os.environ)


def changed_fields(snapshot) -> dict[str, dict]:
    result = {}
    for name, event in snapshot.history.events.items():
        changes = result[name] = {}
        for target, before in event.child("before").data.items():
            images = []
            for ref in (before, event.child("after").value(target)):
                image = snapshot.history.resolve(target, ref, snapshot.entries) if isinstance(ref, str) else {}
                images.append(dict(fields(image)))
            old, new = images
            for path in old.keys() | new.keys():
                if old.get(path) != new.get(path):
                    changes[target, path] = new.get(path)
    return result


def nothing_lost(root, story):
    snapshot = load(root)
    events, ancestors = snapshot.history.events, snapshot.history.ancestors()
    changes, now = changed_fields(snapshot), state(root, snapshot=snapshot)
    named = [
        (name, choice.text("target"), tuple(choice.strings("field")))
        for event in events.values()
        if event.text("operation") == "resolve"
        for choice in event.child("resolve").records("choices")
        for name in choice.strings("set_aside")
    ]
    for name, event in events.items():
        if event.text("operation") == "resolve":
            continue
        for (target, path), value in changes[name].items():
            if now.get((target, path)) == value or name in snapshot.history.set_aside:
                continue
            later = any(name in ancestors[other] and other != name and overlap({(target, path)}, set(changes[other])) for other in events)
            dropped = any(n == name and t == target and overlap({(target, path)}, {(target, field)}) for n, t, field in named)
            assert later or dropped, f"{story}: {event.text('operation')} {target} {path}={value} is gone and nobody was asked"
    standing = counted(snapshot) | superseded(snapshot) | snapshot.history.set_aside
    for name, event in events.items():
        if event.text("operation") == "answer" and event.text("condition") != "pending":
            assert name in standing, f"{story}: an answer is gone and nobody was asked"


def offered(found):
    return [(c.id, c.target, c.path, [(n, o.value, sorted(o.events)) for n, o in c.options], c.when) for c in found.choices]


def joined(repo, names, target: str, take_side: str, story: str):
    run_git(repo, "checkout", "-q", "-B", target, names[0], ambient=os.environ)
    for other in names[1:]:
        merge_taking(repo, other, take_side)
    snapshot = load(repo / "entries")
    assert not snapshot.errors, f"{story}: unloadable after the merge: {snapshot.errors}"


@pytest.mark.parametrize("seed", seeds("OGY_SETTLEMENT_SEEDS", 20, GRAPH_PINNED))
def test_a_random_merge_graph_with_settlements_on_the_way_stays_sound(tmp_path, seed, capsys, repository_templates: Path):
    rng = random.Random(seed)  # noqa: S311
    repo = tmp_path / "repo"
    repo.mkdir()
    root = base(repo, repository_templates)
    names = ["alice", "bob", "carol", "dave"][: rng.randint(3, 4)]
    written = set(state(root).items())
    logs = []
    for name in names:
        touched = side(repo, name, rng)
        logs.append(f"{name} {touched[2]}")
        written |= touched[7]
    story = f"seed {seed}: {'; '.join(logs)}"
    for _ in range(rng.randint(2, 5)):
        into, other = rng.sample(names, 2)
        run_git(repo, "checkout", "-q", into, ambient=os.environ)
        take_side = rng.choice(["ours", "theirs"])
        story += f"; {into} merges {other} ({take_side})"
        merge_taking(repo, other, take_side)
        snapshot = load(root)
        assert not snapshot.errors, f"{story}: unloadable: {snapshot.errors}"
        found = clash(root, snapshot=snapshot)
        red, open_now = bool(run(["check", str(root)])), bool(load(root).forks)
        assert red == open_now, f"{story}: check {'red' if red else 'green'} with {load(root).forks}"
        capsys.readouterr()
        if found.choices and rng.random() < 0.7:
            picks = rng.choice(paths(found))
            story += f"; resolve {picks}"
            resolve(root, picks, story, seen=found.fingerprint)
        before_write = load(root)
        if not before_write.forks and rng.random() < 0.4:
            story += f"; {random_write(rng, root)[0]}"
            after_write = load(root)
        else:
            after_write = before_write
        written |= set(state(root, snapshot=after_write).items()) if not after_write.forks else set()
        commit_any(repo, into)
    order = rng.sample(names, len(names))
    joined(repo, order, "one", "ours", story)
    found = clash(root)
    reading = offered(found)
    picks = rng.choice(paths(found))
    story += f"; all merged {order}; resolve {picks}"
    if found.choices or run(["check", str(root)]):
        resolve(root, picks, story, seen=found.fingerprint)
    one = state(root)
    commit_any(repo, "one")
    joined(repo, order[::-1], "two", "theirs", story)
    assert offered(clash(root)) == reading, f"{story}: another merge order asks another thing"
    if found.choices or run(["check", str(root)]):
        resolve(root, picks, story)
    assert state(root) == one, f"{story}: another merge order gives other entries: {set(state(root).items()) ^ set(one.items())}"
    capsys.readouterr()
    assert run(["check", str(root)]) == 0, f"{story}: {capsys.readouterr().out}"
    nothing_lost(root, story)
    assert set(one.items()) <= written, f"{story}: a value nobody wrote: {set(one.items()) - written}"


OPTIONS = [{"id": "a"}, {"id": "b"}, {"id": "c", "sets": {"term/hold": {"says": "Kept aside."}}}]


def part(value):
    return lambda root: write(root, "term/hold", {"facts": {"until": value}})


MOVES = {
    "drop part": part(None),
    "part says": part({"says": "B."}),
    "part says other": part({"says": "C."}),
    "term says": lambda root: write(root, "term/hold", {"says": "Booked."}),
    "drop option": lambda root: write(root, "decision/word", {"options": OPTIONS[:2]}),
    "answer it": lambda root: answer(root, "word", "c"),
    "answer other": lambda root: answer(root, "word", "b"),
}


def removal_base(repo: Path, repository_templates: Path, *, edited: bool) -> Path:
    template = repository_templates / ("removal-edited" if edited else "removal-original")
    if template.exists():
        copytree(template, repo, dirs_exist_ok=True)
        return repo / "entries"
    init_repo(repo)
    root = repo / "entries"
    create(root, {"area/shop": {"area": "shop", "says": "Shop."}})
    create(root, {"term/hold": {"area": "shop", "says": "A hold.", "facts": {"age": {"says": "Age."}, "until": {"says": "A."}}}})
    create(root, {"decision/word": {"area": "shop", "says": "Which word?", "options": OPTIONS}})
    if edited:
        write(root, "term/hold", {"says": "The hold."})
    commit_files(repo, "base")
    copytree(repo, template)
    return root


@pytest.mark.parametrize("seed", seeds("OGY_REMOVAL_SEEDS", 30, (32, 40, 78, 84, 93, 103)))
def test_a_removal_settled_before_a_third_branch_arrives_loses_nothing(tmp_path, seed, capsys, repository_templates: Path):
    rng = random.Random(seed)  # noqa: S311
    repo = tmp_path / "repo"
    repo.mkdir()
    root = removal_base(repo, repository_templates, edited=bool(seed % 2))
    chosen = [rng.choice(["drop part", "drop option"]), rng.choice(list(MOVES)), rng.choice(list(MOVES))]
    for name, move in zip(("alice", "bob", "carol"), chosen, strict=True):
        run_git(repo, "checkout", "-q", "-b", name, "main", ambient=os.environ)
        MOVES[move](root)
        commit_any(repo, name)
    story = f"seed {seed}: {chosen}"
    run_git(repo, "checkout", "-q", "alice", ambient=os.environ)
    for other in ("bob", "carol"):
        take_side = rng.choice(["ours", "theirs"])
        merge_taking(repo, other, take_side)
        assert not load(root).errors, f"{story}: unloadable: {load(root).errors}"
        found = clash(root)
        story += f"; merged {other} ({take_side})"
        if found.choices or run(["check", str(root)]):
            picks = rng.choice(paths(found))
            story += f"; resolve {picks}"
            resolve(root, picks, story, seen=found.fingerprint)
        commit_any(repo, other)
    capsys.readouterr()
    assert run(["check", str(root)]) == 0, f"{story}: {capsys.readouterr().out}"
    nothing_lost(root, story)
    write(root, "decision/word", {"says": "Which, at last?"})
    assert not load(root).errors, f"{story}: the next write: {load(root).errors}"
