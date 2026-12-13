"""Stable variants declared once for every v3 check rule."""

from enum import StrEnum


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
    def blocking(self) -> bool:
        return self not in HINT_RULES


HINT_RULES = frozenset(
    {
        Rule.DUPLICATE_DEFINITION,
        Rule.AVOIDED_WORD,
        Rule.HUMAN_ROUTE,
        Rule.ROUTE_PARTICIPANT,
        Rule.ROUTE_ACCESS,
        Rule.PARAMETER_CONSUMER,
        Rule.UNANSWERED_PAIN,
        Rule.MISSING_ALTERNATIVES,
        Rule.DUPLICATE_ALTERNATIVES,
    }
)
