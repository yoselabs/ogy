"""Two random branches of answers and field edits, merged by Git: both changes stand, a fork is named, or Git stops the merge."""

from __future__ import annotations

import os
import random

import pytest
from git_porcelain import run_git
from tests.conftest import commit, init_repo
from tests.events.test_v3_base_evidence import create
from tests.write.test_v3_mutations import inspected

from ogy.adapters.cli import run
from ogy.effective.assignments import effective_answers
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
    touched, cards, log, held = set(), set(), [], set()
    for _ in range(rng.randint(1, 3)):
        before = state(root)
        what, card, holds = random_write(rng, root)
        held |= holds
        after = state(root)
        touched |= {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
        cards |= {card} - {None}
        log.append(what)
    commit_any(repo, name)
    return touched, cards, log, state(root), {a.id for a in effective_answers(load(root))}, held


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
        return
    snapshot = load(root)
    assert not snapshot.errors, f"{story}: unloadable: {snapshot.errors}"
    code = run(["check", str(root)])
    output = capsys.readouterr().out
    if snapshot.forks:
        assert code == 1 and "history fork for" in output, f"{story}: {code}"
        return
    assert code == 0, f"{story}: {output}"
    assert "incompatible effective prescriptions" not in output, f"{story}: two answers apart and no fork: {output}"
    for one, other in ((alice, bob), (bob, alice)):
        assert not overlap(one[0], other[0] | other[5]), f"{story}: a field changed on one side, written on both, without a fork"
    assert not alice[1] & bob[1], f"{story}: one card answered on both sides without a fork"
    now = state(root)
    for touched, _, _, theirs, _, _ in (alice, bob):
        assert {key: now.get(key) for key in touched} == {key: theirs.get(key) for key in touched}, f"{story}: a change is lost"
    assert (alice[4] | bob[4]) <= {a.id for a in effective_answers(snapshot)} | superseded(snapshot), f"{story}: an answer is lost"
    baseline = read_baseline(root)
    fresh = inspected(baseline.snapshot, "term/animal", "patch", {"facts": {"later": {"says": "Later."}}})
    result = save_batch(root, baseline, fresh)
    assert result.can_save, f"{story}: the next write is refused: {result.findings}"
    random_write(rng, root)
    after = load(root)
    assert not after.errors and not after.forks, f"{story}: the next write: {after.errors} {after.forks}"


def superseded(snapshot) -> set[str]:
    return {edge.text("event") for event in snapshot.history.events.values() for edge in event.records("supersedes")}
