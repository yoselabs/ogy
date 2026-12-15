"""Publication obstruction and restoration failures (ogy-108i)."""

import errno
import gc
import os
import tempfile
from copy import deepcopy
from multiprocessing import get_context
from pathlib import Path
from shutil import copy2, copytree

import any_yaml
import pytest
from tests.test_v3_history import event
from tests.test_v3_writer import contents, creates, edit
from tests.v3_records import fixture_event, record_answer

from ogy.v3 import mutations, publication, publication_recovery, writer
from ogy.v3.candidates import reviewed_history
from ogy.v3.inspections import fingerprint
from ogy.v3.model import record_data
from ogy.v3.publication import publish
from ogy.v3.snapshot import base_path, load
from ogy.v3.storage import read_baseline
from ogy.v3.writer import save_batch
lazy from ogy.v3.model import Value


class InterruptedStream:
    """Put a real partial write on disk before the uncatchable stop."""

    def __init__(self, stream, boundary):
        self.stream, self.boundary = stream, boundary

    def __enter__(self):
        self.stream.__enter__()
        return self

    def __exit__(self, *args):
        return self.stream.__exit__(*args)

    def __getattr__(self, name):
        return getattr(self.stream, name)

    def write(self, data):
        split = max(1, len(data) // 2)
        written = self.stream.write(data[:split])
        self.stream.flush()
        self.boundary("write", self.stream.fileno())
        return written + self.stream.write(data[split:])


def publication_boundaries(root, stop, connection):
    """Observe file creation, partial writes and every durable recovery operation."""
    journal = publication_recovery.journal_path(root)
    boundaries = []

    def boundary(kind, target, dir_fd=None):
        if isinstance(target, int):
            target = Path(f"/proc/self/fd/{target}").readlink()
        path = Path(target)
        if dir_fd is not None and not path.is_absolute():
            path = Path(f"/proc/self/fd/{dir_fd}").readlink() / path
        if not (
            path.is_relative_to(root)
            or path == base_path(root)
            or (path.parent == base_path(root).parent and path.name.startswith(f".{base_path(root).name}."))
            or path == journal
            or (path.parent == journal.parent and path.name.startswith(f".{journal.name}."))
        ):
            return
        boundaries.append((kind, str(path)))
        if len(boundaries) == stop:
            connection.send(boundaries)
            os._exit(73)

    def wrap(original, kind, target_index=0):
        def operation(*args, **kwargs):
            result = original(*args, **kwargs)
            boundary(kind, args[target_index], kwargs.get("dir_fd"))
            return result

        return operation

    mkstemp, fdopen = tempfile.mkstemp, os.fdopen

    def temporary(*args, **kwargs):
        descriptor, path = mkstemp(*args, **kwargs)
        boundary("temporary", path)
        return descriptor, path

    def opening(fd, *args, **kwargs):
        return InterruptedStream(fdopen(fd, *args, **kwargs), boundary)

    patch = pytest.MonkeyPatch()
    patch.setattr(tempfile, "mkstemp", temporary)
    patch.setattr(os, "fdopen", opening)
    for name in ("replace", "link", "unlink", "chmod", "fchmod", "fsync", "rmdir"):
        setattr(os, name, wrap(getattr(os, name), name, 1 if name in {"replace", "link"} else 0))
    return boundaries


def interrupted_publication(root, events, content, stop, connection, *, recovering=False):
    boundaries = publication_boundaries(root, stop, connection)
    if recovering:
        assert not load(root).errors
    else:
        baseline = read_baseline(root)
        batch: Value = {
            "members": [
                {"address": "actor/helper", "create": {"area": "work"}},
                {"address": "term/obsolete", "withdraw": {"reason": "Retire draft."}},
            ],
            "inspection": {
                "absent": ["actor/helper"],
                "targets": [{"address": "term/obsolete", "seen": fingerprint(record_data(baseline.snapshot.entries["term/obsolete"]))}],
            },
        }
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(mutations, "new_event", lambda data: ("withdrawal", fixture_event(data, "withdrawal")))
            result = save_batch(root, baseline, batch, events=events, content=content)
        assert result.can_save, [(f.check, f.text) for f in result.findings]
    connection.send(boundaries)
    os._exit(0)


def run_interruption(root, events, content, stop=0, *, recovering=False):
    context = get_context("spawn")
    parent, child = context.Pipe(duplex=False)
    process = context.Process(target=interrupted_publication, args=(root, events, content, stop, child), kwargs={"recovering": recovering})
    try:
        process.start()
        child.close()
        assert parent.poll(30), "publication process did not report its boundaries"
        boundaries = parent.recv()
        process.join(30)
        assert not process.is_alive(), "publication process did not reach its boundary"
        assert process.exitcode in (0, 73), process.exitcode
        return process.exitcode, boundaries
    finally:
        if process.is_alive():
            process.kill()
            process.join(5)
        parent.close()
        child.close()


def copy_base(source, target):
    copytree(source, target)
    if source.name == "entries":
        copy2(base_path(source), base_path(target))


def publication_fixture(root):
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    any_yaml.replace(
        root / "parameter/duration.yml",
        {
            "kind": "parameter",
            "id": "duration",
            "area": "work",
            "value": 417,
            "unit": "days",
            "because": ["pain/need"],
        },
    )
    any_yaml.replace(root / "pain/need.yml", {"kind": "pain", "id": "need", "area": "work", "says": "Need a policy."})
    any_yaml.replace(root / "term/new.yml", {"kind": "term", "id": "new", "area": "work", "says": "Original term."})
    any_yaml.replace(root / "term/obsolete.yml", {"kind": "term", "id": "obsolete", "area": "work", "says": "Old draft."})
    for identity, sets in {
        "duration-policy": {"parameter/duration": {"value": 3}},
        "term-policy": {"term/new": {"says": "Retained new term."}},
    }.items():
        any_yaml.replace(
            root / f"decision/{identity}.yml",
            {
                "kind": "decision",
                "id": identity,
                "area": "work",
                "because": ["pain/need"],
                "options": [{"id": "apply", "sets": sets}],
            },
        )
    baseline = read_baseline(root)
    reviewed = deepcopy(baseline.snapshot)
    events: dict[str, Value] = {
        identity: record_data(record_answer(reviewed, f"decision/{identity}", "apply", identity=identity))
        for identity in ("duration-policy", "term-policy")
    }
    content: dict[str, Value] = {key: record_data(value) for key, value in reviewed.history.content.items()}
    return baseline, events, content


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_kill_at_every_publication_boundary_preserves_complete_answer_batch(tmp_path, layout):
    """ogy-qalc: partial writes and replacements recover atomically; clean exit commits."""
    template = tmp_path / "template" / layout
    baseline, events, content = publication_fixture(template)
    control = tmp_path / "control" / layout
    copy_base(template, control)
    status, trace = run_interruption(control, events, content)
    assert status == 0 and not publication_recovery.journal_path(control).exists()
    completed = load(control)
    assert not completed.errors and len(reviewed_history(completed)) == 2
    assert completed.entries["parameter/duration"].value("value") == 3
    assert "actor/helper" in completed.entries
    assert "term/obsolete" not in completed.entries
    assert any(entry.value("value") == 417 for entry in completed.history.content.values())
    assert all(
        answer.text("said") == "Use the selected option."
        for answer in completed.history.events.values()
        if answer.text("operation") == "answer"
    )
    expected = publication.candidate_meaning(completed)
    original = publication.candidate_meaning(baseline.snapshot)
    assert {"temporary", "write", "replace", "link", "unlink"} <= {kind for kind, _ in trace}
    envelope = base_path(control)
    assert {"temporary", "write"} <= {
        kind for kind, path in trace if Path(path).parent == envelope.parent and Path(path).name.startswith(f".{envelope.name}.")
    }
    for stop in range(1, len(trace) + 1):
        root = tmp_path / f"publication-{stop}" / layout
        copy_base(template, root)
        status, stopped = run_interruption(root, events, content, stop)
        assert status == 73 and len(stopped) == stop
        assert [kind for kind, _ in stopped] == [kind for kind, _ in trace[:stop]]
        unrelated = []
        kind, path = stopped[-1]
        if kind in {"temporary", "write"} and Path(path).parent == root / "actor":
            unrelated = [root / "actor/notes.txt", root / "actor/.helper.yml.unrelated.tmp"]
            for item in unrelated:
                item.write_bytes(b"Unrelated content stays intact.")
        reopened = load(root)
        assert not reopened.errors, reopened.errors
        assert publication.candidate_meaning(reopened) in (original, expected)
        assert not publication_recovery.journal_path(root).exists()
        assert all(item.read_bytes() == b"Unrelated content stays intact." for item in unrelated)


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_kill_at_every_recovery_boundary_finishes_the_original_rollback(tmp_path, layout):
    """ogy-qalc: every recovery mutation, including recovery's partial writes, is restartable."""
    template = tmp_path / "template" / layout
    baseline, events, content = publication_fixture(template)
    control = tmp_path / "control" / layout
    copy_base(template, control)
    status, publication_trace = run_interruption(control, events, content)
    assert status == 0
    stop_before_commit = next(
        index - 1
        for index, (kind, path) in enumerate(publication_trace, start=1)
        if kind == "unlink" and Path(path).parent.name.startswith(".ogy-v3-owned-") and Path(path).name[0].isdigit()
    )
    checkpoint = tmp_path / "checkpoint" / layout
    copy_base(template, checkpoint)
    assert run_interruption(checkpoint, events, content, stop_before_commit)[0] == 73
    assert publication_recovery.journal_path(checkpoint).exists()
    status, recovery_trace = run_interruption(checkpoint, events, content, recovering=True)
    assert status == 0 and not publication_recovery.journal_path(checkpoint).exists()
    original = publication.candidate_meaning(baseline.snapshot)
    assert publication.candidate_meaning(load(checkpoint)) == original
    assert {"temporary", "write", "replace", "unlink", "chmod", "rmdir"} <= {kind for kind, _ in recovery_trace}
    for stop in range(1, len(recovery_trace) + 1):
        root = tmp_path / f"recovery-{stop}" / layout
        copy_base(template, root)
        assert run_interruption(root, events, content, stop_before_commit)[0] == 73
        status, stopped = run_interruption(root, events, content, stop, recovering=True)
        assert status == 73 and len(stopped) == stop
        assert [kind for kind, _ in stopped] == [kind for kind, _ in recovery_trace[:stop]]
        reopened = load(root)
        assert not reopened.errors, reopened.errors
        assert publication.candidate_meaning(reopened) == original
        assert not publication_recovery.journal_path(root).exists()


def exception_leaves(error):
    if isinstance(error, BaseExceptionGroup):
        return [leaf for member in error.exceptions for leaf in exception_leaves(member)]
    return [error]


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("phase", ["locked-read", "verification"])
@pytest.mark.parametrize("failure", [errno.EIO, errno.EACCES])
@pytest.mark.parametrize("document", ["entry", "envelope"])
def test_persistent_read_failure_preserves_exact_base(tmp_path, monkeypatch, *, layout, phase, failure, document):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    target = root / "parameter/duration.yml" if document == "entry" else base_path(root)
    if document == "envelope":
        target.write_text("# Original envelope.\nformat: ogy-v3\nconstitution: area/work\n", encoding="utf-8")
    else:
        target.write_bytes(b"# Original formatting.\n" + target.read_bytes())
    target.chmod(0o640)
    baseline = read_baseline(root)
    before = contents(tmp_path)
    original_read, original_acquire, original_verify = Path.read_bytes, writer.acquire, writer.reload_candidate
    active, failures, exceptions = [], [], []
    result = None

    def acquire(*args):
        if phase == "locked-read":
            active.append(True)
        return original_acquire(*args)

    def verify(*args, **kwargs):
        active.append(True)
        return original_verify(*args, **kwargs)

    def read(path):
        if active and path == target:
            failures.append(True)
            raise OSError(failure, "injected persistent destination read failure", str(path))
        return original_read(path)

    with monkeypatch.context() as patch:
        patch.setattr(writer, "acquire", acquire)
        patch.setattr(writer, "reload_candidate", verify)
        patch.setattr(Path, "read_bytes", read)
        try:
            result = save_batch(root, baseline, edit(baseline.snapshot, 3))
        except BaseExceptionGroup as error:
            exceptions.append(error)
    assert contents(tmp_path) == before
    assert len(failures) >= (2 if phase == "verification" else 1)
    assert not exceptions
    assert result is not None and not result.can_save
    assert any(finding.check == "R1" for finding in result.findings)
    assert load(root).context.constitution == baseline.snapshot.context.constitution


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("persistent", [False, True])
@pytest.mark.parametrize("first_failure", ["cleanup", "verification"])
def test_staging_cleanup_retries_and_keeps_the_original_exception(tmp_path, monkeypatch, layout, persistent, *, first_failure):
    """ogy-9vnv: private staging cleanup shares the bounded witness retry and reports retained paths."""
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    before = contents(tmp_path)
    original_cleanup = publication.tempfile.TemporaryDirectory.cleanup
    original_read = publication.load_locked
    directories, attempts, faults = {}, {}, []
    verification_fault = RuntimeError("injected staging verification failure")

    def cleanup(temporary):
        if Path(temporary.name).name.startswith(".ogy-v3-candidate-"):
            directories[temporary.name] = temporary
            attempts[temporary.name] = attempts.get(temporary.name, 0) + 1
            if persistent or not faults:
                fault = OSError(errno.EIO, f"injected staging cleanup failure {len(faults)}")
                faults.append(fault)
                raise fault
        return original_cleanup(temporary)

    def verify(path, *args, **kwargs):
        result = original_read(path, *args, **kwargs)
        if path != root:
            raise verification_fault
        return result

    with monkeypatch.context() as patch:
        patch.setattr(publication.tempfile.TemporaryDirectory, "cleanup", cleanup)
        if first_failure == "verification":
            patch.setattr(publication, "load_locked", verify)
        with pytest.raises(Exception) as caught:
            save_batch(root, baseline, edit(baseline.snapshot, 3))
    try:
        original = faults[0] if first_failure == "cleanup" else verification_fault
        assert any(leaf is original for leaf in exception_leaves(caught.value))
        assert directories and all(not Path(name).is_relative_to(root) for name in directories)
        assert all(count == 2 for count in attempts.values())
        assert contents(tmp_path) == before
        if persistent:
            assert isinstance(caught.value, BaseExceptionGroup)
            assert all(name in str(caught.value) for name in directories)
            notes = "\n".join(note for leaf in exception_leaves(caught.value) for note in getattr(leaf, "__notes__", []))
            assert all(Path(name).exists() and name in notes for name in directories)
        else:
            assert caught.value is original
            assert all(not Path(name).exists() for name in directories)
    finally:
        for temporary in directories.values():
            original_cleanup(temporary)


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("missing_error", [FileNotFoundError, NotADirectoryError])
@pytest.mark.parametrize(
    "operation,constitution",
    [
        ("withdraw", "area/constitution"),
        ("edit", "area/constitution"),
        ("unchanged", "area/constitution"),
        ("envelope", "area/work"),
        ("envelope", "area/constitution"),
    ],
)
def test_snapshot_known_file_cannot_prepare_an_absent_before_image(
    tmp_path, monkeypatch, layout, missing_error, *, operation, constitution
):
    """ogy-br09, ogy-9fk1, ogy-obrp: reader knowledge protects entries and the mutable envelope."""
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    target = root / ("area/work.yml" if operation == "unchanged" else "parameter/duration.yml")
    if operation == "envelope":
        target = base_path(root)
        target.write_text(
            "# Keep the exact envelope bytes.\n" + any_yaml.dump({"format": "ogy-v3", "constitution": constitution}), encoding="utf-8"
        )
    target.chmod(0o640)
    baseline = read_baseline(root)
    before = contents(tmp_path)
    original_stat, original_lstat = Path.stat, Path.lstat
    original_publish, original_replace, original_unlink = writer.publish, publication.any_yaml.replace, Path.unlink
    active, verified, modified = False, [], []

    def inspect(original, path, *args, **kwargs):
        if active and not modified and path == target:
            raise missing_error(errno.ENOENT if missing_error is FileNotFoundError else errno.ENOTDIR, "injected false absence", str(path))
        return original(path, *args, **kwargs)

    def replace(path, value):
        if active:
            modified.append(path)
        return original_replace(path, value)

    def unlink(path, *args, **kwargs):
        if active:
            modified.append(path)
        return original_unlink(path, *args, **kwargs)

    def publishing(root, changes, removed, _verify, **kwargs):
        nonlocal active
        active = True

        def fail_verification():
            verified.append(True)
            message = "injected final verification failure"
            raise ValueError(message)

        return original_publish(root, changes, removed, fail_verification, **kwargs)

    batch: Value = {
        "members": [{"address": "parameter/duration", "withdraw": {"reason": "Retire draft."}}],
        "inspection": {
            "targets": [
                {"address": "parameter/duration", "seen": fingerprint(record_data(baseline.snapshot.entries["parameter/duration"]))}
            ]
        },
    }
    if operation != "withdraw":
        batch = edit(baseline.snapshot, 3)
    with monkeypatch.context() as patch:
        patch.setattr(Path, "stat", lambda path, *args, **kwargs: inspect(original_stat, path, *args, **kwargs))
        patch.setattr(Path, "lstat", lambda path, *args, **kwargs: inspect(original_lstat, path, *args, **kwargs))
        patch.setattr(Path, "unlink", unlink)
        patch.setattr(publication.any_yaml, "replace", replace)
        patch.setattr(writer, "publish", publishing)
        result = save_batch(root, baseline, batch)
    assert contents(tmp_path) == before
    assert load(root).context.constitution == baseline.snapshot.context.constitution
    assert not verified and not modified
    assert result.snapshot is None and any(f.check == "R1" and str(target) in f.text for f in result.findings)


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_snapshot_required_before_images_still_allow_genuine_creation(tmp_path, layout):
    """ogy-9fk1: absent new entries remain creatable alongside known mutable entries."""
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    batch: Value = {
        "members": [{"address": "term/new", "create": {"area": "work", "says": "Fresh."}}],
        "inspection": {"absent": ["term/new"]},
    }
    result = save_batch(root, baseline, batch)
    assert result.can_save, result.findings
    loaded = load(root)
    assert loaded.entries["term/new"].text("says") == "Fresh."
    assert loaded.entries["parameter/duration"].value("value") == 5


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("existing", [False, True])
def test_genuinely_absent_envelope_is_created(tmp_path, layout, existing):
    """ogy-obrp: a default context does not imply that an envelope was observed."""
    root = tmp_path / layout
    if existing:
        assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
        base_path(root).unlink()
    baseline = read_baseline(root, bootstrap=not existing)
    assert not base_path(root).exists()
    result = save_batch(root, baseline, edit(baseline.snapshot, 3) if existing else creates())
    assert result.can_save, result.findings
    assert base_path(root).is_file()
    loaded = load(root)
    assert loaded.context.constitution == "area/constitution"
    assert loaded.entries["parameter/duration"].value("value") == (3 if existing else 5)


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("existing", [False, True])
@pytest.mark.parametrize("persistent", [False, True])
@pytest.mark.parametrize("first_failure", ["cleanup", "verification"])
def test_witness_cleanup_retries_owned_directories_and_preserves_original_failure(
    tmp_path, monkeypatch, layout, existing, persistent, *, first_failure
):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    if existing:
        baseline = read_baseline(root)
        ref = fingerprint(record_data(baseline.snapshot.entries["area/work"]))
        seed = event("put", {"area/work": ref}, {"area/work": ref})
        assert save_batch(root, baseline, {"members": [], "inspection": {}}, events={"seed": seed}).can_save
        (root / "history/content").mkdir()
    baseline = read_baseline(root)
    five = record_data(baseline.snapshot.entries["parameter/duration"])
    transition = event("put", {"parameter/duration": fingerprint(five)}, {"parameter/duration": fingerprint({**five, "value": 3})})
    before = contents(tmp_path)
    original, failures = os.unlink, []
    fault = OSError(errno.EIO, "injected witness removal failure")
    verification_fault = RuntimeError("injected final verification failure")
    original_read, original_cleanup = publication.load_locked, publication.tempfile.TemporaryDirectory.cleanup
    attempts = {}
    failed_directories = set()

    def cleanup(temporary):
        if Path(temporary.name).name.startswith(".ogy-v3-owned-"):
            attempts[temporary.name] = attempts.get(temporary.name, 0) + 1
        try:
            return original_cleanup(temporary)
        except OSError:
            failed_directories.add(temporary.name)
            raise

    def verify(path, *args, **kwargs):
        snapshot = original_read(path, *args, **kwargs)
        if path == root:
            raise verification_fault
        return snapshot

    def unlink(path, *args, **kwargs):
        if Path(path).name == "0.tmp" and (persistent or not failures):
            failures.append(True)
            raise fault
        return original(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(os, "unlink", unlink)
        patch.setattr(publication.tempfile.TemporaryDirectory, "cleanup", cleanup)
        if first_failure == "verification":
            patch.setattr(publication, "load_locked", verify)
        # Match the contract without fixing the topology of independently failing cleanups.
        with pytest.raises(Exception, match=r"injected .*failure|publication failed|could not remove private") as caught:
            save_batch(root, baseline, edit(baseline.snapshot, 3), events={"changed": transition})
    original_fault = fault if first_failure == "cleanup" else verification_fault
    assert any(leaf is original_fault for leaf in exception_leaves(caught.value))
    if persistent:
        assert isinstance(caught.value, BaseExceptionGroup) and len(failures) >= 2
        assert failed_directories and all(attempts[name] == 2 for name in failed_directories)
        assert all(count <= 2 for count in attempts.values())
    else:
        assert contents(tmp_path) == before
        assert caught.value is original_fault and max(attempts.values()) == 2


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_file_ancestor_refuses_before_any_publication(tmp_path, monkeypatch, layout):
    root = tmp_path / layout
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    (root / "term").write_text("An ordinary file.", encoding="utf-8")
    baseline = read_baseline(root)
    batch = edit(baseline.snapshot, 3)
    assert isinstance(batch, dict) and isinstance(batch["members"], list) and isinstance(batch["inspection"], dict)
    batch["members"].append({"address": "term/new", "create": {"area": "work"}})
    batch["inspection"]["absent"] = ["term/new"]
    before = contents(tmp_path)
    original = writer.any_yaml.replace
    published = []

    def observe(path, value):
        if path.is_relative_to(root) or path == root.parent / "base.yml":
            published.append(path)
        original(path, value)

    monkeypatch.setattr(writer.any_yaml, "replace", observe)
    try:
        result = save_batch(root, baseline, batch)
    except OSError:
        pass
    else:
        assert not result.can_save
    assert published == []
    assert contents(tmp_path) == before
    assert load(root).entries["parameter/duration"].value("value") == 5


@pytest.mark.parametrize("order", [False, True])
def test_rollback_restores_independent_paths_after_one_restore_fails(tmp_path, monkeypatch, *, order):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    before = contents(tmp_path)
    changes: dict[Path, Value] = {root / "area/work.yml": {"changed": True}, root / "parameter/duration.yml": {"changed": True}}
    if order:
        changes = dict(reversed(list(changes.items())))
    original = publication_recovery.atomic_write_bytes

    def restore(path, content):
        if path == root / "area/work.yml":
            message = "injected restoration failure"
            raise OSError(message)
        original(path, content)

    def fail():
        message = "injected publication failure"
        raise RuntimeError(message)

    monkeypatch.setattr(publication_recovery, "atomic_write_bytes", restore)
    with pytest.RaisesGroup(RuntimeError, OSError):
        publish(root, changes, set(), fail)
    assert contents(tmp_path)["entries/parameter/duration.yml"] == before["entries/parameter/duration.yml"]


def test_staging_stays_outside_entries_even_when_tmpdir_is_inside(tmp_path, monkeypatch):
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    monkeypatch.setenv("TMPDIR", str(root))
    monkeypatch.setattr(publication.tempfile, "tempdir", str(root))
    original = publication.tempfile.TemporaryDirectory
    staged = []

    def observe(*args, **kwargs):
        directory = original(*args, **kwargs)
        staged.append(Path(directory.name))
        return directory

    monkeypatch.setattr(publication.tempfile, "TemporaryDirectory", observe)
    assert save_batch(root, baseline, edit(baseline.snapshot, 3)).can_save
    assert staged and all(not path.is_relative_to(root) for path in staged)
    assert all(not path.exists() for path in staged)


def test_rollback_does_not_unlink_a_destination_that_could_not_exist(tmp_path, monkeypatch):
    root = tmp_path / "entries"
    root.mkdir()
    (root / "term").write_text("Not a directory.", encoding="utf-8")
    calls = []
    original = Path.unlink

    def observe(path, *args, **kwargs):
        calls.append(path)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", observe)
    publication_recovery.restore_path(root / "term/new.yml", None)
    assert calls == []


def test_direct_base_with_read_only_parent_remains_writable(tmp_path):
    parent = tmp_path / "parent"
    root = parent / "facts"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    baseline = read_baseline(root)
    parent.chmod(0o500)
    try:
        assert save_batch(root, baseline, edit(baseline.snapshot, 3)).can_save
    finally:
        parent.chmod(0o700)


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("directory", ["parameter", "parameter/deeper"])
@pytest.mark.parametrize("outside", [False, True])
def test_symlink_directory_refuses_before_undo_or_live_writes(tmp_path, layout, directory, outside):
    """ogy-fb2wl: discovery and publication share the same directory boundary."""
    root = tmp_path / "a" / layout
    root.mkdir(parents=True)
    target = tmp_path / "b" if outside else root / "ordinary"
    target.mkdir()
    destination = root / directory
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.symlink_to(target, target_is_directory=True)
    live = target / "duration.yml"
    live.write_bytes(b"value: 417\n")
    before = contents(tmp_path)
    with pytest.raises(publication.ReloadRefusedError, match=r"symlink|outside"):
        publish(root, {destination / live.name: {"value": 3}}, set(), lambda: load(root))
    assert contents(tmp_path) == before
    assert not publication_recovery.journal_path(root).exists()


@pytest.mark.parametrize("layout", ["entries", "facts"])
def test_outside_publication_path_is_refused_before_capture(tmp_path, layout):
    """ogy-fb2wl: lexical parent components must never escape the canonical base."""
    root = tmp_path / "a" / layout
    root.mkdir(parents=True)
    target = root / ".." / ".." / "outside.yml"
    target.write_bytes(b"value: 417\n")
    with pytest.raises(publication.ReloadRefusedError, match="outside"):
        publish(root, {target: {"value": 3}}, set(), lambda: load(root))
    assert target.read_bytes() == b"value: 417\n"
    assert not publication_recovery.journal_path(root).exists()


@pytest.mark.parametrize("layout", ["entries", "facts"])
@pytest.mark.parametrize("recovering", [False, True])
def test_redirected_rollback_preserves_other_bases_acknowledged_edit(tmp_path, layout, recovering):
    """ogy-fb2wl: neither interrupted nor concurrent rollback writes through a new directory link."""
    root, other = tmp_path / "a" / layout, tmp_path / "b" / layout
    _baseline, events, content = publication_fixture(root)
    assert save_batch(other, read_baseline(other, bootstrap=True), creates()).can_save

    def redirect():
        (root / "parameter").rename(root / "original-parameter")
        (root / "parameter").symlink_to(other / "parameter", target_is_directory=True)
        other_baseline = read_baseline(other)
        assert save_batch(other, other_baseline, edit(other_baseline.snapshot, 3)).can_save

    if recovering:
        control = tmp_path / "control" / layout
        copy_base(root, control)
        status, trace = run_interruption(control, events, content)
        assert status == 0
        stop = next(index for index, (kind, path) in enumerate(trace, 1) if kind == "replace" and Path(path).parent.name == "parameter")
        assert run_interruption(root, events, content, stop)[0] == 73
        redirect()
        with pytest.raises(publication.ReloadRefusedError, match="symlink"):
            publication_recovery.recover_publication(root)
    else:

        def fail():
            redirect()
            message = "injected concurrent rollback"
            raise ValueError(message)

        with pytest.RaisesGroup(ValueError, publication.ReloadRefusedError):
            publish(root, {root / "parameter/duration.yml": {"value": 9}}, set(), fail)
    assert load(other).entries["parameter/duration"].value("value") == 3
    assert publication_recovery.journal_path(root).exists()


def test_rejected_redirected_cleanup_never_deletes_implicitly(tmp_path):
    """ogy-fb2wl Astra 1: garbage collection cannot bypass the directory boundary check."""
    root = tmp_path / "facts"
    owner = root / "history/content"
    created = publication_recovery.ImmutableFiles({owner / "entry.yml"})
    created.prepare()
    name = Path(created.temporaries[0].name).name
    owner.rename(root / "original-content")
    other = tmp_path / "other"
    protected = other / name
    protected.mkdir(parents=True)
    protected_file = protected / "acknowledged.txt"
    protected_file.write_bytes(b"Keep the other directory.")
    owner.symlink_to(other, target_is_directory=True)
    message = "injected publication failure"
    original = RuntimeError(message)
    with pytest.RaisesGroup(RuntimeError, publication.ReloadRefusedError):
        publication_recovery.rollback(root, {}, set(), original, created)
    created.temporaries.clear()
    gc.collect()
    assert protected_file.read_bytes() == b"Keep the other directory."
