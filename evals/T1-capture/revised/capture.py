"""Replay the approved parameter fold through v3's ordinary candidate preview."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import any_yaml

from ogy.check.checks import check
from ogy.entries.model import Value, literal_data, record_data
from ogy.storage.snapshot import Snapshot, load
from ogy.write.transactions import preview_batch

RETAINED = {"roles", "quota-fallback", "web-start-wait", "follow-up-deadline"}

if TYPE_CHECKING:
    from ogy.effective.links import Finding


def require(*, condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def revised_batch(frozen: Snapshot) -> list[Value]:
    members: list[Value] = []
    removed = {address for address in frozen.entries if address.startswith("parameter/") and address[10:] not in RETAINED}
    for address, entry in sorted(frozen.entries.items()):
        if address in removed:
            continue
        data = literal_data(record_data(entry))
        if not isinstance(data, dict):
            message = "expected an entry mapping"
            raise TypeError(message)
        data.pop("kind")
        data.pop("id")
        steps = data.get("steps", [])
        for step in steps if isinstance(steps, list) else ():
            if isinstance(step, dict) and isinstance(step.get("uses"), list):
                uses = step["uses"]
                if not isinstance(uses, list):
                    message = "expected parameter references"
                    raise TypeError(message)
                step["uses"] = [target for target in uses if isinstance(target, str) and target not in removed]
                if not step["uses"]:
                    step.pop("uses")
        if address == "flow/live-view":
            if not isinstance(steps, list) or not isinstance(steps[0], dict):
                message = "expected the frozen live-view step"
                raise TypeError(message)
            steps[0]["does"] = (
                "Lazily start or reuse the detached loopback page, preserve access checks, group sessions by owner, "
                "refresh activity while open, offer identity-validated stop, and exit when unused without active workers."
            )
        members.append({"address": address, "create": data})
    return members


def validate_capture(frozen: Snapshot, candidate: Snapshot, findings: tuple[Finding, ...]) -> None:
    retained = {"parameter/" + identity for identity in RETAINED}
    require(
        condition={address for address in candidate.entries if address.startswith("parameter/")} == retained,
        message="retained parameter identities changed",
    )
    for address in retained:
        require(condition=candidate.entries[address] == frozen.entries[address], message=f"retained parameter changed: {address}")
    for address, entry in candidate.entries.items():
        if entry.text("kind") != "flow":
            continue
        original = {step.text("id"): step for step in frozen.entries[address].records("steps")}
        for step in entry.records("steps"):
            expected = [target for target in original[step.text("id")].strings("uses") if target in retained]
            require(condition=step.strings("uses") == expected, message=f"parameter consumer changed: {address}#{step.text('id')}")
    require(
        condition={(f.identity, f.obligation, f.result) for f in findings if f.check in {"C5d", "C5f"}}
        == {(f.identity, f.obligation, f.result) for f in check(frozen) if f.check in {"C5d", "C5f"}},
        message="call obligations changed",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="write the replay batch and computed findings beside this script")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    frozen = load(root.parent / "sol/entries")
    require(condition=not frozen.errors and len(frozen.entries) == 54, message="expected the unchanged 54-entry Sol capture")
    batch = revised_batch(frozen)
    result = preview_batch(Snapshot(), batch)
    if result.snapshot is None or len(result.snapshot.entries) != 38:
        message = "revised capture did not produce a complete 38-entry candidate"
        raise ValueError(message)
    require(condition=sum(f.check in {"C5d", "C5f"} for f in result.findings) == 14, message="call obligations changed")
    require(condition=not any(f.check in {"R1", "R2", "R3", "C1"} for f in result.findings), message="candidate integrity or links failed")
    validate_capture(frozen, result.snapshot, result.findings)
    report = (
        "# Revised T1 candidate findings\n\n"
        "Untested as an agent eval. Computed by `capture.py`; no answers activated.\n\n"
        f"Entries: {len(result.snapshot.entries)}; parameters: {len(RETAINED)}; "
        f"call handling/timing findings: {sum(f.check in {'C5d', 'C5f'} for f in result.findings)}.\n\n"
        + "\n".join(f"- {finding.line()}" for finding in result.findings)
        + "\n"
    )
    if args.write:
        any_yaml.replace(root / "batch.yml", batch)
        (root / "findings.md").write_text(report, encoding="utf-8")
    sys.stdout.write(report)


if __name__ == "__main__":
    main()
