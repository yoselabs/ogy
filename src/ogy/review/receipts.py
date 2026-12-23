"""One pure receipt builder and lock-held live review validation (C8/C15)."""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING

from ogy.check.checks import refuse_forks
from ogy.effective.assignments import effective_answers
from ogy.entries.model import Record, Value
from ogy.events.receipt_records import validate_authority
from ogy.review.review_display import build_receipt
from ogy.review.review_history import reviewed_inputs
from ogy.storage.storage_lock import acquire
lazy from ogy.review.review_cards import review_cards
lazy from ogy.storage.snapshot import load_locked, working_copy_root

if TYPE_CHECKING:
    from collections.abc import Generator, Sequence
    from pathlib import Path

    from ogy.storage.snapshot import Snapshot


class ReceiptError(ValueError):
    def __init__(self, code: str, message: str, card_fingerprints: dict[str, str]) -> None:
        self.code = code
        self.card_fingerprints = card_fingerprints
        super().__init__(f"{code}: {message}; fresh card fingerprints: {card_fingerprints}")


@contextmanager
def reviewed_under_lock(
    root: Path,
    addresses: Sequence[str],
    meaning: str,
    *,
    by: str,
    delegated: str | None = None,
    fills: dict[str, dict[str, Value]] | None = None,
    repository: Path | None = None,
) -> Generator[tuple[Snapshot, dict[str, Value]]]:
    """Keep the writer lock through receipt validation and the caller's answer publication; yields the snapshot the receipt was
    validated against with the receipt, so the caller does not load the working copy a second time."""
    if not addresses:
        code, message = "R3", "answer selection must not be empty"
        raise ReceiptError(code, message, {})
    root = working_copy_root(root, repository)
    with acquire(root, "ogy v3 answer review"):
        snapshot = load_locked(root, repository=repository) if repository is not None else load_locked(root)
        if findings := refuse_forks(snapshot):
            code = "R1"
            raise ReceiptError(code, "; ".join(finding.text for finding in findings), {})
        if snapshot.errors:
            code = "R3"
            raise ReceiptError(code, "history-backed working copy required: " + "; ".join(error.text for error in snapshot.errors), {})
        display = review_cards(snapshot, addresses, fills=fills)
        receipt = build_receipt(display)
        fresh = display.card_fingerprints
        if receipt["meaning"] != meaning:
            code, message = "R2", "review changed; display it again"
            raise ReceiptError(code, message, fresh)
        try:
            for address in addresses:
                validate_authority(
                    Record(receipt),
                    address,
                    by,
                    delegated,
                    area=snapshot.entries[address].text("area"),
                    live=True,
                    answers=effective_answers(snapshot),
                    events=snapshot.history.events,
                    entries=snapshot.entries,
                    unchanged_inputs=reviewed_inputs(snapshot),
                )
        except ValueError as error:
            code = "R3"
            raise ReceiptError(code, str(error), fresh) from error
        yield snapshot, receipt


@contextmanager
def locked_review(
    root: Path,
    addresses: Sequence[str],
    meaning: str,
    *,
    by: str,
    delegated: str | None = None,
    fills: dict[str, dict[str, Value]] | None = None,
    repository: Path | None = None,
) -> Generator[dict[str, Value]]:
    """The receipt alone, under the same lock (`reviewed_under_lock` takes the same options)."""
    with reviewed_under_lock(root, addresses, meaning, by=by, delegated=delegated, fills=fills, repository=repository) as (_, receipt):
        yield receipt
