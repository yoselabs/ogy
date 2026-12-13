"""C1c inspects committed sources independently of structural readiness."""

import os
from pathlib import Path
from types import SimpleNamespace

import any_yaml
import pytest
from git_porcelain import MissingRevision, NotRegularFile, Sha, Tree, run_git
from tests.conftest import commit

from ogy.v3.cli import check, run
from ogy.v3.snapshot import load

REVISION = "a" * 40


def source_fixture(root, sources):
    for address, fields in {
        "area/shop": {},
        "pain/delay": {"src": sources},
        "actor/clerk": {},
        "flow/work": {
            "says": "Finish the work.",
            "because": ["pain/delay"],
            "entries": [{"id": "start", "kind": "start", "source": "actor/clerk"}],
            "steps": [
                {
                    "id": "finish",
                    "who": "actor/clerk",
                    "does": "Finish work.",
                    "outcomes": [{"id": "done", "label": "Finished.", "to": {"complete": "Done."}}],
                }
            ],
        },
    }.items():
        kind, identity = address.split("/")
        path = root / f"{address}.yml"
        path.parent.mkdir(parents=True, exist_ok=True)
        any_yaml.replace(path, {"id": identity, "kind": kind, "area": "shop", **fields})


@pytest.fixture
def committed_sources(tmp_path, monkeypatch):
    files = {"guide.md": b"# Saved\n\n## Duplicate\n\n## Duplicate\n", "script.py": b"pass\n", "bad.md": b"\xff"}
    modes = {path: ("100644", Sha("b" * 40)) for path in files}
    reads = []

    def read(path):
        reads.append(path)
        return files.get(path)

    tree = Tree(Sha(REVISION), lambda: modes, read)

    class Repository:
        def __init__(self, path, *, ambient, env):
            assert path == tmp_path
            assert env == {"GIT_NO_REPLACE_OBJECTS": "1"}

        def run(self, cwd, *args, pin):
            assert cwd == tmp_path
            assert args == ("rev-parse", "--show-toplevel") and pin is False
            return SimpleNamespace(out=str(tmp_path))

        def try_run(self, *args):
            return SimpleNamespace(rc=1)

        def commit(self, revision):
            if revision == "c" * 40:
                message = "not available"
                raise MissingRevision(message)
            assert revision in {REVISION, REVISION[:7]}
            return Sha(REVISION)

        def tree(self, revision):
            assert revision == REVISION
            return tree

        def read_regular_many(self, revision, paths):
            assert revision == REVISION
            for path in paths:
                if path in modes and modes[path][0] not in {"100644", "100755"}:
                    raise NotRegularFile(path, revision, revision, modes[path][0])
            return tree.read_many(paths)

    # Discovery and reads must never depend on the source location's checkout path.
    monkeypatch.setattr("ogy.v3.git_reader.RealRepo", Repository)
    monkeypatch.chdir(tmp_path)
    return files, modes, reads, Repository


@pytest.mark.parametrize(
    "source,field,diagnostic",
    [
        ({}, "revision", "unknown revision"),
        ({"revision": "unknown"}, "revision", "unknown revision"),
        ({"revision": "HEAD"}, "revision", "immutable commit"),
        ({"revision": "."}, "revision", "immutable commit"),
        ({"revision": "c" * 40, "location": "guide.md"}, "revision", "unavailable revision"),
        ({"revision": REVISION}, "location", "missing location"),
        ({"revision": REVISION, "location": "gone.md"}, "location", "missing location"),
        ({"revision": REVISION, "location": "guide.md#gone"}, "location", "missing anchor"),
        ({"revision": REVISION, "location": "guide.md#"}, "location", "missing anchor"),
        ({"revision": REVISION, "location": "bad.md#saved"}, "location", "cannot inspect"),
    ],
)
@pytest.mark.usefixtures("committed_sources")
def test_source_holes_block_observation_alone(tmp_path, capsys, source, field, diagnostic):
    """Given a source hole, plain check reports C1c while a structural claim remains ready."""
    root = tmp_path / "entries"
    source_fixture(root, [source])
    findings = check(load(root))
    assert len(findings) == 1
    finding = findings[0]
    assert finding.check == "C1c" and finding.category == "observation"
    assert finding.subject == "pain/delay" and finding.field_path == f"src[0].{field}"
    assert diagnostic in finding.text
    assert run(["check", str(root)]) == 0
    capsys.readouterr()
    assert run(["check", str(root), "--ready", "flow/work"]) == 0
    assert "C1c pain/delay" in capsys.readouterr().out


@pytest.mark.parametrize("location", ["guide.md", "guide.md#saved", "guide.md#duplicate-1", "script.py#lines:1-1"])
def test_source_inspection_ignores_checkout_changes_and_symlinks(tmp_path, committed_sources, location):
    """Given a committed location, working-copy replacement, deletion and symlinks cannot change it."""
    root = tmp_path / "entries"
    source_fixture(root, [{"revision": REVISION[:7], "location": location}])
    target = tmp_path / location.split("#")[0]
    target.symlink_to(tmp_path / "absent")
    assert not check(load(root))
    target.unlink()
    assert not check(load(root))
    target.write_text("# Different\n")
    assert not check(load(root))


@pytest.mark.parametrize(
    "location",
    [
        "../guide.md",
        "/guide.md",
        ".git/config",
        "nested/.git/config",
        "nested/../guide.md",
        ".GIT/config",
        ".g\u200bit/config",
        "git~1/config",
        ".git./config",
        ".git:stream",
        "C:/guide.md",
        ".env",
        ".ssh/config",
        ".aws/config",
    ],
)
def test_unsafe_source_locations_are_not_read(tmp_path, committed_sources, location):
    root = tmp_path / "entries"
    source_fixture(root, [{"revision": REVISION, "location": location}])
    findings = check(load(root))
    assert len(findings) == 1 and findings[0].check == "C1c"
    assert not committed_sources[2]


@pytest.mark.parametrize("mode", ["120000", "160000"])
def test_committed_symlinks_and_submodules_are_not_sources(tmp_path, committed_sources, mode):
    files, modes, reads, _ = committed_sources
    files["link.md"] = b"guide.md"
    modes["link.md"] = (mode, Sha("b" * 40))
    root = tmp_path / "entries"
    source_fixture(root, [{"revision": REVISION, "location": "link.md"}])
    assert check(load(root))[0].check == "C1c"
    assert not reads


@pytest.mark.parametrize("failure", ["tree", "read", "discovery", "hex-ref"])
def test_source_read_failures_never_fall_back_to_checkout(tmp_path, monkeypatch, committed_sources, failure):
    _, _, reads, repository = committed_sources
    root = tmp_path / "entries"
    source_fixture(root, [{"revision": REVISION, "location": "guide.md#saved"}])
    (tmp_path / "guide.md").write_text("# Saved\n")
    if failure == "tree":
        monkeypatch.setattr(repository, "tree", lambda self, revision: None)
    elif failure == "read":
        committed_sources[0]["guide.md"] = None
    elif failure == "hex-ref":
        monkeypatch.setattr(repository, "commit", lambda self, revision: Sha("d" * 40))
    else:

        def unavailable(*args, **kwargs):
            message = "repository unavailable"
            raise OSError(message)

        monkeypatch.setattr(repository, "run", unavailable)
    findings = check(load(root))
    assert len(findings) == 1 and findings[0].check == "C1c"
    if failure != "read":
        assert not reads


def test_source_discovery_ignores_checkout_directory_symlink(tmp_path, committed_sources):
    files, modes, reads, _ = committed_sources
    files["elsewhere/guide.md"] = b"# Saved\n"
    modes["elsewhere/guide.md"] = ("100644", Sha("b" * 40))
    (tmp_path / "elsewhere").symlink_to(tmp_path / "absent-repository", target_is_directory=True)
    root = tmp_path / "entries"
    source_fixture(root, [{"revision": REVISION, "location": "elsewhere/guide.md#saved"}])
    assert not check(load(root))
    assert reads == ["elsewhere/guide.md"]


@pytest.mark.parametrize("location", [".github/workflows/test.yml", ".gitignore", ".gitattributes", ".gitmodules"])
def test_git_prefixed_source_names_are_inspected(tmp_path, committed_sources, location):
    """ogy-kmhq: ordinary Git configuration and workflow files are valid sources."""
    files, modes, reads, _ = committed_sources
    files[location] = b"saved content\n"
    modes[location] = ("100644", Sha("b" * 40))
    root = tmp_path / "entries"
    source_fixture(root, [{"revision": REVISION, "location": location}])
    assert not check(load(root))
    assert reads == [location]


def test_long_source_path_with_short_segments_is_observed(tmp_path, committed_sources):
    """ogy-rkai: Given a 302-byte source path, check observes its committed anchor."""
    location = "/".join(["x" * 48] * 6 + ["guide.md"])
    assert len(location.encode()) == 302
    assert all(len(part.encode()) < 255 for part in location.split("/"))
    files, modes, reads, _ = committed_sources
    files[location] = b"# Saved\n"
    modes[location] = ("100644", Sha("b" * 40))
    root = tmp_path / "entries"
    source_fixture(root, [{"revision": REVISION, "location": f"{location}#saved"}])
    assert not check(load(root))
    assert reads == [location]


def test_long_source_path_is_read_from_real_git(repo, monkeypatch):
    """ogy-rkai: Given a committed 302-byte path, check reads Git after checkout deletion."""
    monkeypatch.chdir(repo)
    location = "/".join(["x" * 48] * 6 + ["guide.md"])
    assert len(location.encode()) == 302
    guide = repo / location
    guide.parent.mkdir(parents=True)
    guide.write_text("# Saved\n")
    revision = commit(repo, "long source path")
    guide.unlink()
    root = repo / "entries"
    source_fixture(root, [{"revision": revision, "location": f"{location}#saved"}])
    assert not check(load(root))
    source_fixture(root, [{"revision": revision, "location": f"{location}#missing"}])
    findings = check(load(root))
    assert len(findings) == 1 and findings[0].check == "C1c"
    assert "missing anchor" in findings[0].text


@pytest.mark.parametrize("replacement", ["commit", "tree", "blob"])
def test_replacement_objects_cannot_certify_sources_or_change_snapshots(repo, monkeypatch, replacement):
    """ogy-kmhq: observations and --rev inspect original objects despite replacement refs."""
    monkeypatch.chdir(repo)
    monkeypatch.delenv("GIT_NO_REPLACE_OBJECTS", raising=False)
    root = repo / "entries"
    source_fixture(root, [])
    pain = root / "pain/delay.yml"
    any_yaml.replace(pain, {"id": "delay", "kind": "pain", "area": "shop", "says": "Original."})
    guide = repo / "guide.md"
    guide.write_text("# Saved\n")
    original = commit(repo, "original source")
    guide.write_text("# Forged\n")
    any_yaml.replace(pain, {"id": "delay", "kind": "pain", "area": "shop", "says": "Replacement."})
    changed = commit(repo, "replacement source")
    suffix = {"commit": "", "tree": "^{tree}", "blob": ":guide.md"}[replacement]
    objects = [run_git(repo, "rev-parse", revision + suffix, ambient=os.environ).strip() for revision in (original, changed)]
    if replacement == "blob":
        entries = [
            run_git(repo, "rev-parse", revision + ":entries/pain/delay.yml", ambient=os.environ).strip() for revision in (original, changed)
        ]
        run_git(repo, "replace", *entries, ambient=os.environ)
    run_git(repo, "replace", *objects, ambient=os.environ)
    # The fixture really exposes the forged anchor through ordinary shelf reads.
    assert run_git(repo, "show", f"{original}:guide.md", ambient=os.environ) == "# Forged\n"
    source_fixture(root, [{"revision": original, "location": "guide.md#forged"}])
    findings = check(load(root))
    assert len(findings) == 1 and findings[0].check == "C1c"
    assert "missing anchor" in findings[0].text
    source_fixture(root, [{"revision": original, "location": "guide.md#saved"}])
    assert not check(load(root))
    snapshot = load(root, revision=original)
    assert not snapshot.errors
    assert snapshot.entries["pain/delay"].text("says") == "Original."
    assert "GIT_NO_REPLACE_OBJECTS" not in os.environ


def test_option_sources_use_full_check_and_parent_difference(tmp_path, committed_sources):
    root = tmp_path / "entries"
    source_fixture(root, [{"revision": "unknown", "location": "guide.md"}])
    path = root / "decision/inspect.yml"
    path.parent.mkdir()
    any_yaml.replace(
        path,
        {
            "id": "inspect",
            "kind": "decision",
            "area": "shop",
            "because": ["pain/delay"],
            "options": [
                {"id": "same", "sets": {"pain/delay": {"says": "Wording."}}},
                {"id": "missing", "sets": {"pain/delay": {"src": [{"revision": REVISION, "location": "gone.md"}]}}},
            ],
        },
    )
    findings = check(load(root))
    assert {(f.subject, f.field_path) for f in findings} == {
        ("pain/delay", "src[0].revision"),
        ("decision/inspect#options/missing/pain/delay", "src[0].location"),
    }
    assert all(f.category == "observation" for f in findings)


def test_t1_adds_one_observation_per_unknown_revision_preserving_existing_identities():
    snapshot = load(Path("evals/T1-capture/sol/entries"))
    findings = check(snapshot)
    observations = [f for f in findings if f.check == "C1c"]
    expected = {(address, f"src[{i}].revision") for address, entry in snapshot.entries.items() for i, _ in enumerate(entry.records("src"))}
    assert len(observations) == 45
    assert {(f.subject, f.field_path) for f in observations} == expected
    for entry in snapshot.entries.values():
        entry.drop("src")
    baseline = check(snapshot)
    assert len(baseline) == 51
    assert {f.identity for f in findings if f.check != "C1c"} == {f.identity for f in baseline}
