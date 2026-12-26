"""Two random branches of answers and field edits, merged by Git: both changes stand, a fork is named, or Git stops the merge."""

from __future__ import annotations

import os
import random
from shutil import copytree

import pytest
from git_porcelain import run_git
from tests.conftest import commit, init_repo
from tests.events.test_v3_base_evidence import create
from tests.write.test_v3_mutations import inspected

from ogy.adapters.cli import run
from ogy.effective.assignments import effective_answers
from ogy.entries.forks import fork_seen
from ogy.entries.model import Value, record_data
from ogy.review.review_cards import review_cards
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write.answers import answer_batch
from ogy.write.writer import save_batch

TERMS = ("term/animal", "term/visitor")
CARDS = {
    "says": ("term/animal", {"says": "A living one."}),
    "says-too": ("term/animal", {"says": "A creature."}),
    "says-same": ("term/animal", {"says": "Animal."}),
    "avoid": ("term/animal", {"avoid": ["beast"]}),
    "size": ("term/animal", {"facts": {"size": {"says": "Size."}}}),
    "guest": ("term/visitor", {"says": "A guest."}),
}


def base(repo):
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
    commit(repo, "base")
    return root


def fields(value, path=()):
    """The oracle's own notion of a field: walk mappings, take a list or a scalar whole."""
    if isinstance(value, dict):
        for key, child in value.items():
            yield from fields(child, (*path, key))
    else:
        yield path, repr(value)


def state(root):
    return {(address, path): value for address, entry in load(root).entries.items() for path, value in fields(record_data(entry))}


def random_write(rng, root):
    """One answer or field edit; a write ogy refuses (a protected field, say) changes nothing."""
    if rng.random() < 0.5:
        card, option = rng.choice(list(CARDS)), rng.choice(["apply", "apply", "omit"])
        shown = review_cards(load(root), [f"decision/{card}"]).fingerprint
        choice: Value = [{"decision": f"decision/{card}", "option": option}]
        saved = answer_batch(root, choice, shown, said="This one.", by="owner").can_save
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
    touched, cards, log, held, edited = set(), set(), [], set(), set()
    for _ in range(rng.randint(1, 3)):
        before = state(root)
        what, card, holds = random_write(rng, root)
        held |= holds
        after = state(root)
        changed = {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
        touched |= changed
        edited |= changed if what.startswith("edit") else set()
        cards |= {card} - {None}
        log.append(what)
    commit_any(repo, name)
    return touched, cards, log, state(root), {a.id for a in effective_answers(load(root))}, held, edited


def commit_any(repo, name):
    if run_git(repo, "status", "--porcelain", ambient=os.environ).strip():
        commit(repo, name)


def overlap(left, right) -> bool:
    return any(a == b and (p == q[: len(p)] or q == p[: len(q)]) for a, p in left for b, q in right)


@pytest.mark.parametrize("seed", range(int(os.environ.get("OGY_MERGE_SEEDS", "60"))))
def test_two_random_branches_never_lose_a_change_silently(tmp_path, seed, capsys):
    rng = random.Random(seed)  # noqa: S311 - a reproducible story, not a secret
    root = base(tmp_path)
    alice = side(tmp_path, "alice", rng)
    bob = side(tmp_path, "bob", rng)
    story = f"seed {seed}: alice {alice[2]} bob {bob[2]}"
    run_git(tmp_path, "checkout", "-q", "alice", ambient=os.environ)
    try:
        run_git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", "bob", ambient=os.environ)
    except Exception:  # noqa: BLE001 - a Git text conflict is one of the three allowed ends
        assert run_git(tmp_path, "diff", "--name-only", "--diff-filter=U", ambient=os.environ).strip(), story
        # The owner takes one side's files; what ogy lets him settle then loses nothing unasked.
        run_git(tmp_path, "checkout", "-q", "--ours", "--", "entries", ambient=os.environ)
        commit_any(tmp_path, "ours")
        picked = load(root)
        if not picked.errors and picked.forks:
            every_accepted_resolve_loses_nothing_unasked(tmp_path, (alice, bob), story, capsys)
        return
    snapshot = load(root)
    assert not snapshot.errors, f"{story}: unloadable: {snapshot.errors}"
    code = run(["check", str(root)])
    output = capsys.readouterr().out
    if snapshot.forks:
        assert code == 1 and "history fork for" in output, f"{story}: {code}"
        every_accepted_resolve_loses_nothing_unasked(tmp_path, (alice, bob), story, capsys)
        return
    assert code == 0, f"{story}: {output}"
    assert "incompatible effective prescriptions" not in output, f"{story}: two answers apart and no fork: {output}"
    for one, other in ((alice, bob), (bob, alice)):
        assert not overlap(one[0], other[0] | other[5]), f"{story}: a field changed on one side, written on both, without a fork"
    assert not alice[1] & bob[1], f"{story}: one card answered on both sides without a fork"
    now = state(root)
    for touched, _, _, theirs, *_ in (alice, bob):
        assert {key: now.get(key) for key in touched} == {key: theirs.get(key) for key in touched}, f"{story}: a change is lost"
    assert (alice[4] | bob[4]) <= {a.id for a in effective_answers(snapshot)} | superseded(snapshot), f"{story}: an answer is lost"
    baseline = read_baseline(root)
    fresh = inspected(baseline.snapshot, "term/animal", "patch", {"facts": {"later": {"says": "Later."}}})
    result = save_batch(root, baseline, fresh)
    assert result.can_save, f"{story}: the next write is refused: {result.findings}"
    random_write(rng, root)
    after = load(root)
    assert not after.errors and not after.forks, f"{story}: the next write: {after.errors} {after.forks}"


def every_accepted_resolve_loses_nothing_unasked(repo, sides, story, capsys):
    """Try every event of every fork: an accepted resolve keeps each edited field, unless the other side disputed it, and names
    each answer it set aside."""
    forked = load(repo / "entries")
    for number, (target, key) in enumerate((target, key) for target, keys in forked.forks.items() for key in keys):
        copy = repo.parent / f"{repo.name}-{number}"
        copytree(repo, copy)
        root = copy / "entries"
        seen = fork_seen(target, forked.forks[target])
        args = ["resolve", str(root), target, "--keep", key, "--seen", seen, "--said", "Keep it.", "--by", "owner"]
        if run(args) != 0:
            capsys.readouterr()
            continue
        output = capsys.readouterr().out
        after = load(root)
        assert not after.errors, f"{story}: resolved {key} into errors: {after.errors}"
        event = next(e for k, e in after.history.events.items() if k not in forked.history.events)
        settled = set(event.child("resolve").strings("targets"))
        now = state(root)
        for one, other in (sides, sides[::-1]):
            for field in {item for item in one[6] if item[0] in settled}:
                kept = now.get(field) == one[3].get(field)
                assert kept or overlap({field}, other[0] | other[5]), f"{story}: keep {key} dropped {field} unasked\n{output}"
        for name in after.history.set_aside - forked.history.set_aside:
            gone = after.history.events[name]
            if gone.text("operation") == "answer":
                assert gone.child("choice").text("decision") in output, f"{story}: an answer set aside is not named"


def superseded(snapshot) -> set[str]:
    return {edge.text("event") for event in snapshot.history.events.values() for edge in event.records("supersedes")}


def merge_taking_ours(repo, other):
    """Git's merge, with this side's files where its line merge stops."""
    try:
        run_git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "--no-edit", "-q", other, ambient=os.environ)
    except Exception:  # noqa: BLE001 - a Git text conflict
        run_git(repo, "checkout", "-q", "--ours", "--", "entries", ambient=os.environ)
        commit_any(repo, "ours")


def settle(root, target, key, capsys) -> str | None:
    """The output of an accepted resolve, or None when it is refused."""
    seen = fork_seen(target, load(root).forks[target])
    code = run(["resolve", str(root), target, "--keep", key, "--seen", seen, "--said", "Keep it.", "--by", "owner"])
    output = capsys.readouterr().out
    return output if code == 0 else None


def names_every_change(repo, before_answers, story, capsys):
    """Try every event of every fork: what an accepted resolve changes in the entries, and each answer it unseats, is printed."""
    forked = load(repo / "entries")
    was = state(repo / "entries")
    for number, (target, key) in enumerate((target, key) for target, keys in forked.forks.items() for key in keys):
        copy = repo.parent / f"{repo.name}-again-{number}"
        copytree(repo, copy)
        root = copy / "entries"
        output = settle(root, target, key, capsys)
        if output is None:
            continue
        after = load(root)
        assert not after.errors, f"{story}: resolved {key} into errors: {after.errors}"
        now = state(root)
        for address, path in {field for field in was.keys() | now.keys() if was.get(field) != now.get(field)}:
            assert f"{address} {'.'.join(path)}:" in output, f"{story}: keep {key} changed {address} {path} unnamed\n{output}"
        settled = set().union(
            *(set(event.child("resolve").strings("targets")) for k, event in after.history.events.items() if k not in forked.history.events)
        )
        standing = {answer.id for answer in effective_answers(after)}
        for name, decision in before_answers:
            if name not in standing and decision in settled:
                assert decision in output, f"{story}: keep {key} unseated an answer to {decision} unnamed\n{output}"


def answers_in_force(root) -> set[tuple[str, str]]:
    return {(answer.id, answer.decision) for answer in effective_answers(load(root))}


# The pinned stories reach a second settlement, and a resolve whose file change no set-aside event accounts for.
SETTLEMENT_SEEDS = (*range(12), 17, 19, 24, 52, 118)


@pytest.mark.parametrize(
    "seed", range(int(os.environ["OGY_SETTLEMENT_SEEDS"])) if "OGY_SETTLEMENT_SEEDS" in os.environ else SETTLEMENT_SEEDS
)
def test_rival_settlements_and_a_third_branch_lose_nothing_unnamed(tmp_path, seed, capsys):
    rng = random.Random(seed)  # noqa: S311 - a reproducible story, not a secret
    repo = tmp_path / "repo"
    repo.mkdir()
    root = base(repo)
    story = f"seed {seed}: alice {side(repo, 'alice', rng)[2]} bob {side(repo, 'bob', rng)[2]} carol {side(repo, 'carol', rng)[2]}"
    run_git(repo, "checkout", "-q", "alice", ambient=os.environ)
    merge_taking_ours(repo, "bob")
    merged = load(root)
    if merged.errors:
        return
    keys = [(target, key) for target, found in merged.forks.items() for key in found]
    rng.shuffle(keys)
    run_git(repo, "branch", "-q", "unsettled", ambient=os.environ)
    settled = []
    for name in ("one", "two"):
        run_git(repo, "checkout", "-q", "-B", name, "unsettled", ambient=os.environ)
        while keys:
            target, key = keys.pop()
            if settle(root, target, key, capsys) is not None:
                commit_any(repo, name)
                settled.append(name)
                break
    before = set()
    for name in settled:
        run_git(repo, "checkout", "-q", name, ambient=os.environ)
        before |= answers_in_force(root)
    run_git(repo, "checkout", "-q", settled[0] if settled else "unsettled", ambient=os.environ)
    for other in (*settled[1:], "carol"):
        merge_taking_ours(repo, other)
    joined = load(root)
    if not joined.errors and joined.forks:
        names_every_change(repo, before, story, capsys)
