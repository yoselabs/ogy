"""Changes about a whole entry, one per branch: every pair a clean Git merge can bring together."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from tests.events.settling import answer, write
from tests.events.test_v3_base_evidence import create
from tests.write.test_v3_mutations import inspected

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Value, record_data
from ogy.review.review_cards import review_cards
from ogy.storage.snapshot import load
from ogy.storage.storage import read_baseline
from ogy.write.answers import answer_batch
from ogy.write.writer import save_batch

# An option "a" sets nothing, "b" sets nothing, "c" sets this.
SETS: dict[str, dict] = {
    "mk": {
        "term/cap": {"area": "shop", "says": "Most holds.", "because": ["decision/mk"]},
    },
    "rm": {"term/noise": None},
    # Sets the questions "word" and "mk" too: a move of an entry without a history leaves no record (every-entry-keeps-history).
    "keep": {
        "term/noise": {"says": "Noise."},
        "term/rate": {"says": "Rate."},
        "decision/word": {"says": "Question word?"},
        "decision/mk": {"says": "Question mk?"},
    },
    "word": {},
}


def base(root) -> None:
    create(root, {"area/shop": {"area": "shop", "says": "Shop."}, "area/back": {"area": "back", "says": "Back."}})
    create(root, {"pain/lost": {"area": "shop", "says": "Lost.", "wanted": "Found."}})
    plain = {"area": "shop", "says": "Plain.", "because": ["pain/lost"]}
    create(root, {"term/noise": plain, "term/rate": plain})
    create(
        root,
        {
            f"decision/{name}": {
                "area": "shop",
                "says": f"Question {name}?",
                "because": ["pain/lost"],
                "options": [{"id": "a"}, {"id": "b"}, {"id": "c", **({"sets": sets} if sets else {})}],
            }
            for name, sets in SETS.items()
        },
    )
    answer(root, "keep", "c")


def member(root, address: str, operation: str, fields: dict) -> None:
    baseline = read_baseline(root)
    result = save_batch(root, baseline, inspected(baseline.snapshot, address, operation, fields))
    assert result.can_save, result.findings


def withdraw(address, set_by=None):
    def run(root) -> None:
        reason = {"reason": f"{address} is not needed."}
        if set_by is None:
            member(root, address, "withdraw", reason)
            return
        baseline = read_baseline(root)
        members: Value = [{"address": address, "withdraw": {**reason, "set_by": set_by}}]
        targets: Value = [
            {"address": name, "seen": fingerprint(record_data(baseline.snapshot.entries[name]))}
            for name in (address, set_by)
            if name in baseline.snapshot.entries
        ]
        result = save_batch(root, baseline, {"members": members, "inspection": {"targets": targets}})
        assert result.can_save, result.findings

    return run


def asked_anew(address, name, says="Born apart."):
    """A question born on this branch whose answer creates `address`."""

    def run(root) -> None:
        sets = {address: {"area": "shop", "says": says, "because": ["pain/lost"]}}
        options = [{"id": "a"}, {"id": "c", "sets": sets}]
        create(root, {f"decision/{name}": {"area": "shop", "says": "Born?", "because": ["pain/lost"], "options": options}})
        answer(root, name, "c")

    return run


def move(address):
    return lambda root: member(root, address, "move", {"area": "back"})


def rename(address, new):
    return lambda root: member(root, address, "move", {"id": new})


def patch(address, fields):
    return lambda root: write(root, address, fields)


def flips(decision, *options):
    def run(root) -> None:
        for option in options:
            answer(root, decision, option)

    return run


def postpone(decision, option="c"):
    def run(root) -> None:
        address = f"decision/{decision}"
        until = (datetime.now(UTC) + timedelta(days=1)).date().isoformat()
        choice: Value = [{"decision": address, "option": option, "until": until}]
        shown = review_cards(load(root), [address]).fingerprint
        result = answer_batch(root, choice, shown, said="Later.", by="owner")
        assert result.can_save, result.findings

    return run


# (name, what every branch starts after, the operations either side may make)
GROUPS = [
    (
        "absent",
        [],
        {"answer c": flips("mk", "c"), "c,a": flips("mk", "c", "a")},
    ),
    # Two questions born apart, each creating one id: no branch may ask about an id another of its questions creates.
    (
        "apart",
        [],
        {
            "born": asked_anew("term/fresh", "born"),
            "twin": asked_anew("term/fresh", "twin"),
            "other words": asked_anew("term/fresh", "other", "Born otherwise."),
        },
    ),
    (
        "created",
        [flips("mk", "c")],
        {
            "withdraw": withdraw("term/cap", "decision/mk"),
            "move": move("term/cap"),
            "rename": rename("term/cap", "limit"),
            "patch": patch("term/cap", {"avoid": ["roof"]}),
            "flip a": flips("mk", "a"),
            "flip a,c": flips("mk", "a", "c"),
        },
    ),
    (
        "removable",
        [flips("keep", "a")],
        {
            "answer removes": flips("rm", "c"),
            "removes, back": flips("rm", "c", "a"),
            "withdraw": withdraw("term/noise", "decision/keep"),
            "move": move("term/noise"),
            "rename": rename("term/noise", "din"),
            "patch": patch("term/noise", {"avoid": ["roar"]}),
        },
    ),
    (
        "decision",
        [flips("keep", "a")],
        {
            "withdraw": withdraw("decision/word", "decision/keep"),
            "move": move("decision/word"),
            "rename": rename("decision/word", "term"),
            "patch": patch("decision/word", {"says": "Which, then?"}),
            "answer": flips("word", "a"),
            "answer other": flips("word", "b"),
            "postpone": postpone("word"),
        },
    ),
    (
        "setter",
        [flips("keep", "a")],
        {
            "withdraw": withdraw("decision/mk", "decision/keep"),
            "move": move("decision/mk"),
            "rename": rename("decision/mk", "cap-question"),
            "answer c": flips("mk", "c"),
            "c,a": flips("mk", "c", "a"),
        },
    ),
]
# Two sides making one of these is no whole-entry pair: the field slices cover them.
FIELDS_ONLY = {
    ("patch", "patch"),
    ("answer", "answer"),
    ("answer", "answer other"),
    ("answer other", "answer other"),
    ("postpone", "postpone"),
    ("patch", "answer"),
    ("patch", "answer other"),
    ("patch", "postpone"),
    ("answer", "postpone"),
    ("answer other", "postpone"),
}


def pairs():
    for group, first, moves in GROUPS:
        names = list(moves)
        for index, left in enumerate(names):
            for right in names[index:]:
                if (left, right) not in FIELDS_ONLY:
                    yield group, first, (left, moves[left]), (right, moves[right])
