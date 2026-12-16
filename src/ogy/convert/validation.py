"""Run the v3 check over the converted entries: the findings are what phase 4b still owes. About 12 s over ogy's own base."""

from __future__ import annotations

from collections import Counter

from ogy.convert.plan import converted_context
from ogy.v3.checks import check
from ogy.v3.model import validate_entry
from ogy.v3.snapshot import Snapshot
lazy from ogy.convert.model import Conversion


def check_findings(conversion: Conversion) -> dict[str, int]:
    """Findings of the v3 check by rule, over the converted entries alone (no history)."""
    refused = {address for address, _ in conversion.invalid}
    snapshot = Snapshot(
        entries={a: validate_entry(d, a) for a, d in conversion.entries.items() if a not in refused}, context=converted_context()
    )
    return dict(Counter(finding.variant.name for finding in check(snapshot)))
