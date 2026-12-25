"""Byte ownership, strict journals and retryable recovery (ogy-d5grl)."""

import asyncio
import errno
import os
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from shutil import copy2
from typing import cast

import any_yaml
import atomic_io
import pytest
from content_digest import digest_bytes
from tests.adapters.test_v3_capture import displayed_fingerprint
from tests.events.test_v3_history import event
from tests.mcp_calls import refusal_of
from tests.write.test_v3_publication import copy_base
from tests.write.test_v3_writer import creates, edit

from ogy.adapters.cli import run
from ogy.adapters.mcp_server import build_v3
from ogy.entries.model import Record, Value, record_data
from ogy.events.history import History
from ogy.review.inspections import fingerprint
from ogy.storage import publication_journal as journal
from ogy.storage import publication_recovery as recovery
from ogy.storage.history_write import history_documents
from ogy.storage.snapshot import base_path, load
from ogy.storage.storage import read_baseline
from ogy.write import publication, writer
from ogy.write.writer import save_batch


def interrupted(root, changes, removed, verify, monkeypatch):
    def stop(*args):
        raise SystemExit(73)

    with monkeypatch.context() as patch:
        patch.setattr(publication, "rollback", stop)
        with pytest.raises(SystemExit):
            publication.publish(root, changes, removed, verify)


def failure():
    message = "injected verification failure"
    raise RuntimeError(message)


@pytest.mark.parametrize("operation", ["remove", "create", "delete", "empty", "create-empty"])
@pytest.mark.parametrize("surface", ["cli", "mcp"])
def test_independent_creation_recreation_and_deletion_are_kept(tmp_path, monkeypatch, capsys, *, operation, surface):
    """Given interrupted A, when B recreates, creates or deletes, reads keep and report B."""
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    target = root / "parameter/duration.yml"
    value = record_data(load(root).entries["parameter/duration"])
    if operation in {"create", "create-empty"}:
        target.unlink()
    changes = {} if operation == "remove" else {target: {**value, "value": 3}}
    removed = {target} if operation == "remove" else set()

    def independent():
        if operation in {"delete", "empty", "create-empty"}:
            target.unlink()
            if operation in {"empty", "create-empty"}:
                target.write_bytes(b"")
        else:
            any_yaml.replace(target, {**value, "value": 9})
        failure()

    interrupted(root, changes, removed, independent, monkeypatch)
    expected = target.read_bytes() if target.exists() else None
    if surface == "mcp" and operation in {"empty", "create-empty"}:
        code, output = 3, refusal_of(build_v3(), "show", {"address": "area/work", "directory": str(root)})
    elif surface == "cli":
        code = run(["show", "area/work", str(root)])
        captured = capsys.readouterr()
        output = captured.out + captured.err  # the recovery notice is the answer, or the refusal when the base is corrupt
    else:
        result = asyncio.run(build_v3().call_tool("show", {"address": "area/work", "directory": str(root)})).structured_content
        assert result is not None
        code, output = result["exit_code"], str(result["output"])
    # An empty file is independently corrupt, but the recovery notice must still reach stdout.
    assert code == (3 if operation in {"empty", "create-empty"} else 0)
    assert str(target) in output and "Recovery kept independent value" in output
    assert (target.read_bytes() if target.exists() else None) == expected
    assert not journal.journal_path(root).exists()
    if operation not in {"empty", "create-empty"}:
        assert not load(root).errors and not load(root).errors
        baseline = read_baseline(root)
        batch = (
            edit(baseline.snapshot, 8)
            if target.exists()
            else {
                "members": [{"address": "parameter/duration", "create": {"area": "work", "value": 8}}],
                "inspection": {"absent": ["parameter/duration"]},
            }
        )
        assert save_batch(root, baseline, batch).can_save


def test_unchanged_candidates_preserve_inode_time_and_independent_mode(tmp_path):
    """A byte-identical candidate creates no mutable undo work and performs no replacement."""
    root = tmp_path / "facts" / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    target = root / "parameter/duration.yml"
    target.chmod(0o640)
    original = target.stat()
    value = record_data(load(root).entries["parameter/duration"])

    # Verification must not invoke recovery while publication is pending.
    publication.publish(root, {target: value}, set(), lambda: verify_record(root, target))
    after = target.stat()
    assert (after.st_ino, after.st_mtime_ns, after.st_mode) == (original.st_ino, original.st_mtime_ns, original.st_mode)


def verify_record(root, target):
    record = journal.decode(journal.journal_path(root).read_bytes(), journal.journal_path(root))
    assert target not in record.mutable
    return publication.load_locked(root, recover=False)


def valid_record(root):
    target = root / "parameter/duration.yml"
    return journal.UndoRecord({target: journal.UndoImage((b"before", 0o640), digest_bytes(b"after", length=64))}, set(), set(), {}, set())


def corrupt_record(root, defect) -> Value:
    raw = cast("list[Value]", any_yaml.load_plain(journal.encode(valid_record(root)).decode()))
    body = raw[2]
    assert isinstance(body, dict)
    mutable = body["mutable"]
    assert isinstance(mutable, dict)
    name = next(iter(mutable))
    image = mutable[name]
    assert isinstance(image, dict)
    before = image["before"]
    assert isinstance(before, dict)
    if defect == "old":
        return {"before": {}, "missing": [], "planned": [], "witnesses": {}, "directories": []}
    if defect == "mapping":
        return {"version": 1, **body}
    if defect in {"version", "bool-version"}:
        raw[1] = True if defect == "bool-version" else 2
    elif defect == "body":
        raw[2] = []
    elif defect == "missing-field":
        del body["mutable"]
    elif defect == "extra-field":
        body["unknown"] = None
    else:
        corrupt_body(body, image, before, name, root, defect=defect)
    return raw


def corrupt_body(body: dict[str, Value], image: dict[str, Value], before: dict[str, Value], name: str, root: Path, *, defect: str):
    if defect in {"mode", "bool-mode", "bytes"}:
        before["bytes" if defect == "bytes" else "mode"] = "zz" if defect == "bytes" else (True if defect == "bool-mode" else "640")
    elif defect == "digest":
        image["after"] = "short"
    elif defect in {"after-missing", "before-missing"}:
        del image[defect.removesuffix("-missing")]
    elif defect in {"missing-list", "planned-list"}:
        body[defect.removesuffix("-list")] = {}
    elif defect == "witness":
        body["witnesses"] = {name: {"dev": 1}}
    elif defect == "directory":
        body["directories"] = [9]
    elif defect in {"relative", "escape"}:
        body["mutable"] = {"relative.yml" if defect == "relative" else str(root / ".." / "escape.yml"): image}
    elif defect == "duplicate":
        body["missing"] = [str(root), str(root)]


@pytest.mark.parametrize(
    "defect",
    [
        "old",
        "mapping",
        "version",
        "bool-version",
        "body",
        "missing-field",
        "extra-field",
        "mode",
        "bool-mode",
        "bytes",
        "digest",
        "after-missing",
        "before-missing",
        "missing-list",
        "planned-list",
        "witness",
        "directory",
        "relative",
        "escape",
        "duplicate",
    ],
)
def test_strict_journal_refuses_before_mutation(tmp_path, defect):
    """Missing or mistyped evidence refuses by journal name before changing any live bytes."""
    root = tmp_path / "facts" / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    raw = corrupt_record(root, defect)
    before = {path: path.read_bytes() for path in root.rglob("*.yml")}
    pending = journal.journal_path(root)
    pending.parent.mkdir(parents=True, exist_ok=True)
    any_yaml.replace(pending, raw)
    with pytest.raises(journal.ReloadRefusedError, match="written by an older ogy") as caught:
        recovery.recover_publication(root)
    assert str(pending) in str(caught.value)
    assert before == {path: path.read_bytes() for path in root.rglob("*.yml")}
    assert pending.exists()


def test_new_envelope_fails_the_old_decoder_mapping_guard(tmp_path):
    """Strict shape proves the old decoder refuses before its permissive child('before') lookup."""
    raw = any_yaml.load_plain(journal.encode(valid_record(tmp_path / "facts" / "entries")).decode())
    # Old production code raises ReloadRefusedError at this guard, before any mutation.
    assert isinstance(raw, list)
    assert not isinstance(raw, dict)


def test_retry_retires_resolved_paths_and_self_heals(tmp_path, monkeypatch):
    """A partial recovery retires B's value even if B later installs A's after-bytes."""
    root = tmp_path / "facts" / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    first, second = root / "parameter/duration.yml", root / "area/work.yml"
    before = second.read_bytes()
    after_first = {**record_data(load(root).entries["parameter/duration"]), "value": 3}

    def independent():
        any_yaml.replace(first, {**after_first, "value": 9})
        failure()

    interrupted(root, {first: after_first, second: {"changed": True}}, set(), independent, monkeypatch)
    read = Path.read_bytes

    def unreadable(path):
        if path == second:
            message = "temporary unreadable path"
            raise OSError(message)
        return read(path)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_bytes", unreadable)
        with pytest.raises(journal.ReloadRefusedError) as caught:
            recovery.recover_publication(root)
        assert str(second) in str(caught.value)
        assert isinstance(caught.value.__cause__, BaseExceptionGroup)
        record = journal.decode(journal.journal_path(root).read_bytes(), journal.journal_path(root))
        assert set(record.mutable) == {second}
    any_yaml.replace(first, after_first)
    assert recovery.recover_publication(root) == ()
    assert first.read_bytes() == any_yaml.dump(after_first).encode()
    assert second.read_bytes() == before
    assert recovery.recover_publication(root) == ()
    assert not journal.journal_path(root).exists()


def test_restored_mode_is_installed_before_replacement(tmp_path, monkeypatch):
    """A process stop immediately after the swap cannot leave restored bytes with temporary mode."""
    root = tmp_path / "facts" / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    target = root / "parameter/duration.yml"
    target.chmod(0o640)
    before = target.read_bytes()
    interrupted(root, {target: {"changed": True}}, set(), failure, monkeypatch)
    replace = atomic_io.os.replace
    modes = []

    def stop(source, destination):
        replace(source, destination)
        if destination == target:
            modes.append(target.stat().st_mode & 0o777)
            raise SystemExit(73)

    with monkeypatch.context() as patch:
        patch.setattr(atomic_io.os, "replace", stop)
        with pytest.raises(journal.ReloadRefusedError):
            recovery.recover_publication(root)
    assert modes == [0o640]
    assert target.read_bytes() == before
    assert recovery.recover_publication(root) == ()
    assert not load(root).errors


@pytest.mark.parametrize("invalid_live", [False, True])
def test_history_only_rollback_keeps_content_referenced_by_merged_event(tmp_path, monkeypatch, *, invalid_live):
    """A history-only publication journals; B's surviving event keeps shared retained content."""
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    historical: dict[str, Value] = {"kind": "parameter", "id": "old", "area": "work", "value": 417}
    ref = fingerprint(historical)
    data = event("put", {"parameter/old": ref}, {"parameter/old": ref})
    baseline = read_baseline(root)
    history = History({"owned": Record(data)}, {ref: Record(historical)})
    changes = history_documents(root, history)

    def merge():
        record = journal.decode(journal.journal_path(root).read_bytes(), journal.journal_path(root))
        assert not record.mutable and record.planned
        any_yaml.replace(root / "history/events/independent.yml", deepcopy(data))
        if invalid_live:
            (root / "parameter/old.yml").write_bytes(b"")
        failure()

    interrupted(root, changes, set(), merge, monkeypatch)
    reopened = load(root)
    if invalid_live:
        assert reopened.errors and not journal.journal_path(root).exists()
        assert (root / "history/content" / f"{ref}.yml").exists()
        (root / "parameter/old.yml").unlink()
        reopened = load(root)
    assert not reopened.errors
    assert set(reopened.history.events) == {"independent"}
    assert record_data(reopened.history.content[ref]) == historical
    assert not journal.journal_path(root).exists()
    assert save_batch(root, read_baseline(root), edit(baseline.snapshot, 8)).can_save


def test_changed_envelope_recovers_exact_bytes_and_mode(tmp_path, monkeypatch):
    """A changed envelope participates in the same after-image rollback as entries."""
    root = tmp_path / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    target = base_path(root)
    before = b"# Exact envelope formatting.\n" + target.read_bytes()
    target.write_bytes(before)
    target.chmod(0o640)
    interrupted(root, {target: {"format": "ogy-v3", "constitution": "area/work"}}, set(), failure, monkeypatch)
    record = journal.decode(journal.journal_path(root).read_bytes(), journal.journal_path(root))
    assert target in record.mutable
    assert record.mutable[target].after == digest_bytes(target.read_bytes(), length=64)
    assert not load(root).errors
    assert target.read_bytes() == before
    assert target.stat().st_mode & 0o777 == 0o640


def test_before_image_keeps_independent_permissions_and_metadata(tmp_path, monkeypatch):
    """An independent return to before-bytes keeps its inode, time and changed permissions."""
    root = tmp_path / "facts" / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    target = root / "parameter/duration.yml"
    target.chmod(0o640)
    before = target.read_bytes()

    def independent():
        target.write_bytes(before)
        target.chmod(0o600)
        failure()

    interrupted(root, {target: {"changed": True}}, set(), independent, monkeypatch)
    observed = target.stat()
    assert not load(root).errors
    restored = target.stat()
    assert (restored.st_ino, restored.st_mtime_ns, restored.st_mode) == (observed.st_ino, observed.st_mtime_ns, observed.st_mode)


def answer_hold(root, option, capsys):
    assert run(["review", str(root), "--cards", "decision/hold-policy"]) == 0
    seen = displayed_fingerprint(capsys.readouterr().out)
    return [
        "answer",
        str(root),
        "decision/hold-policy",
        option,
        "--seen",
        seen,
        "--by",
        "owner",
        "--said",
        "Choose the hold period.",
        "--where",
        "test:recovery",
    ]


def merged_answer_fixture(tmp_path, capsys):
    root, other = tmp_path / "a" / "entries", tmp_path / "b" / "entries"
    batch = tmp_path / "batch.yml"
    members = [
        {"address": "area/work", "create": {"area": "work", "says": "Work."}},
        {"address": "parameter/hold", "create": {"area": "work", "value": 5}},
        {
            "address": "decision/hold-policy",
            "create": {
                "area": "work",
                "options": [
                    {"id": name, "sets": {"parameter/hold": {"value": value}}} for name, value in [("long", 5), ("short", 3), ("middle", 7)]
                ],
            },
        },
    ]
    any_yaml.replace(batch, {"members": members, "inspection": {"absent": [m["address"] for m in members]}})
    assert run(["put", str(root), "--file", str(batch)]) == 0
    capsys.readouterr()
    assert run(answer_hold(root, "long", capsys)) == 0
    original = load(root)
    ref = fingerprint(record_data(original.entries["parameter/hold"]))
    # A base written before cited versions were filed while live: the next write files it, so both sides' writes share that file.
    (root / "history/content" / f"{ref}.yml").unlink()
    copy_base(root, other)
    before = {path.name for path in (other / "history/events").iterdir()}

    def merge():
        assert run(answer_hold(other, "middle", capsys)) == 0
        events = {path.name for path in (other / "history/events").iterdir()} - before
        for path in other.rglob("*.yml"):
            target = root / path.relative_to(other)
            if (path.parent.name == "content" and not target.exists()) or path.name in events or path == other / "parameter/hold.yml":
                target.parent.mkdir(parents=True, exist_ok=True)
                copy2(path, target)

    return root, ref, merge


def history_fault(patch, root, fault, probe):
    active, failures = [], []
    retained, scandir, read = recovery.retained_content, os.scandir, Path.read_bytes

    def fail(path):
        failures.append(path)
        raise OSError(fault, "injected history inspection failure", str(path))

    def inspect(root, path):
        active.append(True)
        try:
            return retained(root, path)
        finally:
            active.pop()

    def scan(path):
        if active and Path(path) == root / "history/events" and not failures and probe in {"open", "advance"}:
            if probe == "open":
                fail(path)
            return partial(path)
        return scandir(path)

    @contextmanager
    def partial(path):
        with scandir(path) as entries:

            def advance():
                yield next(entries)
                fail(path)

            yield advance()

    def unreadable(path):
        target = path.parent == root / "history/events" if probe == "event-read" else path == root / "parameter/hold.yml"
        if active and target and not failures and probe in {"event-read", "live-read"}:
            fail(path)
        return read(path)

    patch.setattr(recovery, "retained_content", inspect)
    patch.setattr(os, "scandir", scan)
    patch.setattr(Path, "read_bytes", unreadable)
    return failures


@pytest.mark.parametrize("fault", [errno.EIO, errno.EACCES])
@pytest.mark.parametrize("probe", ["open", "advance", "event-read", "live-read"])
@pytest.mark.parametrize("recovering", [False, True])
def test_history_enumeration_failure_preserves_merged_answer(tmp_path, monkeypatch, capsys, caplog, *, fault, probe, recovering):
    """ogy-d5grl: a failed cleanup read preserves shared content and undo until retry."""
    root, ref, merge = merged_answer_fixture(tmp_path, capsys)
    command = answer_hold(root, "short", capsys)

    def stop(*args):
        raise SystemExit(73)

    verify = writer.reload_candidate

    def merged_verify(path, *args, **kwargs):
        result = verify(path, *args, **kwargs)
        if path == root:
            with ThreadPoolExecutor(1) as other_loop:  # the merge runs a whole command, which needs a loop of its own
                other_loop.submit(merge).result()
            failure()
        return result

    with monkeypatch.context() as patch:
        failures = history_fault(patch, root, fault, probe)
        if recovering:
            with monkeypatch.context() as interrupt:
                interrupt.setattr(publication, "forget_undo", stop)
                with pytest.raises(SystemExit):
                    run(command)
            merge()
            assert run(["show", "parameter/hold", str(root)]) == 3
            output = capsys.readouterr().err
        else:
            patch.setattr(writer, "reload_candidate", merged_verify)
            assert run(command) == 1  # an untyped failure is logged with its trace id and leaves as exit 1
            (failed,) = [record for record in caplog.records if record.exc_info]
            assert isinstance(failed.exc_info[1], ExceptionGroup)
            output = str(failed.exc_info[1])
    assert (root / "history/content" / f"{ref}.yml").exists()
    pending = journal.journal_path(root)
    assert pending.exists()
    assert failures and str(failures[0]) in output
    assert not journal.decode(pending.read_bytes(), pending).mutable
    assert run(["show", "parameter/hold", str(root)]) == 0
    reopened = load(root)
    assert not reopened.errors and reopened.entries["parameter/hold"].value("value") == 7
    assert ref in reopened.history.content and not pending.exists()
    batch = tmp_path / "unrelated.yml"
    any_yaml.replace(
        batch,
        {
            "members": [{"address": "term/side", "create": {"area": "work", "says": "Independent."}}],
            "inspection": {"absent": ["term/side"]},
        },
    )
    assert run(["put", str(root), "--file", str(batch)]) == 0


@pytest.mark.parametrize("fault", [errno.EIO, errno.EACCES, errno.ENOTDIR])
@pytest.mark.parametrize("probe", ["journal-read", "journal-stat", "witness-stat", "preflight-stat", "private-cleanup"])
def test_recovery_inspection_failure_preserves_pending_work(tmp_path, monkeypatch, fault, probe):
    """ogy-d5grl: journal and inode inspection failures refuse by path, then retry."""
    root = tmp_path / "facts" / "entries"
    assert save_batch(root, read_baseline(root, bootstrap=True), creates()).can_save
    historical: dict[str, Value] = {"kind": "parameter", "id": "old", "area": "work", "value": 417}
    ref = fingerprint(historical)
    data = event("put", {"parameter/old": ref}, {"parameter/old": ref})
    changes = history_documents(root, History({"owned": Record(data)}, {ref: Record(historical)}))
    interrupted(root, changes, set(), failure, monkeypatch)
    pending = journal.journal_path(root)
    owned = root / "history/content" / f"{ref}.yml"
    directories = journal.decode(pending.read_bytes(), pending).directories
    target = min(directories) if probe == "private-cleanup" else owned if probe in {"witness-stat", "preflight-stat"} else pending
    operation = "read_bytes" if probe == "journal-read" else "lstat" if probe in {"witness-stat", "preflight-stat"} else "stat"
    original = getattr(Path, operation)
    failures, removing = [], []
    remove = recovery.ImmutableFiles.remove_owned
    cleanup = recovery.rmtree

    def unavailable_cleanup(path):
        if path == target and probe == "private-cleanup":
            failures.append(path)
            raise OSError(fault, "injected cleanup enumeration failure", str(path))
        return cleanup(path)

    def remove_owned(self, path, expected):
        removing.append(True)
        try:
            return remove(self, path, expected)
        finally:
            removing.pop()

    def unreadable(path, *args, **kwargs):
        if path == target and not failures and probe != "private-cleanup" and (probe != "witness-stat" or removing):
            failures.append(path)
            raise OSError(fault, "injected recovery inspection failure", str(path))
        return original(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(recovery.ImmutableFiles, "remove_owned", remove_owned)
        patch.setattr(recovery, "rmtree", unavailable_cleanup)
        patch.setattr(Path, operation, unreadable)
        with pytest.raises(journal.ReloadRefusedError) as caught:
            recovery.recover_publication(root)
    assert failures and str(target) in str(caught.value)
    assert owned.exists() and pending.exists()
    assert recovery.recover_publication(root) == ()
    assert not pending.exists() and not load(root).errors
