"""Resolve one history fork under the base's lock: a single sealed event, written whole or not at all."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ogy.entries.fingerprints import fingerprint
from ogy.entries.model import record_data
from ogy.events.history import extend_history, validate_history
from ogy.events.history_events import new_event
from ogy.events.history_resolve import plan_resolve
from ogy.review.base_projection import require_current_bases
from ogy.storage.history_write import history_documents
from ogy.storage.publication_journal import ReloadRefusedError
from ogy.storage.snapshot import Snapshot, load_locked, working_copy_root
from ogy.storage.storage_lock import BusyError, acquire
from ogy.write.publication import publish
from ogy.write.transactions import BatchPreview
from ogy.write.writer import refused

if TYPE_CHECKING:
    from pathlib import Path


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
            data = plan_resolve(current.history.events, current.entries, current.forks, target, keep, seen=seen, said=said, where=where)
            identity, event = new_event(data)
            targets = set(event.child("resolve").strings("targets"))
            # The resolve cites the live entries, which may be merged versions no file holds yet.
            live = [record_data(current.entries[name]) for name in targets]
            history = extend_history(current.history, {identity: record_data(event)}, {fingerprint(data): data for data in live})
            forks: dict[str, tuple[str, ...]] = {}
            validate_history(history, current.entries, forks=forks)
            if left := sorted(targets & forks.keys()):
                return refused(current, f"cannot resolve {target}: {', '.join(left)} is still forked after the choice")
            changes = history_documents(root, history)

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
