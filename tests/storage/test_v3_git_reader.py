"""Immutable revision inspection and the single v3 Git boundary."""

import ast
import os
from dataclasses import replace
from pathlib import Path
from shutil import copytree
from types import SimpleNamespace

import any_yaml
import pytest
from git_porcelain import GitUnavailable, run_git, unsafe_repo_path
from git_porcelain.real import Done
from tests.conftest import commit
from tests.git_spawns import _spawned
from tests.v3_history import retain_loss
from tests.write.test_v3_mutations import seed

from ogy.adapters import verb_run
from ogy.adapters.cli import run
from ogy.storage import git_reader
from ogy.storage import snapshot as snapshot_module
from ogy.storage.snapshot import load


@pytest.fixture
def committed_shop(git_repo, monkeypatch):
    root = git_repo / "tests/fixtures/v3/pet-shop/entries"
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
    commit(git_repo, "isolated entries-layout shop")
    monkeypatch.chdir(git_repo)
    return root


@pytest.mark.parametrize("name", ["ordinary", "not a git repository"])
def test_missing_directory_names_do_not_hide_the_enclosing_repository(git_repo, name):
    """ogy-o8rp: a path in a Git diagnostic is not an absence signal."""
    assert git_reader.containing_repository(git_repo / name / "missing") == git_repo


@pytest.mark.parametrize("reference", ["missing-git-directory", "invalid-format"])
def test_malformed_repository_references_are_not_genuine_absence(git_repo, reference):
    """ogy-o8rp: refuse broken gitfiles even when their paths contain the absence phrase."""
    root = git_repo / "not a git repository"
    root.mkdir()
    content = f"gitdir: {git_repo / 'missing-metadata'}\n" if reference == "missing-git-directory" else "malformed reference\n"
    (root / ".git").write_text(content, encoding="utf-8")
    with pytest.raises(git_reader.GitError) as caught:
        git_reader.containing_repository(root)
    assert "fatal:" in caught.value.output


def test_genuinely_unversioned_directory_has_no_repository(tmp_path):
    assert git_reader.containing_repository(tmp_path) is None


def batch_records(raw):
    records = []
    while raw:
        header, _, content = raw.partition(b"\n")
        size = int(header.rsplit(b" ", 1)[1])
        records.append(header + b"\n" + content[: size + 1])
        raw = content[size + 1 :]
    return records


def blob_batches(monkeypatch):
    batches = []
    original = git_reader.RealRepo.try_run

    def collect(self, cwd, *args, **kwargs):
        done = original(self, cwd, *args, **kwargs)
        if args == ("cat-file", "--batch") and b" blob " in done.raw.split(b"\n", 1)[0]:
            batches.append(tuple(kwargs["stdin"].splitlines()))
        return done

    monkeypatch.setattr(git_reader.RealRepo, "try_run", collect)
    return batches


def assert_snapshot_calls(calls, batches, expected):
    assert len(calls) == expected, calls
    assert calls[0] == ("rev-parse", "--show-toplevel")
    assert calls[1] == ("rev-parse", "--verify", "--end-of-options", "HEAD^{commit}")
    assert calls[2][:-1] == ("rev-parse", "--verify", "-q", "--end-of-options")
    assert calls[3][:-1] == ("ls-tree", "-r", "-z")
    assert calls[4][:-1] == ("rev-parse", "--verify", "--end-of-options")
    assert calls[5][:-1] == ("--literal-pathspecs", "ls-tree", "-z")
    assert all(call == ("cat-file", "--batch") for call in calls[6:])
    assert len(batches) == 1
    assert batches[0] and len(batches[0]) == len(set(batches[0]))


@pytest.mark.parametrize("corruption", ["root", "ancestor"])
def test_unsafe_path_precedes_malformed_tree_refusals(git_repo, monkeypatch, capsys, corruption):
    """ogy-8uky, Astra round 4: All requested names are refused before literal tree validation."""
    relative = "tests/fixtures/v3/pet-shop/entries"
    root = git_repo / relative
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
    commit(git_repo, "refusal stage ordering")
    repository = git_reader.RealRepo(git_repo, ambient=os.environ)
    ancestor = repository.run(git_repo, "rev-parse", "HEAD:tests").out.strip()
    empty = repository.run(git_repo, "mktree", stdin="").out.strip()
    unsafe = f"{relative}/term/new\nline.yml"
    original = git_reader.RealRepo.try_run

    def corrupt(self, cwd, *args, **kwargs):
        done = original(self, cwd, *args, **kwargs)
        if "ls-tree" in args and "-r" in args:
            return replace(done, raw=done.raw + f"100644 blob {'1' * 40}\t{unsafe}\0".encode())
        if "ls-tree" in args and "-r" not in args and corruption == "root":
            return replace(done, raw=done.raw + f"100644 blob {'1' * 40}\tghost/unused.txt\0".encode())
        if args == ("cat-file", "--batch") and corruption == "ancestor":
            records = batch_records(done.raw)
            for index, record in enumerate(records):
                header, _, content = record.partition(b"\n")
                oid, kind, size = header.split()
                if oid.decode() == ancestor and kind == b"tree":
                    content = content[: int(size)] + (b"40000 duplicate\0" + bytes.fromhex(empty)) * 2
                    records[index] = oid + b" tree " + str(len(content)).encode() + b"\n" + content + b"\n"
            return replace(done, raw=b"".join(records))
        return done

    monkeypatch.setattr(git_reader.RealRepo, "try_run", corrupt)
    monkeypatch.chdir(git_repo)
    assert run(["check", str(root), "--rev", "HEAD"]) == 3
    assert unsafe_repo_path(unsafe) in capsys.readouterr().err


@pytest.mark.parametrize("malformed_root", [False, True])
def test_missing_directory_retains_four_calls_and_unavailable_diagnostic(committed_shop, monkeypatch, capsys, malformed_root):
    """ogy-8uky, Astra round 4: An absent selection stops before regular-file validation, even with a malformed root."""
    original = git_reader.RealRepo.try_run

    def corrupt(self, cwd, *args, **kwargs):
        done = original(self, cwd, *args, **kwargs)
        if malformed_root and "ls-tree" in args:
            return replace(done, raw=done.raw + f"100644 blob {'1' * 40}\tghost/unused.txt\0".encode())
        return done

    monkeypatch.setattr(git_reader.RealRepo, "try_run", corrupt)
    calls = _spawned(monkeypatch)
    assert run(["check", "tests/fixtures/v3/pet-shop/entries/parameter/missing", "--rev", "HEAD"]) == 3
    assert "entry directory unavailable at revision: HEAD" in capsys.readouterr().err
    assert len(calls) == 4, calls


def test_lazy_read_does_not_require_recursive_enumeration(git_repo, monkeypatch):
    """ogy-8uky, Astra round 4: An unrelated recursive listing failure cannot block a literal file read."""
    root = git_repo / "entries"
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
    expected = (root / "parameter/hold.yml").read_bytes()
    commit(git_repo, "lazy literal read")
    original = git_reader.RealRepo.try_run

    def unrelated(self, cwd, *args, **kwargs):
        if "ls-tree" in args and "-r" in args:
            return Done(128, b"", "fatal: unable to read tree unrelated")
        return original(self, cwd, *args, **kwargs)

    monkeypatch.setattr(git_reader.RealRepo, "try_run", unrelated)
    assert git_reader.RevisionReader.open("HEAD", start=git_repo).tree().read("entries/parameter/hold.yml") == expected


def test_unavailable_ancestor_can_be_read_after_recovery(git_repo, monkeypatch):
    """ogy-8uky, Astra round 4: Failed reads may be retried on the same reader after an object recovers."""
    root = git_repo / "entries"
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
    expected = (root / "parameter/hold.yml").read_bytes()
    commit(git_repo, "transient unavailable tree")
    repository = git_reader.RealRepo(git_repo, ambient=os.environ)
    ancestor = repository.run(git_repo, "rev-parse", "HEAD:entries/parameter").out.strip()
    original = git_reader.RealRepo.try_run
    failures = []

    def missing_once(self, cwd, *args, **kwargs):
        done = original(self, cwd, *args, **kwargs)
        if args == ("cat-file", "--batch") and ancestor in kwargs["stdin"].splitlines() and not failures:
            records = batch_records(done.raw)
            for index, record in enumerate(records):
                if record.startswith(f"{ancestor} tree ".encode()):
                    records[index] = f"{ancestor} missing\n".encode()
            failures.append(ancestor)
            return replace(done, raw=b"".join(records))
        return done

    monkeypatch.setattr(git_reader.RealRepo, "try_run", missing_once)
    reader = git_reader.RevisionReader.open("HEAD", start=git_repo)
    with pytest.raises(GitUnavailable, match=f"unavailable tree {ancestor}"):
        reader.tree().read("entries/parameter/hold.yml")
    assert reader.tree().read("entries/parameter/hold.yml") == expected


def mutate_ancestor_reply(raw, fault, objects):
    hold = bytes.fromhex(objects["entries/parameter/hold.yml"])
    parameter = bytes.fromhex(objects["entries/parameter"])
    changes = {
        "symlink": (b"100644 hold.yml\0", b"120000 hold.yml\0"),
        "omitted": (b"100644 hold.yml\0" + hold, b""),
        "unavailable": (hold, bytes(20)),
        "directory-symlink": (b"40000 parameter\0", b"120000 parameter\0"),
        "directory-omitted": (b"40000 parameter\0" + parameter, b""),
        "directory-redirect": (parameter, bytes.fromhex(objects["entries/actor"])),
    }
    if fault not in changes:
        return raw
    records = batch_records(raw)
    target = objects["entries"] if fault.startswith("directory-") else objects["entries/parameter"]
    for index, record in enumerate(records):
        header, _, content = record.partition(b"\n")
        oid, kind, size = header.split()
        if oid.decode() != target or kind != b"tree":
            continue
        before, after = changes[fault]
        content = content[: int(size)]
        assert before in content
        content = content.replace(before, after, 1)
        records[index] = oid + b" tree " + str(len(content)).encode() + b"\n" + content + b"\n"
    return b"".join(records)


@pytest.mark.parametrize(
    "fault", ["symlink", "omitted", "unavailable", "listing-blob", "directory-symlink", "directory-omitted", "directory-redirect"]
)
def test_reads_resolve_authoritative_ancestor_entries(git_repo, monkeypatch, capsys, fault):
    """ogy-8uky, Astra B1: Parsed ancestors supply every component's mode and id, even when discovery disagrees."""
    root = git_repo / "entries"
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
    sha = commit(git_repo, "authoritative ancestor entries")
    repository = git_reader.RealRepo(git_repo, ambient=os.environ)
    objects = {
        path: repository.run(git_repo, "rev-parse", f"HEAD:{path}").out.strip()
        for path in (
            "entries",
            "entries/parameter",
            "entries/actor",
            "entries/parameter/hold.yml",
            "entries/actor/clerk.yml",
        )
    }
    assert run(["check", str(root), "--rev", "HEAD", "--repo", str(git_repo)]) == 0
    expected = capsys.readouterr()
    original = git_reader.RealRepo.try_run

    def corrupt(self, cwd, *args, **kwargs):
        done = original(self, cwd, *args, **kwargs)
        if "ls-tree" in args and "-r" in args and fault == "listing-blob":
            before = f"{objects['entries/parameter/hold.yml']}\tentries/parameter/hold.yml\0".encode()
            after = f"{objects['entries/actor/clerk.yml']}\tentries/parameter/hold.yml\0".encode()
            assert before in done.raw
            return replace(done, raw=done.raw.replace(before, after, 1))
        if args == ("cat-file", "--batch") and b" tree " in done.raw.split(b"\n", 1)[0]:
            return replace(done, raw=mutate_ancestor_reply(done.raw, fault, objects))
        return done

    monkeypatch.setattr(git_reader.RealRepo, "try_run", corrupt)
    code = run(["check", str(root), "--rev", "HEAD", "--repo", str(git_repo)])
    output = capsys.readouterr()
    if fault == "listing-blob":
        assert (code, output) == (0, expected)
    else:
        assert code == 3
        assert output.err.startswith("R1 ")
        if "symlink" in fault:
            assert f"not a regular blob (mode 120000) at requested revision HEAD (commit {sha})" in output.err
        elif fault == "unavailable":
            assert f"git cat-file: unavailable blob {'0' * 40}" in output.err
        else:
            assert "snapshot file unavailable: entries/parameter/hold.yml" in output.err


def test_literal_root_listing_retains_malformed_immediate_paths(git_repo, monkeypatch, capsys):
    """ogy-8uky, Astra B2: A malformed immediate root name cannot be reinterpreted as a recursive path."""
    root = git_repo / "entries"
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
    sha = commit(git_repo, "literal root validation")
    original = git_reader.RealRepo.try_run

    def corrupt(self, cwd, *args, **kwargs):
        done = original(self, cwd, *args, **kwargs)
        if "ls-tree" in args:
            row = f"100644 blob {'1' * 40}\tghost/unused.txt\0".encode()
            return replace(done, raw=done.raw + row)
        return done

    monkeypatch.setattr(git_reader.RealRepo, "try_run", corrupt)
    assert run(["check", str(root), "--rev", "HEAD", "--repo", str(git_repo)]) == 3
    output = capsys.readouterr().err
    assert output.startswith("R1 ")
    assert f"git: malformed entry name in tree {sha}" in output


def test_reads_authoritative_subtree_absent_from_recursive_listing(git_repo, monkeypatch):
    """ogy-8uky: An authoritative child absent from recursive enumeration supplies the file bytes."""
    root = git_repo / "entries"
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
    commit(git_repo, "unlisted authoritative child")
    repository = git_reader.RealRepo(git_repo, ambient=os.environ)
    old = repository.run(git_repo, "rev-parse", "HEAD:entries/parameter").out.strip()
    owner = repository.run(git_repo, "rev-parse", "HEAD:entries").out.strip()
    content = any_yaml.load_plain((root / "parameter/hold.yml").read_text(encoding="utf-8"))
    assert isinstance(content, dict)
    content["value"] = 5
    blob = repository.run(git_repo, "hash-object", "-w", "--stdin", stdin=any_yaml.dump(content)).out.strip()
    child = repository.run(git_repo, "mktree", stdin=f"100644 blob {blob}\thold.yml\n").out.strip()
    original = git_reader.RealRepo.try_run

    def redirect(self, cwd, *args, **kwargs):
        done = original(self, cwd, *args, **kwargs)
        if args == ("cat-file", "--batch"):
            records = batch_records(done.raw)
            for index, record in enumerate(records):
                if record.startswith(f"{owner} tree ".encode()):
                    records[index] = record.replace(bytes.fromhex(old), bytes.fromhex(child), 1)
            return replace(done, raw=b"".join(records))
        return done

    monkeypatch.setattr(git_reader.RealRepo, "try_run", redirect)
    reader = git_reader.RevisionReader.open("HEAD", start=git_repo)
    for _ in range(2):
        raw = reader.tree().read("entries/parameter/hold.yml")
        assert raw is not None
        data = any_yaml.load_plain(raw.decode("utf-8"))
        assert isinstance(data, dict) and data["value"] == 5


@pytest.mark.parametrize("damage", ["forged", "duplicate", "swapped", "reordered"])
def test_blob_replies_keep_validated_object_identity(committed_shop, monkeypatch, capsys, damage):
    """ogy-8uky, Astra B: Forged ids fail R1; valid reordered replies retain their path association."""
    original = git_reader.RealRepo.try_run

    def corrupt(self, cwd, *args, **kwargs):
        done = original(self, cwd, *args, **kwargs)
        if args == ("cat-file", "--batch") and b" blob " in done.raw.split(b"\n", 1)[0]:
            records = batch_records(done.raw)
            first, second = (record.split(b" ", 1)[0] for record in records[:2])
            if damage == "forged":
                records[0] = records[0].replace(first, b"1" * len(first), 1)
            elif damage == "duplicate":
                records[1] = records[1].replace(second, first, 1)
            elif damage == "swapped":
                records[0] = records[0].replace(first, second, 1)
                records[1] = records[1].replace(second, first, 1)
            else:
                records[0], records[1] = records[1], records[0]
            return replace(done, raw=b"".join(records))
        return done

    monkeypatch.setattr(git_reader.RealRepo, "try_run", corrupt)
    assert run(["check", "tests/fixtures/v3/pet-shop/entries", "--rev", "HEAD"]) == (0 if damage == "reordered" else 3)
    captured = capsys.readouterr()
    output = captured.out if damage == "reordered" else captured.err
    if damage != "reordered":
        assert output.startswith("R1 ")
    if damage in {"forged", "duplicate"}:
        assert "git cat-file: unexpected, duplicate or unavailable blob" in output


def test_empty_subtree_is_a_nonregular_file(git_repo):
    """ogy-8uky, Astra B: A committed empty subtree cannot be treated as a missing blob."""
    empty = run_git(git_repo, "mktree", stdin="", ambient=os.environ).strip()
    root = run_git(git_repo, "mktree", stdin=f"040000 tree {empty}\tdirectory.yml\n", ambient=os.environ).strip()
    commit_sha = run_git(git_repo, "commit-tree", root, "-m", "empty subtree", ambient=os.environ).strip()
    reader = git_reader.RevisionReader.open(commit_sha, start=git_repo)
    with pytest.raises(git_reader.NonRegularBlobError) as refused:
        reader.tree().read("directory.yml")
    assert str(refused.value) == (
        f"snapshot file directory.yml is not a regular blob (mode 040000) at requested revision {commit_sha} (commit {commit_sha})"
    )


@pytest.mark.parametrize("missing_first", [False, True])
def test_missing_blob_and_malformed_ancestor_keep_input_order(git_repo, monkeypatch, missing_first):
    """ogy-8uky: Ancestor errors stay deferred so an earlier unavailable blob retains precedence."""
    repository = git_reader.RealRepo(git_repo, ambient=os.environ)
    blob = repository.run(git_repo, "hash-object", "-w", "--stdin", stdin="saved").out.strip()
    empty = run_git(git_repo, "mktree", stdin="", ambient=os.environ).strip()
    raw = b"100644 entry.yml\0" + bytes.fromhex(blob) + (b"40000 duplicate\0" + bytes.fromhex(empty)) * 2
    broken = repository.run(
        git_repo, "hash-object", "-w", "--literally", "-t", "tree", "--stdin", stdin=raw.decode("utf-8", "surrogateescape")
    ).out.strip()
    root = run_git(git_repo, "mktree", stdin=f"040000 tree {broken}\tbad\n100644 blob {blob}\tfirst.yml\n", ambient=os.environ).strip()
    commit_sha = run_git(git_repo, "commit-tree", root, "-m", "competing corruption", ambient=os.environ).strip()
    reader = git_reader.RevisionReader.open(commit_sha, start=git_repo)
    original = git_reader.RealRepo.try_run

    def missing(self, cwd, *args, **kwargs):
        if args == ("cat-file", "--batch") and kwargs["stdin"] == blob + "\n":
            return Done(0, f"{blob} missing\n".encode(), "")
        return original(self, cwd, *args, **kwargs)

    monkeypatch.setattr(git_reader.RealRepo, "try_run", missing)
    paths = ["first.yml", "bad/entry.yml"] if missing_first else ["bad/entry.yml", "first.yml"]
    with pytest.raises(GitUnavailable) as refused:
        reader.tree().read_many(paths)
    assert str(refused.value) == (
        f"git cat-file: unavailable blob {blob}" if missing_first else f"git: malformed entry name in tree {broken}"
    )


@pytest.mark.parametrize("damage", ["duplicate-empty", "noncanonical-mode"])
def test_malformed_ancestor_tree_keeps_main_integrity_refusal(git_repo, monkeypatch, capsys, damage):
    """ogy-8uky, Astra B: Duplicate empty trees and modes normalized by ls-tree retain main's raw-tree validation."""
    root = git_repo / "entries"
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
    commit(git_repo, "ancestor fixture")
    empty = run_git(git_repo, "mktree", stdin="", ambient=os.environ).strip()
    tree = run_git(git_repo, "rev-parse", "HEAD:entries", ambient=os.environ).strip()
    repository = git_reader.RealRepo(git_repo, ambient=os.environ)
    raw = repository.run(git_repo, "cat-file", "tree", tree).raw
    extra = (b"40000 duplicate\0" + bytes.fromhex(empty)) * 2 if damage == "duplicate-empty" else b"100664 odd\0" + bytes.fromhex(empty)
    broken = repository.run(
        git_repo, "hash-object", "-w", "--literally", "-t", "tree", "--stdin", stdin=(raw + extra).decode("utf-8", "surrogateescape")
    ).out.strip()
    top = run_git(git_repo, "mktree", stdin=f"040000 tree {broken}\tentries\n", ambient=os.environ).strip()
    commit_sha = run_git(git_repo, "commit-tree", top, "-m", "duplicate empty subtrees", ambient=os.environ).strip()
    monkeypatch.chdir(git_repo)
    assert run(["check", str(root), "--rev", commit_sha]) == 3
    output = capsys.readouterr().err
    assert output.startswith("R1 ")
    diagnostic = "malformed entry name in tree" if damage == "duplicate-empty" else "malformed tree entry in"
    assert f"git: {diagnostic} {broken}" in output


@pytest.mark.parametrize("replacement", ["commit", "tree", "blob"])
def test_replacement_objects_cannot_change_explicit_snapshots(git_repo, monkeypatch, replacement):
    """ogy-kmhq, ogy-ss29 D1: Real replacement refs cannot rewrite a selected snapshot."""
    monkeypatch.chdir(git_repo)
    monkeypatch.delenv("GIT_NO_REPLACE_OBJECTS", raising=False)
    root = git_repo / "entries"
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
    path = root / "parameter/hold.yml"
    original = commit(git_repo, "original policy")
    data = any_yaml.load_plain(path.read_text())
    assert isinstance(data, dict) and data["value"] == 3
    data["value"] = 5
    any_yaml.replace(path, data)
    changed = commit(git_repo, "replacement policy")
    suffix = {"commit": "", "tree": "^{tree}", "blob": ":entries/parameter/hold.yml"}[replacement]
    objects = [run_git(git_repo, "rev-parse", revision + suffix, ambient=os.environ).strip() for revision in (original, changed)]
    run_git(git_repo, "replace", *objects, ambient=os.environ)
    forged = any_yaml.load_plain(run_git(git_repo, "show", f"{original}:entries/parameter/hold.yml", ambient=os.environ))
    assert isinstance(forged, dict) and forged["value"] == 5
    snapshot = load(root, revision=original)
    assert not snapshot.errors
    assert snapshot.entries["parameter/hold"].value("value") == 3
    assert "GIT_NO_REPLACE_OBJECTS" not in os.environ


def test_revision_check_retains_main_pet_shop_call_count(committed_shop, monkeypatch, capsys):
    """ogy-8uky: The extra entries tree adds one call to the original twelve-call budget."""
    calls = _spawned(monkeypatch)
    batches = blob_batches(monkeypatch)
    assert run(["check", "tests/fixtures/v3/pet-shop/entries", "--rev", "HEAD"]) == 0
    assert "snapshot:" in capsys.readouterr().out
    assert_snapshot_calls(calls, batches, 13)


@pytest.mark.parametrize("homes", [(), ("product/shop",), ("product/shop", "product/other"), tuple(f"product/area-{n}" for n in range(48))])
def test_revision_check_batches_ledgers_without_calls_per_area(git_repo, monkeypatch, capsys, homes):
    """ogy-8uky: Zero, one, two and many area ledgers retain main's call counts and one blob batch."""
    root = git_repo / "tests/fixtures/v3/pet-shop/entries"
    copytree(Path(__file__).parents[1] / "fixtures/v3/pet-shop/entries", root)
    for home in homes:
        name = f"former-{home.rsplit('/', 1)[-1]}"
        retain_loss(root, name, {"kind": "term", "id": name, "area": home.rsplit("/", 1)[-1]})
    if homes:
        reused = f"former-{homes[0].rsplit('/', 1)[-1]}"
        any_yaml.replace(root / f"term/{reused}.yml", {"kind": "term", "id": reused, "area": "shop", "says": "Reused id."})
    commit(git_repo, "batched area ledgers")
    monkeypatch.chdir(git_repo)
    calls = _spawned(monkeypatch)
    batches = blob_batches(monkeypatch)
    assert run(["check", str(root), "--rev", "HEAD"]) == (3 if homes else 0)
    captured = capsys.readouterr()
    output = captured.err if homes else captured.out
    assert "snapshot:" in output
    assert ("reserved" in output) is bool(homes)
    assert_snapshot_calls(calls, batches, 13 + bool(homes))
    assert {str(git_reader.blob_sha(path.read_bytes())) for path in root.glob("history/*/*.yml")} <= set(batches[0])


@pytest.mark.parametrize("name", ["back\\slash.yml", "new\nline.yml", "x" * 256 + ".yml"])
def test_revision_check_refuses_shelf_unsafe_entry_paths(committed_shop, monkeypatch, capsys, name):
    """Historical entry names inherit shelf's refusals, including names no checkout can hold."""
    original = git_reader.RealRepo.try_run

    def tree_with_unsafe_entry(self, cwd, *args, **kwargs):
        done = original(self, cwd, *args, **kwargs)
        if args[0] == "ls-tree":
            meta = next(row.partition(b"\t")[0] for row in done.raw.split(b"\0") if row.startswith(b"100644 blob "))
            row = meta + b"\t" + f"tests/fixtures/v3/pet-shop/entries/area/{name}".encode() + b"\0"
            return replace(done, raw=done.raw + row)
        return done

    monkeypatch.setattr(git_reader.RealRepo, "try_run", tree_with_unsafe_entry)
    assert run(["check", "tests/fixtures/v3/pet-shop/entries", "--rev", "HEAD"]) == 3
    output = capsys.readouterr().err
    assert output.startswith("R1 ")
    assert unsafe_repo_path(f"tests/fixtures/v3/pet-shop/entries/area/{name}") in output


@pytest.mark.parametrize("unsafe_first", [False, True])
def test_unsafe_path_wins_over_competing_mode_refusal(git_repo, monkeypatch, unsafe_first):
    """ogy-8uky: All names are validated before any mode refusal, regardless of input order."""
    (git_repo / "regular.yml").write_text("saved")
    (git_repo / "link.yml").symlink_to("regular.yml")
    unsafe = "new\nline.yml"
    (git_repo / unsafe).write_text("unsafe")
    commit(git_repo, "competing refusals")
    reader = git_reader.RevisionReader.open("HEAD", start=git_repo)
    paths = [unsafe, "link.yml"] if unsafe_first else ["link.yml", unsafe]
    calls = _spawned(monkeypatch)
    with pytest.raises(ValueError) as refused:
        reader.tree().read_many(paths)
    assert str(refused.value) == unsafe_repo_path(unsafe)
    assert not any(args[0] == "cat-file" for args in calls)


@pytest.mark.parametrize(
    "path,mode", [("regular.yml", None), ("missing.yml", None), ("directory.yml", "040000"), ("link.yml/child", "120000")]
)
def test_regular_reader_keeps_missing_and_directory_semantics(git_repo, path, mode):
    """ogy-8uky: Recursive metadata distinguishes absent paths from directories and non-tree ancestors."""
    (git_repo / "regular.yml").write_bytes(b"saved")
    (git_repo / "directory.yml").mkdir()
    (git_repo / "directory.yml/child").write_text("child")
    (git_repo / "link.yml").symlink_to("regular.yml")
    commit(git_repo, "regular reader metadata")
    reader = git_reader.RevisionReader.open("HEAD", start=git_repo)
    tree = reader.tree()
    if mode is None:
        assert tree.read(path) == (b"saved" if path == "regular.yml" else None)
    else:
        with pytest.raises(git_reader.NonRegularBlobError) as refused:
            tree.read(path)
        assert str(refused.value) == (
            f"snapshot file {path} is not a regular blob (mode {mode}) at requested revision HEAD (commit {reader.commit})"
        )


@pytest.mark.parametrize("mode_first", [False, True])
def test_missing_blob_and_mode_refusals_keep_input_order(git_repo, monkeypatch, mode_first):
    """ogy-8uky: An unavailable listed blob keeps GitUnavailable wording and competes in input order."""
    (git_repo / "entries").mkdir()
    (git_repo / "entries/regular.yml").write_text("saved")
    (git_repo / "link.yml").symlink_to("entries/regular.yml")
    commit(git_repo, "missing blob and mode")
    reader = git_reader.RevisionReader.open("HEAD", start=git_repo)
    tree = reader.tree()
    sha = tree.files["entries/regular.yml"][1]
    original = git_reader.RealRepo.try_run

    def missing(self, cwd, *args, **kwargs):
        if args == ("cat-file", "--batch") and str(sha) in kwargs["stdin"].splitlines():
            names = kwargs["stdin"].splitlines()
            assert len(names) == 1
            return Done(0, f"{names[0]} missing\n".encode(), "")
        return original(self, cwd, *args, **kwargs)

    monkeypatch.setattr(git_reader.RealRepo, "try_run", missing)
    paths = ["link.yml", "entries/regular.yml"] if mode_first else ["entries/regular.yml", "link.yml"]
    error = git_reader.NonRegularBlobError if mode_first else GitUnavailable
    expected = (
        f"snapshot file link.yml is not a regular blob (mode 120000) at requested revision HEAD (commit {reader.commit})"
        if mode_first
        else f"git cat-file: unavailable blob {sha}"
    )
    with pytest.raises(error) as refused:
        tree.read_many(paths)
    assert str(refused.value) == expected

    if not mode_first:
        # The same infrastructure error is exposed unchanged through the public CLI.
        snapshot = load(git_repo / "entries", revision="HEAD", repository=git_repo)
        assert snapshot.errors[0].text == expected


def test_revision_inspection_refuses_cwd_inside_git_directory(git_repo, monkeypatch):
    """ogy-az1i: An absolute snapshot target cannot bypass checkout discovery from .git."""
    entry = git_repo / "entries/area/constitution.yml"
    entry.parent.mkdir(parents=True)
    entry.write_text("kind: area\nid: constitution\narea: constitution\n")
    (git_repo / "guide.md").write_text("# Saved\n")
    commit(git_repo, "inspection from metadata")
    monkeypatch.chdir(git_repo / ".git")
    snapshot = load(git_repo / "entries", revision="HEAD")
    assert not snapshot.entries
    assert len(snapshot.errors) == 1
    assert "must be run in a work tree" in snapshot.errors[0].text


def test_revision_snapshot_accepts_256_byte_repository_path(git_repo, monkeypatch):
    """ogy-az1i: Snapshot entry reads retain main's acceptance beyond the source path limit."""
    suffix = "entries/area/constitution.yml"
    prefix = "x" * (256 - len(suffix) - 1)
    entry = git_repo / prefix / suffix
    assert len(entry.relative_to(git_repo).as_posix().encode()) == 256
    entry.parent.mkdir(parents=True)
    entry.write_text("kind: area\nid: constitution\narea: constitution\n")
    sha = commit(git_repo, "long snapshot path")
    monkeypatch.chdir(git_repo)
    snapshot = load(entry.parent.parent, revision="HEAD")
    assert not snapshot.errors
    assert "area/constitution" in snapshot.entries
    assert snapshot.context.revision == sha


GIT_RECEIVERS = {"repository", "repo", "real_repo", "git", "gp", "git_porcelain"}  # `.run` on these is a Git call; any other `.run` is not


def git_access(source):
    forbidden = {"git_porcelain", "subprocess", "git", "pygit2", "dulwich"}
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names if alias.name.split(".")[0] in forbidden)
        elif isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] in forbidden:
            yield node.module
        elif isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            if name.endswith((".system", ".popen", ".run_git", ".try_git", ".try_run")) or (
                name.endswith(".run") and name.split(".")[0] in GIT_RECEIVERS
            ):
                yield name
            if any(
                isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value.split(".")[0] in forbidden
                for arg in ast.walk(node)
            ):
                yield name


def test_git_access_stays_in_adapter():
    """ogy-az1i: Every v3 Git read and raw access belongs to one adapter; the staging module imports the library to stage, no more."""
    adapter = Path("src/ogy/storage/git_reader.py")
    staging = Path("src/ogy/write/staging.py")
    violations = {str(path): list(git_access(path.read_text())) for path in Path("src/ogy").rglob("*.py") if path != adapter}
    assert set(violations.pop(str(staging))) <= {"git_porcelain"}
    assert not {name: calls for name, calls in violations.items() if calls}


@pytest.mark.parametrize(
    "source",
    [
        "import git_porcelain as gp",
        "from git_porcelain import RealRepo",
        "import subprocess as sp",
        "os.system('git show HEAD')",
        "capture(['git', 'show', 'HEAD'])",
        "repository.try_run(root, 'show', 'HEAD')",
        "repository.run(root, 'show', 'HEAD')",
        "__import__('git_porcelain')",
    ],
)
def test_git_access_guard_detects_bypasses(source):
    assert list(git_access(source))


@pytest.mark.parametrize("source", ["self.run(args)", "module.run(argv)", "runner.run()"])
def test_git_access_guard_lets_an_ordinary_run_method_pass(source):
    assert not list(git_access(source))


@pytest.mark.parametrize("mode", ["100644", "100755", "120000"])
def test_snapshot_reads_regular_committed_files_in_whitespace_root(git_repo, monkeypatch, mode):
    """ogy-az1i: Real Git modes and whitespace inside a root retain main's behavior."""
    root = git_repo.rename(git_repo.with_name(f"{git_repo.name} with spaces"))
    monkeypatch.chdir(root)
    entry = root / "entries/area/constitution.yml"
    entry.parent.mkdir(parents=True)
    entry.write_text("kind: area\nid: constitution\narea: constitution\n")
    guide = root / "guide.md"
    guide.write_text("# Saved\n")
    if mode == "120000":
        target = root / "target"
        entry.rename(target)
        entry.symlink_to(target)
        guide.unlink()
        guide.symlink_to(target)
    elif mode == "100755":
        entry.chmod(0o755)
        guide.chmod(0o755)
    sha = commit(root, "inspection modes")
    nested = root / "nested"
    nested.mkdir()
    monkeypatch.chdir(nested)
    snapshot = load(entry.parent.parent, revision=sha)
    if mode == "120000":
        assert snapshot.errors and "not a regular blob" in snapshot.errors[0].text
    else:
        assert not snapshot.errors
        assert "area/constitution" in snapshot.entries
    assert snapshot.context.revision == sha
    assert run_git(root, "rev-parse", "HEAD", ambient=os.environ).strip() == sha


@pytest.mark.parametrize("qualified", [False, True])
@pytest.mark.parametrize("location", ["inside", "outside", "explicit", "alias"])
def test_head_removal_evidence_is_checked_before_preview_and_between_cli_calls(git_repo, monkeypatch, capsys, *, qualified, location):
    """Finding 12 uses real immutable Git reads, independent of the caller's directory."""
    root = git_repo / "base" / "entries"
    seed(root)
    before = {"kind": "flow", "id": "draft", "area": "work", "steps": [{"id": "old"}]}
    after = {"kind": "flow", "id": "draft", "area": "work"} if qualified else None
    retain_loss(root, "retired", before, after)
    commit(git_repo, "removal evidence")
    if location == "alias":
        alias = git_repo / "alias"
        alias.symlink_to(root, target_is_directory=True)
        root = alias
    monkeypatch.chdir(git_repo if location != "outside" else git_repo.parent)
    options = ["--repo", str(git_repo)] if location == "explicit" else []
    batch = git_repo / "batch.yml"
    any_yaml.replace(batch, {"members": [], "inspection": {}})
    assert run(["check", str(root), *options]) == 0
    assert run(["put", str(root), "--file", str(batch), "--preview", *options]) == 0
    for path in root.glob("history/*/*.yml"):
        path.unlink()
    assert run(["put", str(root), "--file", str(batch), "--preview", *options]) == 3
    assert run(["check", str(root), *options]) == 3
    assert run(["put", str(root), "--file", str(batch), *options]) == 3
    assert "HEAD" in capsys.readouterr().err


@pytest.mark.parametrize("qualified", [False, True])
@pytest.mark.parametrize("caller", ["inner", "outer", "explicit-outer"])
def test_nested_base_uses_its_own_committed_removal_evidence(tmp_path, monkeypatch, capsys, *, qualified, caller):
    outer, inner = tmp_path, tmp_path / "inner"
    root = inner / "entries"
    seed(root)
    old = {"kind": "term", "id": "draft", "area": "work", "facts": {"old": {"says": "Old."}}}
    after = {"kind": "term", "id": "draft", "area": "work"} if qualified else None
    retain_loss(root, "retired", old, after)
    committed = {p.relative_to(inner).as_posix(): p.read_bytes() for p in root.glob("history/events/*.yml")}

    def discover(start, **_kwargs):
        return inner if Path(start).resolve().is_relative_to(inner) else outer

    def revision(_revision, *, targets=(), start=None):
        owner = discover(start)
        blobs = committed if owner == inner else {}
        tree = SimpleNamespace(files=dict.fromkeys(blobs, ("100644", "a" * 40)), read_many=lambda names: {n: blobs[n] for n in names})
        return SimpleNamespace(root=owner, tree=lambda: tree)

    monkeypatch.setattr(git_reader, "repository_root", discover)
    monkeypatch.setattr(snapshot_module, "repository_root", discover)
    monkeypatch.setattr(verb_run, "repository_root", discover)
    monkeypatch.setattr(git_reader.RevisionReader, "open", revision)
    monkeypatch.chdir(inner if caller == "inner" else outer)
    options = ["--repo", str(outer)] if caller == "explicit-outer" else []
    batch = tmp_path / "batch.yml"
    any_yaml.replace(batch, {"members": [], "inspection": {}})
    assert run(["check", str(root), *options]) == 0
    for path in root.glob("history/*/*.yml"):
        path.unlink()
    assert run(["check", str(root), *options]) == 3
    assert run(["put", str(root), "--file", str(batch), "--preview", *options]) == 3
    assert run(["put", str(root), "--file", str(batch), *options]) == 3
    assert "HEAD" in capsys.readouterr().err
