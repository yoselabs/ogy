"""Authored event fixtures, independent of the operation writer and reservation derivation."""

import any_yaml

from ogy.review.inspections import fingerprint


def retain_loss(root, key, before, after=None):
    address = f"{before['kind']}/{before['id']}"
    first, last = fingerprint(before), fingerprint(after) if after else None
    any_yaml.replace(root / f"history/content/{first}.yml", before)
    if after:
        any_yaml.replace(root / f"history/content/{last}.yml", after)
    any_yaml.replace(
        root / f"history/events/{key}.yml",
        {
            "operation": "remove",
            "at": "2026-12-14T12:00:00+00:00",
            "where": "unknown",
            "by": "owner",
            "before": {address: first},
            "after": {address: last},
            "reason": "The requirement changed.",
        },
    )
