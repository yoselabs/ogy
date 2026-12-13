"""Stable variants declared once for every v3 check rule."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

type Category = Literal["structure", "observation", "approval", "verification", "hint", "integrity"]


class Rule(StrEnum):
    """Values are permanent rule names, independent of diagnostic wording."""

    MEANING_PRESERVATION = "C10a.meaning-preservation"
    MISSING_APPROVAL = "C10a.missing-approval"
    CONTRACT_EVIDENCE = "V1a.contract-evidence"
    CONTRACT_SUCCESS = "V1b.contract-success"
    CONTRACT_TRUST = "V1b.contract-trust"

    ANSWER_OPTION = "C1.answer-option"
    COVER_CALL = "C1.cover-call"
    ENTRY_LINK = "C1.entry-link"
    FOREIGN_COVER = "C1.foreign-cover"
    MOVE_OWNER = "C1.move-owner"
    OPTION_LINK = "C1.option-link"
    PROPOSAL_OPTION = "C1.proposal-option"
    READINESS_TARGET = "C1.readiness-target"
    SOURCE_INSPECTION = "C1c.source-inspection"
    DUPLICATE_DEFINITION = "C2b.duplicate-definition"
    AVOIDED_WORD = "C3a.avoided-word"
    KNOWN_REASON = "C4a.known-reason"
    ROOTED_REASON = "C4b.rooted-reason"
    DATA_REASON = "C4c.data-reason"
    FLOW_DESCRIPTION = "C5a.flow-description"
    FLOW_START = "C5a.flow-start"
    STEP_REACHABILITY = "C5a.step-reachability"
    AUTOMATIC_FALLBACK = "C5b.automatic-fallback"
    CALL_SELECTION = "C5b.call-selection"
    GUARD_DESCRIPTION = "C5b.guard-description"
    SELECTION_MODE = "C5b.selection-mode"
    DETACHED_CONTINUATION = "C5c.detached-continuation"
    OUTCOME_DESCRIPTION = "C5c.outcome-description"
    OUTCOME_DESTINATION = "C5c.outcome-destination"
    STEP_ACTION = "C5c.step-action"
    STEP_ESCAPE = "C5c.step-escape"
    STEP_OUTCOMES = "C5c.step-outcomes"
    CALL_DESCRIPTION = "C5d.call-description"
    CALL_HANDLING = "C5d.call-handling"
    CALL_TIMING = "C5f.call-timing"
    TIMER_DURATION = "C5f.timer-duration"
    WAIT_DURATION = "C5f.wait-duration"
    INITIAL_STATE = "C5g.initial-state"
    MOVE_REACHABILITY = "C5g.move-reachability"
    MOVE_STATES = "C5g.move-states"
    NONTERMINAL_ACTION = "C5g.nonterminal-action"
    STATE_DESCRIPTION = "C5g.state-description"
    STATE_REACHABILITY = "C5g.state-reachability"
    TERMINAL_MOVE = "C5g.terminal-move"
    HUMAN_ROUTE = "C5h.human-route"
    ROUTE_PARTICIPANT = "C5h.route-participant"
    ROUTE_ACCESS = "C5h.route-access"
    PARAMETER_VALUE = "C6a.parameter-value"
    PARAMETER_CONSUMER = "C6b.parameter-consumer"
    FACT_SUPPLY = "C6c.fact-supply"
    UNANSWERED_PAIN = "C7a.unanswered-pain"
    MISSING_ALTERNATIVES = "C8a.missing-alternatives"
    DUPLICATE_ALTERNATIVES = "C8a.duplicate-alternatives"
    ASSIGNMENT_CONFLICT = "C9d.assignment-conflict"
    SUPERSESSION_CYCLE = "C9d.supersession-cycle"
    DUPLICATE_ANSWER = "R1.duplicate-answer"
    BATCH_SHAPE = "R1.batch-shape"
    ENTRY_ID = "R1.entry-id"
    ENTRY_SHAPE = "R1.entry-shape"
    EVIDENCE_SHAPE = "R1.evidence-shape"
    LOAD_ERROR = "R1.load-error"
    OPTION_DEPTH = "R1.option-depth"
    PATCH_TARGET = "R1.patch-target"
    SUBJECT_ID = "R1.subject-id"
    INSPECTED_TARGET = "R2.inspected-target"
    ABSENCE_ASSERTION = "R2.absence-assertion"
    DISPLAYED_BINDING = "R2.displayed-binding"
    ASSENT = "R3.assent"
    PROTECTED_HISTORY = "R3.protected-history"
    PROTECTED_MEANING = "R3.protected-meaning"
    UNRESOLVED_ACTIVATION = "R3.unresolved-activation"
    AUTHORITY = "R3.authority"
    PROTECTION_RECORD = "R3.protection-record"

    @property
    def check(self) -> str:
        return self.value.partition(".")[0]

    @property
    def policy(self) -> DiagnosticPolicy:
        return POLICIES[self.check]

    @property
    def blocking(self) -> bool:
        return self.policy.category != "hint"


@dataclass(frozen=True)
class DiagnosticPolicy:
    category: Category
    party: Literal["agent", "owner"]
    action: str

    def __post_init__(self) -> None:
        if not self.category or not self.party or not self.action.strip():
            message = "diagnostic policy requires category, party and action"
            raise ValueError(message)


POLICIES = {
    "R1": DiagnosticPolicy("integrity", "agent", "Correct the invalid format, shape or identity."),
    "R2": DiagnosticPolicy("integrity", "agent", "Show the changed targets again before retrying."),
    "R3": DiagnosticPolicy("integrity", "owner", "Preserve approved meaning and obtain valid authority."),
    "C1": DiagnosticPolicy("structure", "agent", "Repair the typed reference or local selection."),
    "C1a": DiagnosticPolicy("structure", "agent", "Repair the typed reference or local selection."),
    "C1c": DiagnosticPolicy("observation", "agent", "Supply an inspectable source location and revision."),
    "C2b": DiagnosticPolicy("hint", "agent", "Compare the competing definitions."),
    "C3a": DiagnosticPolicy("hint", "agent", "Use the canonical term in context."),
    "C4a": DiagnosticPolicy("structure", "agent", "Recover the reason; propose any remaining choice."),
    "C4b": DiagnosticPolicy("structure", "agent", "Trace the reason to a pain or settled constitution decision."),
    "C4c": DiagnosticPolicy("structure", "agent", "Justify the modeled data through its consuming behavior."),
    "C5a": DiagnosticPolicy("structure", "owner", "Connect the flow and its steps to a valid start."),
    "C5b": DiagnosticPolicy("structure", "owner", "Declare outcome selection and explain its guards."),
    "C5c": DiagnosticPolicy("structure", "owner", "Declare an action and explicit onward responsibility."),
    "C5d": DiagnosticPolicy("structure", "owner", "Declare result descriptions and handling for each call obligation."),
    "C5f": DiagnosticPolicy("structure", "owner", "Recover timing; propose any unknown duration for owner review."),
    "C5g": DiagnosticPolicy("structure", "owner", "Repair the state lifecycle and its reachable moves."),
    "C5h": DiagnosticPolicy("hint", "owner", "Describe the route and its participants."),
    "C6a": DiagnosticPolicy("structure", "owner", "Supply the exact parameter value and unit."),
    "C6b": DiagnosticPolicy("hint", "owner", "Identify the parameter's consumer."),
    "C6c": DiagnosticPolicy("structure", "owner", "Identify a writer, provider or grounded derivation."),
    "C7a": DiagnosticPolicy("hint", "owner", "Link a response, proposal or deferral to the pain."),
    "C8a": DiagnosticPolicy("hint", "owner", "Provide distinct alternatives or a typed fill-in."),
    "C9d": DiagnosticPolicy("approval", "owner", "Resolve overlapping assignments with explicit supersession."),
    "C10a": DiagnosticPolicy("approval", "owner", "Compare the claimed meaning with the effective answer."),
    "V1a": DiagnosticPolicy("verification", "agent", "Rerun the selected contract with current host, inputs, runner and code snapshot."),
    "V1b": DiagnosticPolicy("verification", "owner", "Request a passing run of the selected contract."),
}
