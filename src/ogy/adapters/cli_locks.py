"""Account lock maintenance, independent of any base or repository snapshot."""

from __future__ import annotations

import math
from typing import Annotated, Literal

import verbs
from pydantic import Field
from verb_cli import POSITIONAL

from ogy.adapters.refusals import UsageRefusedError
from ogy.adapters.verb_run import explicit
from ogy.storage.storage_lock import DEFAULT_PRUNE_AGE_SECONDS, prune

__all__ = ["NAME", "Locks"]

NAME = "locks"


class Locks:
    @verbs.write(destructive=True, idempotent=True, open_world=False, surfaces=("cli",))
    def locks(
        self,
        operation: Annotated[Literal["prune"], POSITIONAL, Field(description="the maintenance to run")],
        *,
        older_than: Annotated[
            float,
            Field(
                description=f"minimum file age in seconds; default: {DEFAULT_PRUNE_AGE_SECONDS:g}; 0 includes freshly used files",
            ),
        ] = DEFAULT_PRUNE_AGE_SECONDS,
        dry_run: Annotated[
            bool, Field(description="preserve metadata; briefly takes exclusive locks and can transiently cause busy results")
        ] = False,
    ) -> verbs.Outcome:
        """Prune old unheld account lock metadata. Stop older ogy binaries before the first prune."""
        del operation
        if explicit(verbs.shared()):
            message = "locks operates on the account namespace; --repo and --rev do not apply"
            raise UsageRefusedError(message)
        if not math.isfinite(older_than) or older_than < 0:
            message = "--older-than must be finite and nonnegative"
            raise UsageRefusedError(message)
        result = prune(min_age_seconds=older_than, dry_run=dry_run)
        mode = "dry run" if dry_run else "prune"
        return verbs.Outcome(
            exit_code=0,
            output=f"locks {mode}: scanned {result.scanned}, eligible {result.eligible}, removed {result.removed}, "
            f"busy {result.busy}, fresh {result.fresh}, changed {result.changed}",
        )
