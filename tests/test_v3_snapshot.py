"""Snapshot context and explicit read scenarios (phase 3, slice 1)."""

import os
from dataclasses import replace
from pathlib import Path
from shutil import copytree
from types import SimpleNamespace
from typing import cast

import any_yaml
import pytest
from git_porcelain import Sha, Tree, run_git
from tests.conftest import IDENTITY, commit
from tests.test_removed import make, ok

from ogy import removed
from ogy.v3 import git_reader
from ogy.v3 import snapshot as reader
from ogy.v3.candidates import option_snapshot
from ogy.v3.cli import check, run
from ogy.v3.graph import dependencies, step_graph
from ogy.v3.model import Record, Unresolved, Value, literal_data, same_literal
from ogy.v3.records import record_data
from ogy.v3.rules import Rule
from ogy.v3.snapshot import Snapshot, load
from ogy.v3.transactions import preview_batch

SOL = Path("evals/T1-capture/sol")


@pytest.mark.parametrize("identity,reused", [("Former", "former"), ("Straße", "STRASSE"), ("cafe\u0301", "café")])
def test_removed_ledger_reserves_global_ids_at_later_revisions(repo, monkeypatch, capsys, identity, reused):
    """ogy-sr30: Given removal then recreation commits, HEAD and the working copy refuse reuse as R1."""
    monkeypatch.chdir(repo)
    root = repo / "entries"
    copytree(Path(__file__).parent / "fixtures/v3/pet-shop", root)
    removed.append(root, "product/shop", make(f"product/shop/pain/{identity}"), ok)
    removed.append(root, "software/other", make("software/other/term/Another"), ok)
    removed_commit = commit(repo, "removed id recorded")
    removed_snapshot = load(root, revision=removed_commit)
    assert removed_snapshot.reserved_ids
    preview = preview_batch(removed_snapshot, [{"address": f"term/{reused}", "create": {"area": "shop"}}])
    assert preview.snapshot is None
    assert any(f.check == "R1" and "reserved" in f.text for f in preview.findings)
    (root / "term").mkdir(exist_ok=True)
    any_yaml.replace(root / f"term/{reused}.yml", {"kind": "term", "id": reused, "area": "shop", "says": "A former entry."})
    recreated_commit = commit(repo, "recreated id")
    batches = []
    original = git_reader.RealRepo.try_run

    def read_many(self, cwd, *args, **kwargs):
        done = original(self, cwd, *args, **kwargs)
        if args == ("cat-file", "--batch") and b" blob " in done.raw.split(b"\n", 1)[0]:
            batches.append(tuple(kwargs["stdin"].splitlines()))
        return done

    monkeypatch.setattr(git_reader.RealRepo, "try_run", read_many)
    for revision in ("HEAD", recreated_commit, "."):
        batches.clear()
        snapshot = load(root, revision=revision)
        assert not snapshot.errors
        assert "another" in snapshot.reserved_ids
        if revision != ".":
            assert len(batches) == 1
            paths = ["product/shop/removed.yml", "software/other/removed.yml", f"term/{reused}.yml"]
            assert {str(git_reader.blob_sha((root / path).read_bytes())) for path in paths} <= set(batches[0])
        assert any(f.check == "R1" and f.subject == f"term/{reused}" and "reserved" in f.text for f in check(snapshot))
        assert run(["check", str(root), "--rev", revision]) == 3
        assert "reserved" in capsys.readouterr().out
    # The immutable removal revision stays valid even after the checkout changes.
    assert not load(root, revision=removed_commit).errors
    assert not any(f.check == "R1" for f in check(load(root, revision=removed_commit)))
    (root / "product/shop/removed.yml").write_text("[")
    assert not load(root, revision="HEAD").errors
    assert load(root).errors


@pytest.mark.parametrize("revision", [".", "HEAD"])
@pytest.mark.parametrize(
    "content",
    ["[", "format: 99\nitems: []", "format: 1\nitems: [{}]", "format: 1\nitems: [{id: []}, {id: []}]", "format: 1\nitems: [{1: x}]"],
)
def test_malformed_removed_ledger_is_a_finding(repo, monkeypatch, content, revision):
    """ogy-sr30: Given a malformed ledger, check explains the file rather than crashing."""
    monkeypatch.chdir(repo)
    root = repo / "entries"
    path = root / "product/shop/removed.yml"
    path.parent.mkdir(parents=True)
    path.write_text(content)
    commit(repo, "malformed ledger")
    snapshot = load(root, revision=revision)
    assert snapshot.errors
    findings = check(snapshot)
    assert any(f.check == "R1" and "removed.yml" in f.text for f in findings)


def test_area_without_removed_ledger_has_no_reservations(tmp_path):
    """ogy-sr30: Given an area without a ledger, no global ids are reserved."""
    (tmp_path / "area").mkdir()
    any_yaml.replace(tmp_path / "area/shop.yml", {"kind": "area", "id": "shop", "area": "shop"})
    snapshot = load(tmp_path)
    assert not snapshot.errors
    assert snapshot.reserved_ids == frozenset()


def test_removed_is_still_a_valid_entry_id(tmp_path):
    """ogy-sr30: A kind/removed.yml entry must not be mistaken for an area's ledger."""
    (tmp_path / "term").mkdir()
    any_yaml.replace(tmp_path / "term/removed.yml", {"kind": "term", "id": "removed", "area": "shop", "says": "No longer live."})
    snapshot = load(tmp_path)
    assert not snapshot.errors
    assert "term/removed" in snapshot.entries
    assert not snapshot.reserved_ids


@pytest.mark.parametrize(
    "address,subject",
    [
        ("product/shop/flow/launch/step/reserve", "flow/launch#steps/reserve"),
        ("product/shop/flow/launch/step/reserve/outcome/held", "flow/launch#outcomes/reserve/held"),
        ("product/shop/term/animal/fact/contact", "term/animal#facts/contact"),
        ("product/shop/term/animal/state/reserved", "term/animal#states/reserved"),
        ("product/shop/decision/hold-policy/option/short", "decision/hold-policy#options/short"),
        ("product/shop/flow/launch/entry/desk", "flow/launch#entries/desk"),
        ("product/shop/flow/other/step/reserve", None),
        ("product/shop/flow/other/step/animal", None),
        ("product/shop/flow/launch/step/Reserve", None),
        ("product/shop/flow/launch/option/reserve", None),
        ("product/other/flow/launch/step/reserve", None),
    ],
)
def test_removed_parts_keep_parent_and_area_scope(repo, monkeypatch, capsys, address, subject):
    """ogy-sr30: Given a removed part, readiness refuses only reuse of its qualified address."""
    monkeypatch.chdir(repo)
    root = repo / "entries"
    copytree(Path(__file__).parent / "fixtures/v3/pet-shop", root)
    home = "/".join(address.split("/")[:2])
    removed.append(root, home, make(address), ok)
    commit(repo, "qualified reservation")
    reused = subject is not None
    for revision in (".", "HEAD"):
        snapshot = load(root, revision=revision)
        assert not snapshot.errors
        assert "animal" not in snapshot.reserved_ids
        findings = [f for f in check(snapshot) if f.check == "R1"]
        assert bool(findings) is reused
        if reused:
            assert any(f.subject == subject for f in findings)
        if address == "product/shop/flow/launch/step/reserve":
            assert any(f.subject == "flow/launch#outcomes/reserve/held" for f in findings)
        assert run(["check", str(root), "--rev", revision, "--ready", "flow/launch"]) == (3 if reused else 0)
        output = capsys.readouterr().out
        assert ("removed.yml" in output) is reused
        projected = option_snapshot(snapshot, Record({"sets": {"flow/launch": {"says": "Updated."}}}))
        assert bool([f for f in check(projected) if f.check == "R1"]) is reused


QUALIFIED_PARTS = {
    "product/shop/flow/launch/step/reserve": "flow/launch#steps/reserve",
    "product/shop/flow/launch/step/reserve/outcome/held": "flow/launch#outcomes/reserve/held",
    "product/shop/term/animal/fact/contact": "term/animal#facts/contact",
    "product/shop/term/animal/state/reserved": "term/animal#states/reserved",
    "product/shop/decision/hold-policy/option/short": "decision/hold-policy#options/short",
    "product/shop/flow/launch/entry/desk": "flow/launch#entries/desk",
}


@pytest.mark.parametrize(
    "address",
    sorted(
        {
            candidate
            for address in QUALIFIED_PARTS
            for candidate in (
                address,
                address.replace("product/shop/", "product/other/"),
                address.replace("/launch/", "/other/"),
                address.rsplit("/", 1)[0] + "/absent",
                address.rsplit("/", 1)[0] + "/" + address.rsplit("/", 1)[1].upper(),
                address + "/fact/absent",
            )
        }
    ),
)
def test_qualified_removed_parts_differential_matches_v1(tmp_path, address):
    """ogy-8uky/sr30: Generated qualified removals retain v1's exact reuse details and descendant scope."""
    copytree(Path(__file__).parent / "fixtures/v3/pet-shop", tmp_path / "entries")
    home = "/".join(address.split("/")[:2])
    item = make(address)
    removed.append(tmp_path / "entries", home, item, ok)
    snapshot = load(tmp_path / "entries")
    assert not snapshot.errors
    expected = sorted((QUALIFIED_PARTS[p.address], p.detail) for p in removed.find_reuse([item], QUALIFIED_PARTS))
    assert sorted((error.subject, error.text) for error in snapshot.reused_parts()) == expected


@pytest.mark.parametrize("revision", [".", "HEAD"])
@pytest.mark.parametrize("content", [b"[", b"\xff"])
def test_ignored_deep_ledgers_skip_yaml_and_utf8_decoding(repo, monkeypatch, revision, content):
    """ogy-8uky/sr30: Malformed ignored ledgers stay outside parsing at both snapshot revisions."""
    monkeypatch.chdir(repo)
    root = repo / "entries"
    copytree(Path(__file__).parent / "fixtures/v3/pet-shop", root)
    ledger = root / "product/shop/deeper/removed.yml"
    ledger.parent.mkdir(parents=True)
    ledger.write_bytes(content)
    commit(repo, "ignored malformed deep ledger")
    snapshot = load(root, revision=revision)
    assert not snapshot.errors
    assert not snapshot.reserved_ids
    assert not snapshot.reserved_parts


@pytest.mark.parametrize("shape", ["symlink", "gitlink", "directory", "invalid-utf8"])
def test_removed_ledger_file_types_have_revision_parity(repo, monkeypatch, capsys, shape):
    """ogy-sr30: Given a nonregular or undecodable ledger, checkout and HEAD both refuse readiness."""
    monkeypatch.chdir(repo)
    root = repo / "entries"
    copytree(Path(__file__).parent / "fixtures/v3/pet-shop", root)
    ledger = root / "product/shop/removed.yml"
    ledger.parent.mkdir(parents=True)
    if shape == "symlink":
        removed.append(root, "product/shop", make("product/shop/pain/former"), ok)
        target = ledger.with_name("ledger.txt")
        ledger.rename(target)
        ledger.symlink_to(target.name)
    elif shape in {"directory", "gitlink"}:
        ledger.mkdir()
        if shape == "directory":
            (ledger / "placeholder.txt").write_text("placeholder")
    else:
        ledger.write_bytes(b"\xff")
    commit(repo, "ledger file type")
    if shape == "gitlink":
        sha = run_git(repo, "rev-parse", "HEAD", ambient=os.environ).strip()
        run_git(repo, "update-index", "--add", "--cacheinfo", "160000", sha, "entries/product/shop/removed.yml", ambient=os.environ)
        run_git(repo, *IDENTITY, "commit", "-q", "-m", "ledger gitlink", ambient=os.environ)
    for revision in (".", "HEAD"):
        snapshot = load(root, revision=revision)
        assert snapshot.errors
        assert any("removed.yml" in f.text for f in check(snapshot) if f.check == "R1")
        assert run(["check", str(root), "--rev", revision, "--ready", "flow/launch"]) == 3
        assert "removed.yml" in capsys.readouterr().out


@pytest.mark.parametrize("home,supported", [("constitution", True), ("product/shop", True), ("product/shop/deeper", False)])
def test_removed_ledger_discovery_matches_v1_home_depths(repo, monkeypatch, home, supported):
    """ogy-sr30: Given ledgers at different depths, only v1's supported homes supply reservations."""
    monkeypatch.chdir(repo)
    root = repo / "entries"
    copytree(Path(__file__).parent / "fixtures/v3/pet-shop", root)
    removed.append(root, home, make(f"{home}/pain/former", parent=None), ok)
    commit(repo, "ledger depth")
    for revision in (".", "HEAD"):
        snapshot = load(root, revision=revision)
        assert ("former" in snapshot.reserved_ids) is supported
        assert not snapshot.errors
        assert not [finding for finding in check(snapshot) if finding.check == "R1"]


def test_removed_entry_identity_stays_reserved_across_areas(repo, monkeypatch):
    """ogy-sr30: A removed entry cannot return in another area in v3."""
    monkeypatch.chdir(repo)
    root = repo / "entries"
    copytree(Path(__file__).parent / "fixtures/v3/pet-shop", root)
    item = make("product/other/term/former")
    removed.append(root, "product/other", item, ok)
    # design-v3.md:15: permanent base-wide ids reserve removed ids forever, unlike v1's area-qualified addresses.
    assert not removed.find_reuse([item], ["product/shop/term/former"])
    (root / "term").mkdir(exist_ok=True)
    any_yaml.replace(root / "term/former.yml", {"kind": "term", "id": "former", "area": "shop", "says": "Former."})
    commit(repo, "entry identity reused in another area")
    for revision in (".", "HEAD"):
        snapshot = load(root, revision=revision)
        assert not snapshot.errors
        assert any(f.check == "R1" and f.subject == "term/former" and "reserved" in f.text for f in check(snapshot))
        preview = preview_batch(snapshot, [{"address": "term/former", "create": {"area": "shop"}}])
        assert preview.snapshot is None
        assert any(f.check == "R3" and "removed" in f.text for f in preview.findings)


@pytest.mark.parametrize("projected", [False, True])
def test_unknown_option_id_is_reserved(tmp_path, projected):
    """ogy-oh0h: Given a literal unknown option id, both load and projection report R1."""
    data: dict[str, Value] = {"kind": "decision", "id": "policy", "area": "shop", "options": [{"id": "unknown"}]}
    if projected:
        snapshot = option_snapshot(Snapshot(), Record({"sets": {"decision/policy": data}}))
    else:
        (tmp_path / "decision").mkdir()
        any_yaml.replace((tmp_path / "decision/policy.yml"), data)
        snapshot = load(tmp_path)
        assert not snapshot.entries
    assert any(f.check == "R1" and "reserved option id" in f.text for f in check(snapshot))


def test_unresolved_fields_and_literal_prose_round_trip(tmp_path):
    """ogy-oh0h: Given unknown references and quoted prose, null still means deletion."""
    (tmp_path / "flow").mkdir()
    for identity in ("one", "two"):
        any_yaml.replace(
            (tmp_path / f"flow/{identity}.yml"),
            {
                "kind": "flow",
                "id": identity,
                "area": "shop",
                "says": 'Say "unknown"; keep this prose.',
                "because": ["unknown"],
                "steps": [
                    {
                        "id": "work",
                        "who": "unknown",
                        "outcomes": [
                            {"id": "done", "to": {"step": "unknown"}},
                        ],
                    }
                ],
            },
        )
    snapshot = load(tmp_path)
    assert not snapshot.errors
    entry = snapshot.entries["flow/one"]
    assert entry.value("area") == "shop"
    assert entry.value("missing") is Unresolved.MISSING
    assert entry.records("steps")[0].value("who") is Unresolved.UNKNOWN
    assert dependencies(snapshot, "flow/one") == {"area/shop", "flow/one", "flow/one#steps/work", "flow/one#outcomes/work/done"}
    assert all(not targets for targets in step_graph(snapshot).values())
    path = tmp_path / "flow/one.yml"
    any_yaml.replace(path, literal_data(record_data(entry)))
    reloaded = load(tmp_path).entries["flow/one"]
    assert same_literal(record_data(entry), record_data(reloaded))
    assert reloaded.text("says") == 'Say "unknown"; keep this prose.'
    option = Record({"sets": {"flow/two": None, "flow/one": {"says": None}}})
    encoded = any_yaml.dump(literal_data(record_data(option)))
    decoded = cast("Value", any_yaml.load_plain(encoded))
    assert isinstance(decoded, dict)
    projected = option_snapshot(snapshot, Record(decoded))
    assert "flow/two" not in projected.entries
    assert "says" not in record_data(projected.entries["flow/one"])


@pytest.mark.parametrize("group", ["steps", "outcomes"])
@pytest.mark.parametrize("projected", [False, True])
def test_duplicate_local_ids_are_refused_before_indexing(tmp_path, group, projected):
    """ogy-nmch: Loaded and projected duplicate qualified subjects are integrity failures."""
    step = Record({"id": "work", "outcomes": [{"id": "done"}]})
    if group == "outcomes":
        step.write("outcomes", [{"id": "done"}, {"id": "done"}])
    entry = Record(
        {
            "id": "launch",
            "kind": "flow",
            "area": "shop",
            "steps": [record_data(step), record_data(step)] if group == "steps" else [record_data(step)],
        }
    )
    if projected:
        snapshot = option_snapshot(Snapshot(), Record({"sets": {"flow/launch": record_data(entry)}}))
        assert not snapshot.subjects and not snapshot.entries
        assert snapshot.errors
        assert any(f.check == "R1" for f in check(snapshot))
    else:
        (tmp_path / "flow").mkdir()
        any_yaml.replace((tmp_path / "flow/launch.yml"), record_data(entry))
        snapshot = load(tmp_path)
        assert snapshot.errors and not snapshot.subjects and not snapshot.entries


def test_duplicate_qualified_subject_keeps_original_index():
    """ogy-nmch: Repeated top-level subjects cannot overwrite the original entry."""
    snapshot = Snapshot()
    original = Record({"kind": "flow", "id": "launch", "area": "shop"})
    replacement = Record({**record_data(original), "says": "Replacement.", "because": ["goal/missing"]})
    snapshot.add(original)
    snapshot.add(replacement)
    assert snapshot.entries[original.address] is original
    assert snapshot.subjects[original.address] is original
    assert snapshot.errors
    reversed_snapshot = Snapshot()
    reversed_snapshot.add(replacement)
    reversed_snapshot.add(original)
    assert check(snapshot) == check(reversed_snapshot)
    assert len(check(snapshot)) == 1


@pytest.mark.parametrize("replacement", [False, True])
@pytest.mark.parametrize("group", ["steps", "outcomes"])
def test_snapshot_construction_rejects_subject_collisions(group, replacement):
    """ogy-5deg: Given either duplicate order, construction refuses indexing before checks."""
    diagnostics = []
    for reverse in (False, True):
        parts: list[Value] = [{"id": "same", "says": text} for text in ("First.", "Last.")]
        if reverse:
            parts.reverse()
        steps: list[Value] = parts if group == "steps" else [{"id": "work", "outcomes": parts}]
        entry = Record({"kind": "flow", "id": "launch", "area": "shop", "steps": steps})
        entries = {entry.address: entry}
        snapshot = replace(Snapshot(), entries=entries) if replacement else Snapshot(entries=entries)
        assert snapshot.errors and not snapshot.entries and not snapshot.subjects
        findings = check(snapshot)
        assert len(findings) == 1
        finding = findings[0]
        assert finding.variant == Rule.SUBJECT_ID
        assert finding.category == "integrity" and finding.responsible_party == "agent"
        assert finding.next_action and finding.snapshot == snapshot.context
        diagnostics.append(finding)
    assert diagnostics[0] == diagnostics[1]


def test_separate_flows_keep_repeated_local_ids(tmp_path):
    """ogy-nmch: The same step/outcome ids in separate flows have distinct qualified subjects."""
    (tmp_path / "flow").mkdir()
    for identity in ("first", "second"):
        any_yaml.replace(
            (tmp_path / f"flow/{identity}.yml"),
            {
                "kind": "flow",
                "id": identity,
                "area": "shop",
                "steps": [{"id": "work", "outcomes": [{"id": "done"}]}],
            },
        )
    snapshot = load(tmp_path)
    assert not snapshot.errors
    projected = option_snapshot(snapshot, Record({"sets": {"flow/first": {"says": "Changed."}}}))
    assert not projected.errors
    assert {f"flow/{identity}#outcomes/work/done" for identity in ("first", "second")} <= projected.subjects.keys()


def base(root, **patch):
    any_yaml.replace((root / "base.yml"), {"format": "ogy-v3", "constitution": "area/constitution", **patch})


@pytest.fixture
def revision_mode_snapshot(repo, monkeypatch):
    monkeypatch.chdir(repo)
    root = repo / "entries"
    (root / "area").mkdir(parents=True)
    (root / "area/constitution.yml").write_text("kind: area\nid: constitution\narea: constitution\n")
    base(repo)
    original = commit(repo, "snapshot files")

    def saved(path, mode):
        object_id = original if mode == "160000" else run_git(repo, "rev-parse", f"HEAD:{path}", ambient=os.environ).strip()
        run_git(repo, "update-index", "--cacheinfo", mode, object_id, path, ambient=os.environ)
        run_git(repo, *IDENTITY, "commit", "--allow-empty", "-q", "-m", "snapshot mode", ambient=os.environ)
        return root, run_git(repo, "rev-parse", "HEAD", ambient=os.environ).strip()

    return saved


@pytest.mark.parametrize("path", ["entries/area/constitution.yml", "base.yml"])
@pytest.mark.parametrize("mode", ["120000", "160000"])
@pytest.mark.parametrize("command", [["check"], ["show", "area/constitution"]])
def test_revision_nonregular_files_fail_integrity_before_decoding(revision_mode_snapshot, path, mode, command, *, capsys, monkeypatch):
    """ogy-ovtp: Given a committed link at an entry or base, --rev refuses it with R1 and revision identity."""
    root, sha = revision_mode_snapshot(path, mode)

    def forbidden_decode(*args, **kwargs):
        pytest.fail("nonregular snapshot files must fail before YAML decoding")

    monkeypatch.setattr(reader.any_yaml, "load_plain", forbidden_decode)
    snapshot = load(root, revision="HEAD")
    assert not snapshot.entries
    assert snapshot.context.revision == sha
    assert snapshot.context.requested_revision == "HEAD"
    assert len(snapshot.errors) == 1
    assert f"requested revision HEAD (commit {sha})" in snapshot.errors[0].text
    assert run([*command, str(root), "--rev", "HEAD"]) == 3
    output = capsys.readouterr().out
    assert output.startswith("R1 ")
    assert f"not a regular blob (mode {mode})" in output
    assert path in output
    assert "requested revision: HEAD" in output
    assert f"snapshot: {sha}" in output


@pytest.mark.parametrize("path", ["entries/area/constitution.yml", "base.yml"])
@pytest.mark.parametrize("mode", ["100644", "100755"])
def test_revision_regular_blob_modes_are_decoded(revision_mode_snapshot, path, mode, capsys):
    """ogy-ovtp: Given either regular Git mode at an entry or base, --rev loads its YAML."""
    root, sha = revision_mode_snapshot(path, mode)
    snapshot = load(root, revision="HEAD")
    assert not snapshot.errors
    assert "area/constitution" in snapshot.entries
    assert snapshot.context.revision == sha
    assert run(["show", "area/constitution", str(root), "--rev", "HEAD"]) == 0
    assert capsys.readouterr().out.startswith(f"# snapshot: {sha} | format: ogy-v3\n")


@pytest.mark.parametrize("path", ["knowledge/entries", "knowledge"])
@pytest.mark.parametrize("mode", ["120000", "160000"])
def test_revision_nonregular_directories_name_obstruction(repo, monkeypatch, capsys, path, mode):
    """ogy-uxh9: Given a linked directory or ancestor, check reports its mode and revision as R1."""
    monkeypatch.chdir(repo)
    original = run_git(repo, "rev-parse", "HEAD", ambient=os.environ).strip()
    if mode == "120000":
        link = repo / path
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to("missing-directory", target_is_directory=True)
        sha = commit(repo, "directory symlink")
    else:
        run_git(repo, "update-index", "--add", "--cacheinfo", mode, original, path, ambient=os.environ)
        run_git(repo, *IDENTITY, "commit", "-q", "-m", "directory gitlink", ambient=os.environ)
        sha = run_git(repo, "rev-parse", "HEAD", ambient=os.environ).strip()
    root = repo / "knowledge/entries"
    snapshot = load(root, revision="HEAD")
    assert not snapshot.entries
    assert len(snapshot.errors) == 1
    expected = f"snapshot directory {path} is not a tree (mode {mode}) at requested revision HEAD (commit {sha})"
    assert snapshot.errors[0].text == expected
    findings = check(snapshot)
    assert len(findings) == 1
    finding = findings[0]
    assert finding.variant == Rule.SUBJECT_ID and finding.check == "R1"
    assert finding.category == "integrity" and finding.responsible_party == "agent"
    assert finding.next_action and finding.snapshot == snapshot.context
    assert snapshot.context.revision == sha and snapshot.context.requested_revision == "HEAD"
    assert run(["check", str(root), "--rev", "HEAD"]) == 3
    output = capsys.readouterr().out
    assert output.startswith("R1 ") and expected in output
    assert "requested revision: HEAD" in output and f"snapshot: {sha}" in output


def test_t1_base_context_preserves_findings(tmp_path, capsys):
    copytree(SOL, tmp_path, dirs_exist_ok=True)
    snapshot = load(tmp_path / "entries")
    assert not snapshot.errors
    assert snapshot.context.format == "ogy-v3"
    assert snapshot.context.constitution == "area/constitution"
    findings = check(snapshot)
    assert len([f for f in findings if f.check in {"C5d", "C5f"}]) == 14
    assert len([f for f in findings if f.check.startswith(("C4", "C6"))]) == 32
    assert run(["show", "flow/launch", str(tmp_path / "entries")]) == 0
    assert capsys.readouterr().out.startswith("# snapshot: . | format: ogy-v3\n")


@pytest.mark.parametrize("patch", [{"format": "ogy-v99"}, {"format": 3}, {"constitution": "decision/root"}, {"extra": True}])
def test_invalid_base_is_refused_before_entries(tmp_path, capsys, patch):
    (tmp_path / "entries").mkdir()
    base(tmp_path, **patch)
    assert run(["check", str(tmp_path / "entries")]) == 3
    assert "R1" in capsys.readouterr().out


def test_constitution_selector_changes_grounding_and_survives_projection(tmp_path):
    entries = tmp_path / "entries"
    (entries / "area").mkdir(parents=True)
    (entries / "decision").mkdir()
    for identity in ("constitution", "policy"):
        any_yaml.replace((entries / f"area/{identity}.yml"), {"id": identity, "kind": "area", "area": identity})
    any_yaml.replace(
        (entries / "decision/root.yml"),
        {"id": "root", "kind": "decision", "area": "policy", "options": [{"id": "keep"}], "answer": {"chose": "keep"}},
    )
    any_yaml.replace((entries / "decision/child.yml"), {"id": "child", "kind": "decision", "area": "policy", "because": ["decision/root"]})
    base(tmp_path, constitution="area/policy")
    snapshot = load(entries)
    assert not [finding for finding in check(snapshot) if not finding.hint]
    projected = option_snapshot(snapshot, Record({"sets": {"decision/child": {"says": "Changed."}}}))
    assert projected.context == snapshot.context
    assert not [finding for finding in check(projected) if not finding.hint]
    base(tmp_path)
    assert {(f.check, f.subject) for f in check(load(entries)) if not f.hint} == {("C4a", "decision/root"), ("C4b", "decision/child")}


@pytest.mark.parametrize("command", [["check"], ["show", "flow/launch"]])
def test_unavailable_revision_never_reads_working_copy(command, capsys):
    assert run([*command, str(SOL / "entries"), "--rev", "unavailable-slice-one-revision"]) == 3
    output = capsys.readouterr().out
    assert "revision unavailable" in output
    assert " | snapshot: none |" in output
    assert " | requested revision: unavailable-slice-one-revision" in output


def test_explicit_snapshot_reads_base_and_entries_from_same_tree(tmp_path, monkeypatch, capsys):
    copytree(SOL, tmp_path / "sol")
    (tmp_path / ".git").mkdir()
    files = {path.relative_to(tmp_path).as_posix(): path.read_bytes() for path in (tmp_path / "sol").rglob("*.yml")}
    tree = Tree(Sha("a" * 40), lambda: dict.fromkeys(files, ("100644", Sha("b" * 40))), files.get)

    class Repository:
        def __init__(self, path, *, ambient, env):
            assert path == tmp_path
            assert env == {"GIT_NO_REPLACE_OBJECTS": "1"}

        def run(self, cwd, *args, pin):
            assert cwd == tmp_path
            assert args == ("rev-parse", "--show-toplevel") and pin is False
            return SimpleNamespace(out=str(tmp_path))

        def commit(self, revision):
            assert revision == "saved"
            return tree.sha

        def tree(self, revision):
            assert revision == str(tree.sha)
            return tree

        def read_regular_many(self, revision, paths):
            assert revision == str(tree.sha)
            return {path: files.get(path) for path in paths}

    monkeypatch.setattr(git_reader, "RealRepo", Repository)
    monkeypatch.chdir(tmp_path)
    base(tmp_path / "sol", format="unsupported")
    (tmp_path / "sol/entries/flow/launch.yml").unlink()
    snapshot = load(tmp_path / "sol/entries", revision="saved")
    assert not snapshot.errors
    assert "flow/launch" in snapshot.entries
    assert snapshot.context.revision == "a" * 40
    assert run(["show", "flow/launch", str(tmp_path / "sol/entries"), "--rev", "saved"]) == 0
    assert capsys.readouterr().out.startswith(f"# snapshot: {'a' * 40} | format: ogy-v3\n")


@pytest.mark.parametrize("command", [["check", "missing"], ["show", "flow/launch", "missing"]])
def test_snapshot_flags_are_exact_and_help_does_not_load(command, monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        pytest.fail("help must not load snapshots")

    monkeypatch.setattr("ogy.v3.cli.load", forbidden)
    for flag, code in (("--help", 0), ("--re", 2), ("--revision", 2)):
        with pytest.raises(SystemExit) as result:
            run([*command, flag])
        assert result.value.code == code
        capsys.readouterr()


@pytest.fixture
def unsupported_snapshot(tmp_path, monkeypatch):
    copytree(SOL, tmp_path / "sol")
    base(tmp_path / "sol", format="ogy-v99")
    (tmp_path / ".git").mkdir()
    files = {path.relative_to(tmp_path).as_posix(): path.read_bytes() for path in (tmp_path / "sol").rglob("*.yml")}
    tree = Tree(Sha("a" * 40), lambda: dict.fromkeys(files, ("100644", Sha("b" * 40))), files.get)

    class Repository:
        def __init__(self, path, *, ambient, env):
            self.path = path

        def run(self, cwd, *args, pin):
            assert cwd == Path.cwd()
            assert args == ("rev-parse", "--show-toplevel") and pin is False
            return SimpleNamespace(out=str(tmp_path))

        def commit(self, revision):
            assert revision == "saved"
            return tree.sha

        def tree(self, revision):
            assert revision in {"saved", str(tree.sha)}
            if self.path == tmp_path:
                return tree
            redirected = {path.removeprefix("sol/"): content for path, content in files.items()}
            redirected["base.yml"] = any_yaml.dump({"format": "ogy-v3", "constitution": "area/constitution"}).encode()
            return Tree(tree.sha, lambda: dict.fromkeys(redirected, ("100644", Sha("b" * 40))), redirected.get)

        def read_regular_many(self, revision, paths):
            return self.tree(revision).read_many(paths)

    monkeypatch.setattr(git_reader, "RealRepo", Repository)
    monkeypatch.chdir(tmp_path / "sol/entries")
    return tmp_path / "sol"


@pytest.mark.parametrize("command", [["check"], ["show", "flow/launch"]])
def test_invalid_revision_base_retains_requested_revision_and_commit(unsupported_snapshot, command, capsys):
    """ogy-3eqp: a resolved saved snapshot keeps its identity when base validation fails."""
    snapshot = load(unsupported_snapshot / "entries", revision="saved")
    assert snapshot.errors
    assert snapshot.context.revision == "a" * 40
    assert snapshot.context.requested_revision == "saved"
    assert run([*command, str(unsupported_snapshot / "entries"), "--rev", "saved"]) == 3
    output = capsys.readouterr().out
    assert output.startswith("R1 ")
    assert "unsupported format in base.yml" in output
    assert f" | snapshot: {'a' * 40} |" in output
    assert " | requested revision: saved" in output


@pytest.mark.parametrize("command", [["check"], ["show", "flow/launch"]])
@pytest.mark.parametrize("missing_tree", [False, True])
def test_revision_read_failure_retains_resolved_commit(unsupported_snapshot, command, missing_tree, monkeypatch, capsys):
    """ogy-3eqp: failures after commit resolution retain the known snapshot identity."""
    tree = None if missing_tree else Tree(Sha("a" * 40), dict, lambda path: None)
    monkeypatch.setattr(git_reader.RealRepo, "tree", lambda self, revision: tree)
    assert run([*command, str(unsupported_snapshot / "entries"), "--rev", "saved"]) == 3
    output = capsys.readouterr().out
    assert f" | snapshot: {'a' * 40} |" in output
    assert " | requested revision: saved" in output


@pytest.mark.parametrize("revision", [".", "saved"])
@pytest.mark.parametrize(
    ("command", "directory"),
    [(command, directory) for command in ("check", "show") for directory in (".", "../entries", "absolute")] + [("show", "default")],
)
def test_unsupported_base_cannot_be_bypassed_by_path_form(unsupported_snapshot, revision, directory, command, capsys):
    """ogy-sh1w: sibling base context applies to every CLI path spelling."""
    path = str(unsupported_snapshot / "entries") if directory == "absolute" else directory
    args = ["check", path, "--ready", "flow/launch"] if command == "check" else ["show", "flow/launch", path]
    if directory == "default":
        args.pop()
    assert run([*args, "--rev", revision]) == 3
    assert "unsupported format in base.yml" in capsys.readouterr().out


@pytest.mark.parametrize(
    "command",
    [["check", ".", "--ready", "flow/launch"], ["show", "flow/launch"], ["check", "absolute"], ["show", "flow/launch", "absolute"]],
)
def test_revision_base_ignores_working_copy_symlink(unsupported_snapshot, command, capsys):
    """ogy-sh1w: a valid working target cannot replace unsupported committed context."""
    base(unsupported_snapshot, format="ogy-v3")
    target = unsupported_snapshot / "valid.yml"
    (unsupported_snapshot / "base.yml").rename(target)
    (unsupported_snapshot / "base.yml").symlink_to(target)
    command = [str(unsupported_snapshot / "entries") if arg == "absolute" else arg for arg in command]
    assert run([*command, "--rev", "saved"]) == 3
    assert "unsupported format in base.yml" in capsys.readouterr().out


@pytest.mark.parametrize("command", [["check", "sol/entries", "--ready", "flow/launch"], ["show", "flow/launch", "sol/entries"]])
def test_revision_repository_is_not_selected_through_target_symlink(unsupported_snapshot, tmp_path, monkeypatch, command, capsys):
    """ogy-sh1w: discover from cwd even when the target links to another repository."""
    other = tmp_path / "other"
    unsupported_snapshot.rename(other)
    (other / ".git").mkdir()
    base(other)
    unsupported_snapshot.symlink_to(other, target_is_directory=True)
    monkeypatch.chdir(tmp_path)
    assert run([*command, "--rev", "saved"]) == 3
    assert "unsupported format in base.yml" in capsys.readouterr().out


@pytest.mark.parametrize("revision", ["HEAD^{tree}", "HEAD:tests/fixtures", "HEAD:README.md"])
@pytest.mark.parametrize("command", [["check"], ["show", "flow/launch"]])
def test_revision_requires_a_commit(revision, command, capsys):
    """ogy-sh1w: trees cannot be presented as commit snapshots."""
    assert run([*command, str(SOL / "entries"), "--rev", revision]) == 2
    assert "revision must name a commit" in capsys.readouterr().out


@pytest.mark.parametrize("command", [["check"], ["show", "flow/launch"]])
def test_revision_target_cannot_lexically_leave_repository(tmp_path, command, capsys):
    """ogy-sh1w: outside targets are usage errors before any snapshot read."""
    assert run([*command, str(tmp_path / "entries"), "--rev", "HEAD"]) == 2
    assert "outside repository" in capsys.readouterr().out


@pytest.mark.parametrize("target", ["entry", "base"])
@pytest.mark.parametrize(
    ("payload", "location"),
    [
        ("facts: {1: invalid}\n", "facts[1]"),
        ("facts: &loop [*loop]\n", "facts[0]"),
        ("facts: {created: 2026-12-13}\n", "facts.created"),
        ("facts: {blob: !!binary SGk=}\n", "facts.blob"),
    ],
)
def test_plain_yaml_load_failures_keep_integrity_code_and_path(tmp_path, capsys, target, payload, location):
    """ogy-rumi: Invalid plain YAML at either snapshot boundary reports R1 with its structural path."""
    entries = tmp_path / "entries"
    entries.mkdir()
    path = tmp_path / "base.yml" if target == "base" else entries / "area/shop.yml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(payload)
    snapshot = load(entries)
    assert len(snapshot.errors) == 1
    assert location in snapshot.errors[0].text
    assert run(["check", str(entries)]) == 3
    output = capsys.readouterr().out
    assert output.startswith("R1 ") and location in output
