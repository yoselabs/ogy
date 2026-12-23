"""A `src` must resolve to a file and symbol (C1c); an answered behaviour claim must name a proof (C7c)."""

from typing import TYPE_CHECKING, cast

import pytest

from ogy.check.checks import check
from ogy.check.src_inspection import markdown_anchors, python_symbols
from ogy.entries.model import EffectiveAnswer, Record
from ogy.entries.rules import Rule
from ogy.storage.snapshot import Snapshot, load
from ogy.storage.storage import read_baseline
from ogy.write.writer import save_batch

if TYPE_CHECKING:
    from ogy.entries.values import Value

PY = """\
import os

LIMIT = 3
other: int = 4
type Alias = int


def top():
    def inner():
        pass


class Shop:
    size = 1

    def sell(self):
        pass
"""
MD = "# Title\n\n## Part one\n\n```\n# not a heading\n```\n\n## Part one\n\nSetext\n---\n"


@pytest.fixture
def tree(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "shop.py").write_text(PY)
    (tmp_path / "notes.md").write_text(MD)
    (tmp_path / "data.toml").write_text("a = 1\n")
    return tmp_path


def lives(tree, *locations, **extra):
    snapshot = Snapshot(repository=tree)
    snapshot.add(Record({"kind": "actor", "id": "clerk", "area": "shop", "src": [{"location": loc} for loc in locations], **extra}))
    return snapshot


def flagged(snapshot, rule):
    return sorted(f.text.split(":")[0] for f in check(snapshot) if f.variant == rule)


@pytest.mark.parametrize(
    "location",
    ["src/shop.py", "src/shop.py#LIMIT", "src/shop.py#other", "src/shop.py#Alias", "src/shop.py#top", "src/shop.py#top.inner",
     "src/shop.py#Shop", "src/shop.py#Shop.sell", "src/shop.py#sell", "notes.md#title", "notes.md#part-one-1", "data.toml"],
)  # fmt: skip
def test_resolving_location_is_silent(tree, location):
    assert flagged(lives(tree, location), Rule.SOURCE_LOCATION) == []


@pytest.mark.parametrize(
    ("location", "reason"),
    [
        ("src/gone.py#top", "no file"),
        ("src/shop.py#missing", "no symbol"),
        ("src/shop.py#Shop.nope", "no symbol"),
        ("notes.md#not-a-heading", "no symbol"),
        ("notes.md#setext", "no symbol"),
        ("../outside.py", "leaves the repository"),
        ("/etc/passwd", "leaves the repository"),
    ],
)
def test_dead_location_is_a_hole_of_the_c1_family(tree, location, reason):
    findings = [f for f in check(lives(tree, location)) if f.variant == Rule.SOURCE_LOCATION]
    assert [f.subject for f in findings] == ["actor/clerk"]
    assert reason in findings[0].text
    assert findings[0].check == "C1"
    assert not findings[0].hint


def test_unsupported_file_type_is_noted_never_failed(tree):
    findings = check(lives(tree, "data.toml#a"))
    assert [f.variant for f in findings if f.check == "C1c"] == [Rule.SOURCE_NOT_INSPECTABLE]
    assert all(f.hint for f in findings if f.check == "C1c")
    assert not [f for f in findings if f.variant == Rule.SOURCE_LOCATION]


def test_no_repository_means_no_inspection():
    snapshot = Snapshot()
    snapshot.add(Record({"kind": "actor", "id": "clerk", "area": "shop", "src": [{"location": "src/gone.py#x"}]}))
    assert flagged(snapshot, Rule.SOURCE_LOCATION) == []


def test_symbols_and_anchors_readers():
    assert {"top", "top.inner", "Shop.sell", "LIMIT", "Alias"} <= (python_symbols(PY) or set())
    assert python_symbols("def (") is None
    assert markdown_anchors(MD) == {"title", "part-one", "part-one-1"}


def claim(tree, label, *, src=(), answered=True, verify=False):
    snapshot = Snapshot(repository=tree)
    options = [{"id": "do", "label": label}, {"id": "not-now", "label": "Not now: check later"}]
    fields = {"kind": "decision", "id": "rule", "area": "shop", "because": [], "options": options}
    if src:
        fields["src"] = [{"location": loc} for loc in src]
    if verify:
        fields["verify"] = [{"runner": "pytest"}]
    snapshot.add(Record(cast("dict[str, Value]", fields)))
    if answered:
        snapshot.answers = (EffectiveAnswer("a1", "decision/rule", Record(cast("dict[str, Value]", options[0]))),)
    return snapshot


def unbuilt(snapshot):
    return [f.subject for f in check(snapshot) if f.variant == Rule.UNPROVEN_CLAIM]


@pytest.mark.parametrize(
    ("label", "kwargs", "expected"),
    [
        pytest.param("put refuses a stale chose", {}, ["decision/rule"], id="refuses-no-proof"),
        pytest.param("ogy computes the count", {}, ["decision/rule"], id="computes-no-proof"),
        pytest.param("a view prints the list", {}, ["decision/rule"], id="prints-no-proof"),
        pytest.param("put refuses (`src/shop.py#Shop.sell`)", {}, [], id="named-src-resolves"),
        pytest.param("put refuses (`src/shop.py#Gone`)", {}, ["decision/rule"], id="named-src-dead"),
        pytest.param("put refuses (`tests/test_gone.py`)", {}, ["decision/rule"], id="named-test-missing"),
        pytest.param("put refuses (`src/shop.py`)", {}, [], id="named-file"),
        pytest.param("put refuses", {"src": ["src/shop.py#top"]}, [], id="decision-src-resolves"),
        pytest.param("put refuses", {"src": ["src/shop.py#nope"]}, ["decision/rule"], id="decision-src-dead"),
        pytest.param("put refuses", {"verify": True}, [], id="verify-contract"),
        pytest.param("keep the old wording", {}, [], id="no-behaviour-claim"),
        pytest.param("put refuses a stale chose", {"answered": False}, [], id="not-answered"),
    ],
)
def test_behaviour_claim_names_its_proof(tree, label, kwargs, expected):
    assert unbuilt(claim(tree, label, **kwargs)) == expected


def test_unbuilt_is_a_hint_not_a_blocker(tree):
    finding = next(f for f in check(claim(tree, "put refuses")) if f.variant == Rule.UNPROVEN_CLAIM)
    assert finding.hint


def test_a_write_saves_while_a_dead_src_stands(tree):
    """The staged reload sits outside the work tree: it must read the candidate's sources, or every write is refused (R1)."""
    (tree / ".git").mkdir()
    root = tree / "kb"
    seeded: Value = {
        "members": [{"address": "actor/clerk", "create": {"area": "shop", "src": [{"location": "src/shop.py#top"}], "nature": "human"}}],
        "inspection": {"absent": ["actor/clerk"]},
    }
    first = save_batch(root, read_baseline(root, bootstrap=True), seeded)
    assert first.can_save, [(f.variant, f.text) for f in first.findings]
    (tree / "src" / "shop.py").unlink()  # the code moved on: the citation is dead now
    more: Value = {
        "members": [{"address": "actor/cook", "create": {"area": "shop", "nature": "human"}}],
        "inspection": {"absent": ["actor/cook"]},
    }
    result = save_batch(root, read_baseline(root), more)
    assert result.can_save
    assert load(root).entries["actor/cook"]
