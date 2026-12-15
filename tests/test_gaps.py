"""The integration gaps: no-evidence (E1, E4), missing-proof (E5), delivery in history (B4), harm on fields, one link finding, `ogy mcp`."""

import asyncio
from collections.abc import Callable, Mapping
lazy from pathlib import Path

import pytest
from process_lock import ProcessLock
from tests.conftest import commit
from tests.v1_fixtures import AGREED, GOOD, SOURCE, Kb, ogy

from ogy import built, cli, ops, removal
from ogy.check import check
from ogy.history import delivery_commit
from ogy.kinds import FieldSpec
from ogy.mcp_server import build
from ogy.model import Problem
from ogy.ontology import Ontology, packaged
from ogy.snapshot import load
from ogy.status import harm

type MakeKb = Callable[[Mapping[str, str | None] | None], Kb]
ACTOR = "- {{id: {}, says: {}, nature: human{}}}\n"
CAPABILITY = "- {{id: {}, says: {}{}}}\n"


def evidence(kb: Kb) -> set[str]:
    return {address for problem, address in kb.findings(evidence=True) if problem is Problem.NO_EVIDENCE}


def test_entry_without_src_or_because_is_no_evidence(kb: MakeKb) -> None:
    assert evidence(kb({})) == set()
    agreed = CAPABILITY.format("borrow", "A member can borrow.", ", agreed: " + AGREED)
    assert evidence(kb({"product/app/capabilities.yml": agreed})) == set()  # a person's yes is evidence
    bare = CAPABILITY.format("borrow", "A member can borrow.", "")
    assert evidence(kb({"product/app/capabilities.yml": bare})) == {"product/app/capability/borrow"}


def test_an_actor_needs_no_evidence(kb: MakeKb) -> None:
    actors = ACTOR.format("member", "A person.", "") + ACTOR.format("owner", "The person who owns the product.", "")
    assert evidence(kb({"product/app/actors.yml": actors})) == set()


def test_because_cites_a_principle_or_a_decision_never_a_source(kb: MakeKb) -> None:
    other = CAPABILITY.format("other", "Someone else can.", ", src: [" + SOURCE + "]")
    chain = CAPABILITY.format("borrow", "A member can borrow.", ", because: [product/app/capability/other]")
    assert (Problem.LINK_KIND, "product/app/capability/borrow") in kb({"product/app/capabilities.yml": other + chain}).findings()
    cited = CAPABILITY.format("borrow", "A member can borrow.", ", because: [product/app/decision/sign-in]")
    assert evidence(kb({"product/app/capabilities.yml": cited})) == set()


def test_no_evidence_names_one_remedy_by_state(kb: MakeKb) -> None:
    """product/inspection/decision/because-as-evidence (ogy-t1jb): one remedy, from the entry's state and what the repository declares."""
    asked = "question: Q?\noptions:\n  a: {label: A}\nproposal: {chose: a, why: Likely.}\n"
    cases = {
        "": "no src: give it a src (code:... or doc:...)",
        ", because: [product/app/decision/q]": (
            "product/app/decision/q is unanswered and does not set this entry: "
            "move this entry from `because` to an option's `sets` of the decision that heard it"
        ),
    }
    for extra, remedy in cases.items():
        files = {"product/app/capabilities.yml": CAPABILITY.format("borrow", "A member can borrow.", extra)}
        base = kb({**files, "product/app/decision/q.yml": asked})
        found = [item.detail for item in check(base.snapshot, base.source) if item.problem is Problem.NO_EVIDENCE]
        assert found == [f"capability needs evidence of its own: {remedy}"], extra
    bare = kb({"product/app/capabilities.yml": CAPABILITY.format("borrow", "A member can borrow.", "")})
    ontology = bare.snapshot.ontology
    schemes = {name: scheme.model_copy(update={"files": ()}) for name, scheme in ontology.declared.evidence.items()}
    loaded = load(bare.source, Ontology(ontology.kinds, ontology.declared.model_copy(update={"evidence": schemes})))
    found = [item.detail for item in check(loaded, bare.source) if item.problem is Problem.NO_EVIDENCE]
    assert found == ["capability needs evidence of its own: no src: put it as an option's `sets` of a decision for the owner"]


def test_a_decision_settling_the_entry_stands_for_its_src(kb: MakeKb) -> None:
    values = "- {id: fee, says: The fee., is: 2, unit: EUR}\n"
    decision = (
        "question: Q?\nsrc: [" + SOURCE + "]\noptions:\n  a: {label: A, sets: {product/app/quantity/fee: {is: 1}}}\n"
        "proposal: {chose: a, why: Likely.}\n"
    )
    assert evidence(kb({"product/app/quantities.yml": values})) == {"product/app/quantity/fee"}
    assert evidence(kb({"product/app/quantities.yml": values, "product/app/decision/q.yml": decision})) == set()


def test_proof_is_path_and_function(kb: MakeKb) -> None:
    def actor(proof: str) -> dict[str, str]:
        return {"product/app/actors.yml": ACTOR.format("member", "A person.", f", src: [{SOURCE}], proof: {proof}")}

    tests = {"tests/test_a.py": "def test_a(): ...\nclass TestA:\n    def test_b(self): ...\n"}  # a proof names a test that exists
    ok = kb({**actor("[tests/test_a.py::test_a, tests/test_a.py::TestA::test_b]"), **tests}).findings()
    assert (Problem.MISSING_PROOF, "product/app/actor/member") not in ok
    for bad in (
        "[test_a]",
        "[tests/test_a.py]",
        "['{test: t, from: x}']",
        "[/etc/x.py::f]",
        "[tests/test_a.py::test_gone]",
        "[tests/none.py::test_a]",
    ):
        assert (Problem.MISSING_PROOF, "product/app/actor/member") in kb(actor(bad)).findings(), bad


def test_harm_may_be_declared_on_a_field(kb: MakeKb) -> None:
    ontology = packaged()
    value = ontology.kinds["quantity"]
    kinds = {**ontology.kinds, "quantity": value.model_copy(update={"fields": {**value.fields, "is": FieldSpec(harm=("tells-outside",))}})}
    base = kb({"product/app/quantities.yml": "- {id: fee, says: The fee., is: 2, unit: EUR, src: [" + SOURCE + "]}\n"})
    loaded = load(base.source, Ontology(kinds, ontology.declared))
    fee = next(a for a in loaded.entries if a.kind == "quantity")
    assert harm(loaded, fee) == "tells-outside"
    assert harm(base.snapshot, fee) is None


def test_a_link_to_a_removed_address_is_one_finding(repo: Path) -> None:
    ogy(repo, "--rev", ".", "remove", "product/app/interface/page", "--why", "not needed")
    (repo / "docs/kb/product/app/interface/card.yml").write_text(
        "says: A card.\nform: web\nsrc: ['code:app.py#lend']\nincludes: [product/app/interface/page]\n"
    )
    _, lines = ogy(repo, "--rev", ".", "check")
    assert [line.split(":")[0] for line in lines if "product/app/interface/page" in line] == ["dangling-link"]


def test_history_has_the_built_rows_and_the_delivery_commit(repo: Path) -> None:
    made = built.Line({"says": "aaaaaaaaaaaa"})
    line = "software/app/handler/lend: {own: {says: aaaaaaaaaaaa}, inputs: {}, proofs: {}, sourced: {}, how: run}\n"
    (repo / "docs/kb/built/software/app/handler").mkdir(parents=True)
    (repo / "docs/kb/built/software/app/handler/lend.yml").write_text(line)
    commit(repo, "deliver lend")
    run = ops.run_history(ops.Target(repo), "software/app/handler/lend").value
    assert any(row.what == f"built: run {made.digest()} software/app/handler/lend" and "deliver lend" in row.where for row in run.rows)
    assert "deliver lend" in (delivery_commit(run.rows, "software/app/handler/lend") or "")


def test_remove_runs_under_one_lock_and_resumes_after_a_crash(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    git = repo / ".git"
    with ProcessLock.acquire_exclusive(git / "ogy.lock"):
        code, lines = ogy(repo, "--rev", ".", "remove", "software/app/handler/lend", "--why", "not needed")
    assert code == cli.REFUSED and "another ogy write holds" in lines[0] and (repo / "docs/kb/software/app/handler/lend.yml").exists()

    def crash(*_: object) -> list[str]:
        msg = "crash between the two writes"
        raise OSError(msg)

    monkeypatch.setattr(removal.Editor, "remove", crash)
    with pytest.raises(OSError):
        ogy(repo, "--rev", ".", "remove", "software/app/handler/lend", "--why", "not needed")
    monkeypatch.undo()
    assert (repo / "docs/kb/software/app/handler/lend.yml").exists()  # ledger written, entry still live
    code, _ = ogy(repo, "--rev", ".", "remove", "software/app/handler/lend", "--why", "not needed")
    assert code == cli.OK and not (repo / "docs/kb/software/app/handler/lend.yml").exists()
    assert (repo / "docs/kb/software/app/removed.yml").read_text().count("id: software/app/handler/lend") == 1


def test_mcp_is_a_subcommand_and_no_tool() -> None:
    assert "mcp" in cli.parser().format_help()
    assert "mcp" not in {tool.name for tool in asyncio.run(build().list_tools())}


def test_agents_get_tables(tmp_path: Path) -> None:
    for rel, text in {**GOOD, "product/app/capabilities.yml": CAPABILITY.format("borrow", "A member can borrow.", "")}.items():
        (tmp_path / "docs/kb" / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "docs/kb" / rel).write_text(text)
    result = asyncio.run(build().call_tool("check", {"repo": str(tmp_path), "rev": "."}))
    output = (result.structured_content or {}).get("output", "")
    assert output.splitlines()[0] == "problem\tpath\taddress\tdetail" and "no-evidence" in output
