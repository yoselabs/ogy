"""The converter reads only a base that v1's own check accepts (C18): invalid input exits 3 and builds nothing; valid input that no
mapper can hold is listed, never dropped."""

import copy
from collections.abc import Callable
from pathlib import Path
from shutil import copytree
from typing import cast

import any_yaml
import pytest

from ogy.convert import convert_kb
from ogy.convert.__main__ import main, target_of, v1_gate
lazy from ogy.convert.model import Conversion

FIXTURE_REPO = Path(__file__).parent / "fixtures" / "tool-library"
OWN_KB = Path(__file__).parent.parent / "docs" / "kb"
P = "product/lending"
Mutation = Callable[[object], object]


def by(data: object, ident: str) -> dict[str, object]:
    return next(item for item in data if item["id"] == ident)  # type: ignore[attr-defined]


def repo(tmp_path: Path) -> Path:
    """The tool-library fixture as a repository of its own, with the evidence suffixes its tests declare."""
    root = copytree(FIXTURE_REPO, tmp_path / "tl")
    (root / "ogy.yml").write_text("evidence:\n  code: [.py]\nproof: [.py]\n")
    return root


def edit(root: Path, rel: str, change: Mutation) -> None:
    path = root / "docs" / "kb" / rel
    data = any_yaml.load(path.read_text())
    change(data)
    any_yaml.replace(path, data)


def real(root: Path) -> Conversion:
    kb = root / "docs" / "kb"
    return convert_kb(kb, v1_gate(target_of(kb).kinds()))


def item_of(root: Path, home: str = P) -> dict[str, object]:
    ledger_file = cast("dict[str, list[dict[str, object]]]", any_yaml.load((root / "docs/kb" / home / "removed.yml").read_text()))
    return copy.deepcopy(ledger_file["items"][0])


def ledger(root: Path, ident: str, kind: str, parent: dict[str, object] | None) -> None:
    item = item_of(root)
    item.update(id=ident, kind=kind, parent=parent, said="Gone thing.", snapshot={"says": "Gone thing."})
    home = "/".join(ident.split("/")[:2])
    (root / "docs/kb" / home).mkdir(parents=True, exist_ok=True)
    any_yaml.replace(root / "docs/kb" / home / "removed.yml", {"format": 1, "items": [item]})


def first(data: object) -> dict[str, object]:
    return data["items"][0]  # type: ignore[index]


def setitem(path: tuple[str, ...], key: str, value: object) -> Mutation:
    def change(data: object) -> None:
        target = data
        for step in path:
            target = target[step]  # type: ignore[index]
        target[key] = value  # type: ignore[index]

    return change


def member(ident: str, key: str, value: object) -> Mutation:
    return lambda data: by(data, ident).__setitem__(key, value)


NOTIFY_OK = ("steps", "send", "cases", "ok")
MUTATIONS: dict[str, tuple[str, Mutation]] = {
    "actor scalar src": (f"{P}/actors.yml", member("member", "src", "code:path.py#Bob")),
    "actor non-string says": (f"{P}/actors.yml", member("member", "says", 5)),
    "decision non-string question": (f"{P}/decision/late-fee.yml", setitem((), "question", 5)),
    "decision scalar src": (f"{P}/decision/late-fee.yml", setitem((), "src", "code:x.py#y")),
    "decision options scalar bodies": (f"{P}/decision/late-fee.yml", setitem((), "options", {"a": "FIRST", "b": "SECOND"})),
    "term non-string word": ("product/shared/glossary.yml", member("member", "word", 7)),
    "term avoid scalar": ("product/shared/glossary.yml", member("loan", "avoid", "dog")),
    "workflow body id differs": (f"{P}/workflow/notify.yml", setitem((), "id", "other")),
    "attribute scalar body": (f"{P}/entity/tool.yml", setitem(("attributes",), "parts", "SCALAR")),
    "state scalar body": (f"{P}/entity/loan.yml", setitem(("states",), "open", "SCALAR")),
    "attributes false": (f"{P}/entity/tool.yml", setitem((), "attributes", False)),  # noqa: FBT003
    "step scalar body": (f"{P}/workflow/notify.yml", setitem(("steps",), "send", "SCALAR")),
    "end scalar body": (f"{P}/workflow/notify.yml", setitem(("ends",), "sent", "SCALAR")),
    "scalar effects": (f"{P}/workflow/notify.yml", setitem(NOTIFY_OK, "effects", "tell")),
    "scalar timeout": (f"{P}/workflow/borrow.yml", setitem(("steps", "ask"), "timeout", "soon")),
    "when false": (f"{P}/workflow/notify.yml", setitem(NOTIFY_OK, "when", False)),  # noqa: FBT003
    "non-numeric case order": (f"{P}/workflow/notify.yml", setitem(NOTIFY_OK, "order", "first")),
    "choice order non-numeric": (f"{P}/workflow/borrow.yml", setitem(("steps", "ask", "choices", "borrow"), "order", "x")),
    "interface invoked_as non-string": (f"{P}/interface/borrow-cli.yml", setitem((), "invoked_as", 5)),
    "goal scalar because": (f"{P}/goals.yml", member("tools-reach-members", "because", 5)),
    "principle why false": ("constitution/principles.yml", member("members-first", "why", False)),  # noqa: FBT003
    "removed hash gggg": (f"{P}/removed.yml", lambda d: first(d).__setitem__("hash", "gggggggggggg")),
    "removed last_seen abc": (f"{P}/removed.yml", lambda d: first(d).__setitem__("last_seen", "abc")),
    "removed ontology empty": (f"{P}/removed.yml", lambda d: first(d).__setitem__("ontology", "")),
    "removed duplicate item": (f"{P}/removed.yml", lambda d: d["items"].append(copy.deepcopy(first(d)))),  # type: ignore[index]
}


def test_the_fixture_passes_the_gate(tmp_path: Path) -> None:
    assert main([str(repo(tmp_path) / "docs/kb")]) == 0


def test_the_own_knowledge_base_passes_the_gate() -> None:
    assert main([str(OWN_KB)]) == 0


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_a_base_v1_rejects_exits_3_and_builds_nothing(tmp_path: Path, name: str, capsys: pytest.CaptureFixture[str]) -> None:
    root = repo(tmp_path)
    rel, change = MUTATIONS[name]
    edit(root, rel, change)
    out = tmp_path / "out"
    assert main([str(root / "docs/kb"), "--out", str(out)]) == 3
    assert not out.exists()
    assert "refused: v1's own check finds" in capsys.readouterr().err


def test_a_principle_keeps_its_because_and_lists_a_resolvable_why(tmp_path: Path) -> None:
    root = repo(tmp_path)
    because, why = ["product/lending/pain/buying-rare-tools"], "product/lending/decision/fee-details"
    edit(root, "constitution/principles.yml", lambda d: by(d, "members-first").update(because=because, why=why))
    conversion = real(root)
    assert conversion.entries["decision/members-first"]["because"] == ["pain/buying-rare-tools"]
    assert any(loss.v1 == "constitution/principle/members-first" and loss.name == "why" for loss in conversion.losses)


def test_a_fallback_case_order_is_a_listed_loss(tmp_path: Path) -> None:
    root = repo(tmp_path)
    edit(root, f"{P}/workflow/notify.yml", setitem(("steps", "send", "cases", "otherwise"), "order", 3))
    names = [loss.name for loss in real(root).losses if loss.v1 == f"{P}/workflow/notify"]
    assert "steps.send.cases.otherwise.order" in names


@pytest.mark.parametrize(
    ("ident", "kind", "parent"),
    [
        ("product/shared/rule/gone", "rule", None),
        ("product/shared/entity/tool/state/gone", "state", {"address": "product/shared/entity/tool", "key": "states", "position": 0}),
    ],
)
def test_a_removal_in_a_home_v1_does_not_allow_makes_no_history(
    tmp_path: Path, ident: str, kind: str, parent: dict[str, object] | None
) -> None:
    root = repo(tmp_path)
    before = len(real(root).events)
    ledger(root, ident, kind, parent)
    conversion = real(root)
    assert len(conversion.events) == before
    assert any(row.v1 == ident and row.status == "lost" for row in conversion.identity_map)


def test_a_removal_whose_words_differ_from_its_snapshot_lists_them(tmp_path: Path) -> None:
    root = repo(tmp_path)
    edit(root, f"{P}/removed.yml", lambda d: first(d).update(title="A TITLE", said="Words not in the snapshot"))
    names = {
        loss.name for loss in real(root).losses if loss.v1 == first(any_yaml.load((root / "docs/kb" / P / "removed.yml").read_text()))["id"]
    }
    assert {"title", "said"} <= names


@pytest.mark.parametrize(("field", "bad"), [("src", "code:x.py#y"), ("zzz", "SENTINEL"), ("says", 5)])
def test_a_snapshot_v1_does_not_accept_is_listed_whole_by_one_loss(tmp_path: Path, field: str, bad: object) -> None:
    root = repo(tmp_path)
    edit(root, f"{P}/removed.yml", lambda d: first(d)["snapshot"].__setitem__(field, bad))  # type: ignore[index]
    ident = str(first(any_yaml.load((root / "docs/kb" / P / "removed.yml").read_text()))["id"])
    conversion = real(root)
    rows = [loss for loss in conversion.losses if loss.v1 == ident and loss.name == "snapshot"]
    assert len(rows) == 1 and str(bad) in rows[0].detail
    assert not conversion.unaccounted()


def test_a_transition_is_not_performed_by_a_workflow_that_failed_to_build(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from tests.test_convert import small  # noqa: PLC0415

    from ogy.convert import run  # noqa: PLC0415

    entity = {
        "says": "A pet.",
        "states": {"young": {"says": "Y."}, "old": {"says": "O."}},
        "transitions": {"age": {"from": ["young"], "to": "old"}},
    }
    cases = {"otherwise": {"then": "done", "effects": [{"do": "move", "on": "product/shop/entity/pet/transition/age"}]}}
    flow = {"says": "Age.", "start": "grow", "steps": {"grow": {"says": "Grow.", "cases": cases}}, "ends": {"done": {"says": "Done."}}}
    files: dict[str, object] = {"product/shop/entity/pet.yml": entity, "product/shop/workflow/aging.yml": flow}
    real_build = run.build

    def build(entry: object, ctx: object, address: str, rules: object) -> object:
        result = real_build(entry, ctx, address, rules)  # type: ignore[arg-type]
        if getattr(entry, "kind", "") == "workflow":
            msg = "late failure"
            raise ValueError(msg)
        return result

    monkeypatch.setattr(run, "build", build)
    conversion = convert_kb(small(tmp_path, files))
    row = next(r for r in conversion.identity_map if r.v1 == "product/shop/entity/pet/transition/age")
    assert "flow/aging" not in conversion.entries and row.status == "lost"
