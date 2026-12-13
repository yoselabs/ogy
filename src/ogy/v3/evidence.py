"""Compare recorded contract bindings without executing entry-supplied runners."""

from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import replace
from typing import TYPE_CHECKING

from content_digest import digest

from ogy.v3.assignments import effective_content
from ogy.v3.links import Finding, same_literal
from ogy.v3.model import Record, Unresolved, Value
from ogy.v3.rules import Rule

if TYPE_CHECKING:
    from ogy.v3.snapshot import Snapshot


def known(value: Value) -> bool:
    if isinstance(value, dict):
        return all(known(item) for item in value.values())
    if isinstance(value, list):
        return all(known(item) for item in value)
    return value is not None and not isinstance(value, Unresolved)


def selected_contract(snapshot: Snapshot, host: str, index: int) -> Record:
    contracts = snapshot.entries.get(host, Record({})).records("verify")
    return contracts[index] if 0 <= index < len(contracts) else Record({})


def input_binding(snapshot: Snapshot, contract: Record) -> Value:
    inputs: dict[str, Value] = {}
    declared: Value = contract.value("inputs")
    if declared is Unresolved.MISSING:
        declared = []
    if not isinstance(declared, list):
        return Unresolved.UNKNOWN
    for address in declared:
        if not isinstance(address, str) or address not in snapshot.subjects:
            return Unresolved.UNKNOWN
        subject = snapshot.subjects[address]
        if subject.text("kind") == "parameter" and not usable(subject.value("value")):
            return Unresolved.UNKNOWN
        inputs[address] = effective_content(snapshot, address)
    if not known(inputs):
        return Unresolved.UNKNOWN
    try:
        # Preserve the declared selection and order as well as the resolved content.
        return digest({"declared": declared, "content": inputs}, length=64)
    except TypeError, ValueError:
        return Unresolved.UNKNOWN


def bindings(snapshot: Snapshot, host: str, index: int) -> Record:
    """Bind the host, declared inputs, runner and revision-reader commit SHA."""
    contract = selected_contract(snapshot, host, index)
    revision = snapshot.context.revision
    code: Value = revision if revision and re.fullmatch(r"[0-9a-f]{40}", revision) else Unresolved.UNKNOWN
    return Record(
        deepcopy(
            {
                "host": effective_content(snapshot, host),
                "inputs": input_binding(snapshot, contract),
                "runner": contract.value("runner"),
                "code": code,
            }
        )
    )


def usable(value: Value) -> bool:
    return known(value) and (bool(value.strip()) if isinstance(value, str) else True)


def check_evidence(snapshot: Snapshot) -> list[Finding]:
    findings = []
    for claim in snapshot.evidence_claims:
        contract = selected_contract(snapshot, claim.host, claim.contract)
        addresses = tuple(contract.strings("inputs"))
        prefix = ("verify", claim.contract, "evidence")
        path = f"verify[{claim.contract}].evidence"
        recorded = claim.recorded
        shape: dict[str, Value] = {"host": claim.host, "code": snapshot.context.revision}
        if recorded is not None:
            shape.update({f"bindings.{field}": recorded.bindings.value(field) for field in ("host", "runner", "code")})
        for field, value in shape.items():
            if isinstance(value, str) and not value.strip():
                findings.append(
                    Finding(
                        Rule.EVIDENCE_SHAPE,
                        claim.host,
                        f"evidence {field} must be non-blank",
                        field_path=f"{path}.{field}",
                        occurrence=(*prefix, *field.split(".")),
                    )
                )
        if recorded is None or recorded.result not in {"pass", "fail"}:
            findings.append(
                Finding(
                    Rule.CONTRACT_EVIDENCE,
                    claim.host,
                    "selected contract has no available recorded result; rerun it",
                    addresses=addresses,
                    field_path=f"{path}.result",
                    occurrence=(*prefix, "result"),
                )
            )
            continue
        current = bindings(snapshot, claim.host, claim.contract)
        for field in ("host", "inputs", "runner", "code"):
            expected, observed = current.value(field), recorded.bindings.value(field)
            if usable(expected) and usable(observed) and same_literal(expected, observed):
                continue
            findings.append(
                Finding(
                    Rule.CONTRACT_EVIDENCE,
                    claim.host,
                    f"recorded {field} binding is missing, unknown or stale; rerun the selected contract",
                    addresses=addresses,
                    field_path=f"{path}.bindings.{field}",
                    occurrence=(*prefix, "bindings", field),
                )
            )
    return findings


def check_success(snapshot: Snapshot) -> list[Finding]:
    """Selected success claims use recorded freshness; this check never executes."""
    findings = []
    for host, index in snapshot.requested_contracts:
        contract = selected_contract(snapshot, host, index)
        trusted = any(runner.name == contract.text("runner") for runner in snapshot.context.trusted_runners)
        path = f"verify[{index}].runner" if not trusted else f"verify[{index}].evidence.result"
        claim = next((claim for claim in snapshot.evidence_claims if (claim.host, claim.contract) == (host, index)), None)
        stale = claim is None or bool(check_evidence(replace(snapshot, evidence_claims=(claim,))))
        if trusted and claim and claim.recorded and claim.recorded.result == "pass" and not stale:
            continue
        variant = {True: Rule.CONTRACT_SUCCESS, False: Rule.CONTRACT_TRUST}[trusted]
        findings.append(
            Finding(
                variant,
                host,
                "selected contract has no fresh passing run" if trusted else "runner is not trusted; ask the owner",
                addresses=tuple(contract.strings("inputs")),
                field_path=path,
            )
        )
    return findings
