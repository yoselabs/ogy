"""Resolve one history fork under the base's lock: a single sealed event, written whole or not at all."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import Record, literal_data, record_data, same_literal
from ogy.events.history import extend_history, validate_history
from ogy.events.history_events import new_event
from ogy.events.history_resolve import plan_resolve
from ogy.review.base_projection import require_current_bases
from ogy.storage.history_write import cited_by, history_documents
from ogy.storage.publication_journal import ReloadRefusedError
from ogy.storage.snapshot import Snapshot, entry_path, load_locked, working_copy_root
from ogy.storage.storage_lock import BusyError, acquire
from ogy.write.publication import publish
from ogy.write.transactions import BatchPreview
from ogy.write.writer import refused

if TYPE_CHECKING:
    from pathlib import Path

    from ogy.entries.model import Value


def resolve_fork(
    root: Path, target: str, keep: str, seen: str, *, said: str, where: str, by: str, repository: Path | None = None
) -> BatchPreview:
    """Record the owner's choice of line for `target`; a stale, unsupported or inconsistent choice changes nothing."""
    try:
        if by != "owner":
            message = "a resolve records the owner's choice of line: pass --by owner"
            raise ValueError(message)  # noqa: TRY301
        root = working_copy_root(root, repository)
        with acquire(root, "ogy v3 resolve"):
            current = load_locked(root, repository=repository, bootstrap=True)
            if current.errors:
                return refused(current, "; ".join(error.text for error in current.errors))
            images = current.history.resolve
            data = plan_resolve(
                current.history.events,
                current.entries,
                current.forks,
                target,
                keep,
                seen=seen,
                said=said,
                where=where,
                version=lambda name, ref: images(name, ref, current.entries),
                holds=lambda key, name: current.history.held(key, name, current.entries),
            )
            identity, event = new_event(data)
            targets = set(event.child("resolve").strings("targets"))
            kept = {name: images(name, str(ref), current.entries) for name, ref in event.child("after").data.items()}
            entries = {**current.entries, **{name: Record(value, readonly=True) for name, value in kept.items()}}
            # A cited version that only the live file holds (a merged one) is filed before the file is written over.
            cited = {ref for _, ref in cited_by({**current.history.events, identity: event})}
            versions = [*kept.values(), *(record_data(current.entries[name]) for name in targets if name in current.entries)]
            content: dict[str, Value] = {fingerprint(value): value for value in versions if fingerprint(value) in cited}
            history = extend_history(current.history, {identity: record_data(event)}, content)
            forks: dict[str, tuple[str, ...]] = {}
            validate_history(history, entries, forks=forks)
            if left := sorted(targets & forks.keys()):
                return refused(current, f"cannot resolve {target}: {', '.join(left)} is still forked after the choice")
            changes = history_documents(root, history)
            changes |= {
                entry_path(root, name): literal_data(value)
                for name, value in kept.items()
                if name not in current.entries or not same_literal(value, record_data(current.entries[name]))
            }

            def verify() -> Snapshot:
                reloaded = load_locked(root, repository=repository, recover=False)
                if reloaded.errors or targets & reloaded.forks.keys():
                    message = "the written resolve does not settle the fork: " + "; ".join(error.text for error in reloaded.errors)
                    raise ReloadRefusedError(message)
                require_current_bases(reloaded, targets)
                return reloaded

            return BatchPreview(publish(root, changes, set(), verify), (), preview_only=False)
    except (ValueError, BusyError) as error:
        return refused(Snapshot(), str(error))
