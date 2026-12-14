"""Render scoped claims from the single full check, without running contracts."""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from ogy.v3.assignments import duplicate_answer_ids, effective_answers, effective_content, prescriptions
from ogy.v3.candidates import OptionProjection, selected_options
from ogy.v3.graph import dependency_paths
from ogy.v3.model import Record, literal_data, record_data
from ogy.v3.work import computed_work

if TYPE_CHECKING:
    from ogy.v3.links import Finding
    from ogy.v3.snapshot import Snapshot
    from ogy.v3.values import Value


def unbuilt_checks() -> str:
    """Disclose every agreed but unbuilt check, independently of claim validity."""
    return (
        "not checked: C1c source inspection (not built)\n"
        "not checked: V1a evidence freshness (not built)\n"
        "not checked: V1b selected execution (not built)\n"
        "not checked: C2b definition hints (not built)\n"
        "not checked: C3a avoided words (not built)\n"
        "not checked: C5h route hints (not built)\n"
    )


def explanation(finding: Finding, paths: dict[str, tuple[str, ...]]) -> str:
    target = next((address for address in (finding.result, finding.subject, *finding.addresses) if address in paths), None)
    if target is None:
        target = next(address.split("#")[0] for address in finding.addresses if address.split("#")[0] in paths)
    group = f" | obligation: {finding.obligation}" if finding.obligation else ""
    return f"{finding.line()}{finding.details()}{group} | via: {' -> '.join(paths[target])}"


def in_scope(finding: Finding, paths: dict[str, tuple[str, ...]]) -> bool:
    return any(address.split("#")[0] in paths for address in finding.addresses)


def blocking(finding: Finding) -> bool:
    return not (finding.hint or finding.accepted_by)


def exact(value: Value) -> str:
    return json.dumps(literal_data(value), ensure_ascii=False, sort_keys=True)


@dataclass(frozen=True)
class Readiness:
    snapshot: Snapshot
    subject: str
    findings: tuple[Finding, ...]

    @property
    def paths(self) -> dict[str, tuple[str, ...]]:
        return {} if duplicate_answer_ids(self.snapshot.answers or ()) else dependency_paths(self.snapshot, self.subject)

    @property
    def scoped(self) -> tuple[Finding, ...]:
        paths = self.paths
        return tuple(finding for finding in self.findings if in_scope(finding, paths))

    @property
    def categories(self) -> set[str]:
        return {"structure", "approval", "integrity"}

    @property
    def exit_code(self) -> int:
        if any(finding.category == "integrity" for finding in self.findings):
            return 3
        return int(any(blocking(finding) and finding.category in self.categories for finding in self.scoped))

    def result(self, category: str, *, requested: bool = True) -> str:
        if not requested:
            return "not requested"
        if any(finding.category == "integrity" for finding in self.findings):
            return "untrustworthy base"
        return "blocked" if any(blocking(f) and f.category == category for f in self.scoped) else "pass"

    @property
    def evidence(self) -> Snapshot:
        """Retain the reviewed source captured before a hypothetical selection."""
        answers = self.snapshot.reviewed_answers
        return self.snapshot if answers is None else replace(self.snapshot, answers=answers)

    def hypothetical_option(self, evidence: Snapshot, owner: str) -> Record | None:
        """Derive the current choice from the entry, comparing its effect with original evidence."""
        if self.snapshot.reviewed_answers is None:
            return None
        entry = self.snapshot.entries.get(owner)
        choices = selected_options(entry) if entry and entry.text("kind") == "decision" else []
        if not choices:
            return None
        selected = OptionProjection(owner, choices[0])
        if any(selected.same_effect(OptionProjection(answer.decision, answer.option)) for answer in effective_answers(evidence)):
            return None
        return choices[0]

    def meaning(self, subject: str) -> list[str]:
        owner = subject.split("#", maxsplit=1)[0]
        target = subject if subject in self.snapshot.subjects else owner
        entry = self.snapshot.entries.get(owner)
        evidence = self.evidence
        hypothetical = self.hypothetical_option(evidence, owner)
        meaning_snapshot = evidence
        applicable = [answer for answer in effective_answers(evidence) if answer.decision == owner]
        if hypothetical is not None and len(applicable) == 1:
            history = evidence.answers if evidence.answers is not None else effective_answers(evidence)
            answers = tuple(replace(answer, option=hypothetical) if answer.id == applicable[0].id else answer for answer in history)
            meaning_snapshot = replace(self.snapshot, answers=answers)
        lines = []
        if target in self.snapshot.subjects:
            lines.append(f"meaning: {target} {exact(effective_content(meaning_snapshot, target))}")
        if hypothetical is not None:
            lines.append(f"hypothetical selection (not approval): {owner} {exact(record_data(hypothetical))}")
        if entry and entry.text("kind") == "decision":
            candidate: Value = {
                **({"options": [record_data(option) for option in entry.options()]} if entry.has("options") else {}),
                **({"proposal": entry.value("proposal")} if entry.has("proposal") else {}),
            }
            lines.append(f"candidate choices (not approval): {owner} {exact(candidate)}")
        approved = [item for item in prescriptions(evidence) if owner in (item.target, item.decision)]
        lines.append("approval: recorded in the base, not receipt-verified" if approved else "approval: no effective prescription recorded")
        lines.extend(
            f"  {item.decision} answer {item.answer} -> {item.target} {'.'.join(item.path) or '<entry>'}: {exact(item.value)}"
            for item in approved
        )
        lines.extend(
            f"recorded choice (not receipt-verified): {answer.decision} {exact(record_data(answer.option))}"
            for answer in effective_answers(evidence)
            if answer.decision == owner or any(item.answer == answer.id for item in approved)
        )
        lines.extend(f"approval request: {claim.target} {claim.fields}" for claim in self.snapshot.approval_claims if claim.target == owner)
        return lines

    def obligations(self) -> list[str]:
        groups: dict[tuple[str, str, str], list[Finding]] = defaultdict(list)
        for finding in self.scoped:
            groups[finding.subject, finding.obligation or finding.field_path or finding.check, finding.result].append(finding)
        labels = {item.finding.identity: item.labels for item in computed_work(self.snapshot, list(self.findings)).items if item.finding}
        lines = []
        for (subject, obligation, result), findings in sorted(groups.items()):
            lines.append(f"obligation: {subject} | {obligation} | {result}")
            statuses = sorted({str(label) for finding in findings for label in labels.get(finding.identity, ())})
            lines.append(f"status: {' / '.join(statuses) or 'separate claim'}")
            lines.extend(self.meaning(findings[0].obligation_subject))
            lines.extend(explanation(finding, self.paths) for finding in sorted(findings))
        # Satisfied entries still disclose their exact meaning and approval.
        grouped = {finding.obligation_subject.split("#")[0] for findings in groups.values() for finding in findings}
        for address in sorted(self.paths):
            if "#" not in address and address in self.snapshot.entries and address not in grouped:
                lines.append(f"obligation: {address} | current meaning")
                lines.extend(self.meaning(address))
        return lines

    def render(self) -> str:
        paths = self.paths
        approval = any(claim.target in paths for claim in self.snapshot.approval_claims)
        lines = [
            f"claim: {self.subject} | snapshot: {self.snapshot.context.revision}",
            f"structural completeness: {self.result('structure')}",
            "",
            f"current approval: {self.result('approval', requested=approval or any(f.category == 'approval' for f in self.scoped))}",
            "C10a compares explicit requested fields, including option projections; recorded choices are not receipt-verified.",
            "",
            *unbuilt_checks().splitlines(),
            "",
            "scope inclusions:",
        ]
        lines.extend(f"scope: {address} | via: {' -> '.join(path)}" for address, path in sorted(paths.items()))
        if duplicate_answer_ids(self.snapshot.answers or ()):
            lines.append("Integrity corrupt; scope cannot be trusted.")
        else:
            lines.extend(self.obligations())
        lines.append("outside work (does not veto this claim; global integrity still does):")
        lines.extend(
            f"outside: {f.line()}{f.details()} | affected: {', '.join(f.addresses)}" for f in self.findings if not in_scope(f, paths)
        )
        if any(f.category == "integrity" for f in self.findings):
            lines.append("Integrity corrupt; no trustworthy base. Affected scope follows the integrity diagnostics.")
        lines.append("Readiness covers built checks only in the named scope and requested claims; not universal correctness.")
        if self.exit_code == 0:
            lines.append("ready")
        return "\n".join(lines) + "\n"
