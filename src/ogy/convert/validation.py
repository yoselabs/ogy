"""Run the v3 check over the converted entries: the findings are what phase 4b still owes. Slow on a large base."""

from __future__ import annotations

from collections import Counter

from ogy.v3.checks import check
from ogy.v3.model import validate_entry
from ogy.v3.snapshot import Snapshot
lazy from ogy.convert.model import Conversion


def check_findings(conversion: Conversion) -> dict[str, int]:
    """Findings of the v3 check by rule, over the converted entries alone (no history)."""
    snapshot = Snapshot(entries={address: validate_entry(data, address) for address, data in conversion.entries.items()})
    return dict(Counter(finding.variant.name for finding in check(snapshot)))
