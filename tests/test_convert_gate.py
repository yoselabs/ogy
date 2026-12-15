"""The converter reads only a base that v1's own check accepts (C18): invalid input exits 3 and builds nothing; valid input that no
mapper can hold is listed, never dropped."""

import copy
import os
import re
from collections.abc import Callable
from pathlib import Path
from shutil import copytree
from typing import cast

import any_yaml
import pytest
from tests.convert_inventory import Accounts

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


def git_repo(tmp_path: Path, name: str = "tl") -> Path:
    """The fixture as a Git repository on `main` with its land branch, then a branch `work` where the change under test is made."""
    from tests.conftest import commit, init_repo, run_git  # noqa: PLC0415

    root = copytree(FIXTURE_REPO, tmp_path / name)
    (root / "ogy.yml").write_text("land: main\nevidence:\n  code: [.py]\nproof: [.py]\n")
    init_repo(root)
    commit(root, "base")
    run_git(root, "checkout", "-q", "-b", "work", ambient=os.environ)
    return root


def refused(root: Path, capsys: pytest.CaptureFixture[str], word: str) -> None:
    assert main([str(root / "docs/kb")]) == 3
    assert word in capsys.readouterr().err


def test_the_gate_is_the_cli_check_a_repository_named_like_an_area(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    refused(git_repo(tmp_path, "lending"), capsys, "product-area")


def test_the_gate_reads_the_configured_ontology(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = git_repo(tmp_path)
    shipped = Path(__file__).parent.parent / "src" / "ogy" / "ontologies" / "software"
    toy = copytree(shipped, root / "onto" / "toy")
    for path in [toy / "ontology.yml", *(toy / "kinds").glob("*.yml")]:  # the layer `software` is called `engineering` there
        text = path.read_text()
        path.write_text(re.sub(r"^(layers: \[.*)software", r"\1engineering", text, flags=re.MULTILINE))
    (root / "ogy.yml").write_text("land: main\nontology: onto/toy\nevidence:\n  code: [.py]\nproof: [.py]\n")
    refused(root, capsys, "bad-path")


def test_the_gate_compares_with_the_merge_base_for_an_unrecorded_removal(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from tests.conftest import commit  # noqa: PLC0415

    root = git_repo(tmp_path)
    (root / "docs/kb/product/lending/rule/fees-round-up.yml").unlink()
    commit(root, "drop a rule with no ledger item")
    refused(root, capsys, "removed-unrecorded")


def test_the_gate_compares_with_the_merge_base_for_an_edited_removal(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from tests.conftest import commit  # noqa: PLC0415

    root = git_repo(tmp_path)
    edit(root, f"{P}/removed.yml", lambda d: first(d).__setitem__("why", "Rewritten after the fact."))
    commit(root, "edit a removal")
    refused(root, capsys, "edited-append-only")


def pet_state(key: str) -> dict[str, object]:
    return {"address": f"{P}/entity/loan", "key": key, "position": 0}


@pytest.mark.parametrize(
    ("ident", "kind", "parent"),
    [
        (f"{P}/area/other", "area", None),
        ("software/lending/actor/gone", "actor", None),
        (f"{P}/dependency/dep", "dependency", None),
        (f"{P}/term/tool/state/gone", "state", {"address": f"{P}/term/tool", "key": "states", "position": 0}),
        (f"{P}/rule/tax/option/gone", "option", {"address": f"{P}/rule/tax", "key": "options", "position": 0}),
        (f"{P}/entity/loan/state/gone", "state", pet_state("attributes")),
        (f"{P}/entity/loan/state/gone", "state", None),
        ("product/lending/entity/loan", "entity", pet_state("states")),
    ],
)
def test_a_removed_address_the_v3_layout_cannot_own_is_listed_never_an_event(
    tmp_path: Path, ident: str, kind: str, parent: dict[str, object] | None
) -> None:
    root = repo(tmp_path)
    ledger(root, ident, kind, parent)
    conversion = real(root)
    rows = [row for row in conversion.identity_map if row.v1 == ident]
    assert rows and all(row.status in {"lost", "refused"} for row in rows)
    assert not [event for event in conversion.events.values() if ident.rsplit("/", 1)[-1] in str(event["before"])]


def kept_words(conversion: Conversion) -> set[str]:
    found: set[str] = set()

    def walk(value: object) -> None:
        if isinstance(value, str):
            found.add(value)
        elif isinstance(value, dict):
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(conversion.content)
    return found


def envelope_unaccounted(conversion: Conversion, ident: str, words: dict[str, str]) -> list[str]:
    """Each envelope string neither kept in the content nor named by a loss row of its own."""
    names = {loss.name for loss in conversion.losses if loss.v1 == ident}
    return [name for name, text in words.items() if text not in kept_words(conversion) and name not in names]


WORDS = {"title": "A distinct title", "said": "A distinct said"}


@pytest.mark.parametrize(
    ("ident", "kind", "snapshot", "parent"),
    [
        (f"{P}/rule/gone", "rule", {"src": ["code:src/library/loans.py#late_fee"]}, None),  # no sentence at all
        (
            "software/lending/decision/mailer/option/gone",
            "option",
            {"label": "An old option"},  # its sentence field is `label`
            {"address": "software/lending/decision/mailer", "key": "options", "position": 0},
        ),
        (
            f"{P}/entity/tool/attribute/gone",
            "attribute",
            {"type": "text"},  # only a type
            {"address": f"{P}/entity/tool", "key": "attributes", "position": 0},
        ),
    ],
)
def test_every_envelope_string_is_kept_or_listed(
    tmp_path: Path, ident: str, kind: str, snapshot: dict[str, object], parent: dict[str, object] | None
) -> None:
    root = repo(tmp_path)
    ledger(root, ident, kind, parent)
    edit(root, "/".join([*ident.split("/")[:2], "removed.yml"]), lambda d: first(d).update({**WORDS, "snapshot": snapshot}))
    conversion = real(root)
    assert envelope_unaccounted(conversion, ident, WORDS) == []


def test_a_snapshot_listed_whole_is_shown_whole(tmp_path: Path) -> None:
    root = repo(tmp_path)
    long = "word " * 80
    edit(root, f"{P}/removed.yml", lambda d: first(d)["snapshot"].update(says=long.strip(), zzz=long.strip()))  # type: ignore[index]
    ident = str(first(any_yaml.load((root / "docs/kb" / P / "removed.yml").read_text()))["id"])
    row = next(loss for loss in real(root).losses if loss.v1 == ident and loss.name == "snapshot")
    assert row.detail.count("word") >= 160


@pytest.mark.parametrize("position", [0, 1, 7])
def test_a_removed_attribute_whose_slot_is_not_restored_lists_the_position(tmp_path: Path, position: int) -> None:
    root = repo(tmp_path)
    ident = f"{P}/entity/tool/attribute/gone"
    ledger(root, ident, "attribute", {"address": f"{P}/entity/tool", "key": "attributes", "position": position})
    edit(root, f"{P}/removed.yml", lambda d: first(d).update(snapshot={"says": "Gone thing.", "type": "text"}))
    rows = [loss for loss in real(root).losses if loss.v1 == ident and loss.name == "parent.position"]
    assert [row.detail for row in rows] == [f"position {position}"]


@pytest.mark.parametrize("ident", ["rule/Bad", "rule/bad_id", "rule/bad--id", "entity/tool/attribute/BAD"])
def test_a_removed_address_with_a_name_v1_rejects_is_listed_never_an_event(tmp_path: Path, ident: str) -> None:
    root = repo(tmp_path)
    kind = ident.split("/")[-2] if ident.count("/") > 1 else "rule"
    parent: dict[str, object] | None = {"address": f"{P}/entity/tool", "key": "attributes", "position": 0} if kind == "attribute" else None
    ledger(root, f"{P}/{ident}", kind, parent)
    conversion = real(root)
    assert not [e for e in conversion.events.values() if ident.rsplit("/", 1)[-1] in str(e["before"])]
    assert {row.status for row in conversion.identity_map if row.v1 == f"{P}/{ident}"} <= {"lost", "refused"}


@pytest.mark.parametrize(
    ("ident", "kind", "snapshot"),
    [
        (f"{P}/workflow/gone", "workflow", {"label": "Gone", "timeout": []}),
        ("software/lending/decision/gone", "decision", {"says": "Gone?", "proposal": []}),
        (f"{P}/workflow/gone", "workflow", {"label": "Gone", "steps": []}),
        (f"{P}/entity/gone", "entity", {"says": "Gone", "attributes": []}),
    ],
)
def test_an_empty_container_of_the_wrong_shape_lists_the_snapshot_whole(
    tmp_path: Path, ident: str, kind: str, snapshot: dict[str, object]
) -> None:
    root = repo(tmp_path)
    ledger(root, ident, kind, None)
    edit(root, "/".join([*ident.split("/")[:2], "removed.yml"]), lambda d: first(d).update(snapshot=snapshot))
    conversion = real(root)
    assert any(loss.v1 == ident and loss.name == "snapshot" for loss in conversion.losses)


@pytest.mark.parametrize(
    ("ident", "kind", "snapshot"),
    [
        (f"{P}/workflow/gone", "workflow", {"label": "Gone", "timeout": None}),
        ("software/lending/decision/gone", "decision", {"says": "Gone?", "proposal": None}),
        ("software/lending/decision/gone", "decision", {"says": "Gone?", "options": None}),
    ],
)
def test_an_explicit_null_part_lists_the_snapshot_whole(tmp_path: Path, ident: str, kind: str, snapshot: dict[str, object]) -> None:
    root = repo(tmp_path)
    ledger(root, ident, kind, None)
    edit(root, "/".join([*ident.split("/")[:2], "removed.yml"]), lambda d: first(d).update(snapshot=snapshot))
    conversion = real(root)
    assert any(loss.v1 == ident and loss.name == "snapshot" for loss in conversion.losses)


def test_the_inventory_names_the_one_removal_whose_history_was_deleted(tmp_path: Path) -> None:
    """Two removed attributes of one term: deleting the history of the first leaves the second's, and only the first is a gap."""
    root = repo(tmp_path)
    ledger(root, f"{P}/entity/tool/attribute/first", "attribute", {"address": f"{P}/entity/tool", "key": "attributes", "position": 0})
    path = root / "docs/kb" / P / "removed.yml"
    data = cast("dict[str, list[dict[str, object]]]", any_yaml.load(path.read_text()))
    second = copy.deepcopy(data["items"][0])
    second.update(id=f"{P}/entity/tool/attribute/second", at="2026-11-19T22:13:11+00:00")
    data["items"].append(second)
    any_yaml.replace(path, data)
    conversion = real(root)
    accounts = Accounts(conversion, root)
    assert accounts.gaps() == set()
    holding = {p: c for p, c in conversion.content.items() if "first" in (c.get("facts") or {})}  # type: ignore[attr-defined]
    victim = min(holding, key=lambda p: len(holding[p]["facts"]))  # type: ignore[arg-type]
    for key in [k for k, e in conversion.events.items() if victim in e["before"].values()]:  # type: ignore[union-attr]
        del conversion.events[key]
    del conversion.content[victim]
    gaps = Accounts(conversion, root).gaps()
    assert gaps and gaps <= {f"{P}/entity/tool/attribute/first", f"{P}/entity/tool/attribute/second"}, gaps
