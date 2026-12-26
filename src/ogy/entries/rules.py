"""Stable variants declared once for every v3 check rule."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal

type Category = Literal["structure", "observation", "approval", "verification", "hint", "integrity"]


class Rule(StrEnum):
    """Values are permanent rule names, independent of diagnostic wording."""

    MEANING_PRESERVATION = "C10a.meaning-preservation"
    MISSING_APPROVAL = "C10a.missing-approval"

    ANSWER_OPTION = "C1.answer-option"
    COVER_CALL = "C1.cover-call"
    ENTRY_LINK = "C1.entry-link"
    FOREIGN_COVER = "C1.foreign-cover"
    MOVE_OWNER = "C1.move-owner"
    OPTION_LINK = "C1.option-link"
    SOURCE_LOCATION = "C1.source-location"
    SOURCE_NOT_INSPECTABLE = "C1c.not-inspectable"
    PROPOSAL_OPTION = "C1.proposal-option"
    READINESS_TARGET = "C1.readiness-target"
    KNOWN_REASON = "C4a.known-reason"
    ROOTED_REASON = "C4b.rooted-reason"
    DATA_REASON = "C4c.data-reason"
    ORPHANED_ENTRY = "C4d.orphaned-entry"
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
    PARAMETER_VALUE = "C6a.parameter-value"
    PARAMETER_CONSUMER = "C6b.parameter-consumer"
    FACT_SUPPLY = "C6c.fact-supply"
    UNANSWERED_PAIN = "C7a.unanswered-pain"
    GUARDLESS_PAIN = "C7b.guardless-pain"
    UNPROVEN_CLAIM = "C7c.unproven-claim"
    PROPOSED_WORD_IN_USE = "C11a.proposed-word-in-use"
    MISSING_ALTERNATIVES = "C8a.missing-alternatives"
    SAME_SETS_PAIR = "C8b.same-sets-pair"
    ASSIGNMENT_CONFLICT = "C9d.assignment-conflict"
    SUPERSESSION_CYCLE = "C9d.supersession-cycle"
    DUPLICATE_ANSWER = "R1.duplicate-answer"
    DUPLICATE_CREATION = "R1.duplicate-creation"
    BATCH_SHAPE = "R1.batch-shape"
    ENTRY_ID = "R1.entry-id"
    ENTRY_SHAPE = "R1.entry-shape"
    LOAD_ERROR = "R1.load-error"
    HISTORY_FORK = "R1.history-fork"
    OPTION_DEPTH = "R1.option-depth"
    PATCH_TARGET = "R1.patch-target"
    STALE_PICK = "R1.stale-pick"
    UNNAMED_REMOVAL = "R1.unnamed-removal"
    PROPOSED_WORD_USE = "R1.proposed-word-use"
    CREATE_NEEDS_REASON = "R1.create-needs-reason"
    LEAN_WRITE = "R1.lean-write"
    LEAN_TEXT = "C12a.lean-text"
    FILLER_PHRASE = "C12b.filler-phrase"
    CONTEXT_BUDGET = "C13a.context-budget"
    CONSTITUTION_BUDGET = "C13b.constitution-budget"
    STRAY_FILE = "C14a.stray-file"
    MCP_ENTRY = "C14b.mcp-entry"
    SUBJECT_ID = "R1.subject-id"
    INSPECTED_TARGET = "R2.inspected-target"
    ABSENCE_ASSERTION = "R2.absence-assertion"
    DISPLAYED_BINDING = "R2.displayed-binding"
    ASSENT = "R3.assent"
    PROTECTED_HISTORY = "R3.protected-history"
    PROTECTED_MEANING = "R3.protected-meaning"
    PROTECTION_RECORD = "R3.protection-record"

    @property
    def check(self) -> str:
        return self.value.partition(".")[0]

    @property
    def policy(self) -> DiagnosticPolicy:
        if self == Rule.HISTORY_FORK:
            return DiagnosticPolicy(
                "integrity",
                "owner",
                "Resolve the history fork: ogy resolve <directory> <target> --keep <event> --seen <fingerprint> --by owner;"
                " a card whose only answer was on the discarded line opens again; it refuses a discarded line that holds a withdrawal"
                " or a move, or changes an entry outside the clash, an entry file holding a value neither line recorded, and a choice"
                " that would drop an edit no kept change disputes.",
            )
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
    "C1c": DiagnosticPolicy("hint", "agent", "Nothing to repair: the file exists; its symbols are not read for this file type."),
    "C4a": DiagnosticPolicy("structure", "agent", "Recover the reason; propose any remaining choice."),
    "C4b": DiagnosticPolicy("structure", "agent", "Trace the reason to a pain or settled constitution decision."),
    "C4c": DiagnosticPolicy("structure", "agent", "Justify the modeled data through its consuming behavior."),
    "C4d": DiagnosticPolicy("hint", "owner", "Withdraw the entry, or cite a reason that is still live."),
    "C5a": DiagnosticPolicy("structure", "owner", "Connect the flow and its steps to a valid start."),
    "C5b": DiagnosticPolicy("structure", "owner", "Declare outcome selection and explain its guards."),
    "C5c": DiagnosticPolicy("structure", "owner", "Declare an action and explicit onward responsibility."),
    "C5d": DiagnosticPolicy("structure", "owner", "Declare result descriptions and handling for each call obligation."),
    "C5f": DiagnosticPolicy("structure", "owner", "Recover timing; propose any unknown duration for owner review."),
    "C5g": DiagnosticPolicy("structure", "owner", "Repair the state lifecycle and its reachable moves."),
    "C6a": DiagnosticPolicy("structure", "owner", "Supply the exact parameter value and unit."),
    "C6b": DiagnosticPolicy("hint", "owner", "Identify the parameter's consumer."),
    "C6c": DiagnosticPolicy("structure", "owner", "Identify a writer, provider or grounded derivation."),
    "C7a": DiagnosticPolicy("hint", "owner", "Link a response, proposal or deferral to the pain."),
    "C7b": DiagnosticPolicy("hint", "owner", "Cite the pain from a decision naming a guard or why none can exist."),
    "C7c": DiagnosticPolicy("hint", "agent", "Name a test, checker or resolving src for the claim; until then it is unbuilt."),
    "C8a": DiagnosticPolicy("hint", "owner", "Provide distinct alternatives or a typed fill-in."),
    "C8b": DiagnosticPolicy("hint", "owner", "Merge the two decisions into one, or tell their questions apart."),
    "C9d": DiagnosticPolicy("approval", "owner", "Resolve overlapping assignments with explicit supersession."),
    "C11a": DiagnosticPolicy("hint", "owner", "Answer the decision that proposes the word, or stop using it until then."),
    "C12a": DiagnosticPolicy(
        "hint",
        "agent",
        "Cut the question or label to one plain sentence of 25 words or fewer; the detail goes on the entry the option sets.",
    ),
    "C12b": DiagnosticPolicy("hint", "agent", "Cut the filler phrase."),
    "C13a": DiagnosticPolicy("structure", "owner", "Cut or merge principles and terms until the opening context fits its word budget."),
    "C13b": DiagnosticPolicy("structure", "owner", "Cut or merge the constitution's principles until their sentences fit the word budget."),
    "C14a": DiagnosticPolicy(
        "structure", "agent", "Delete the file, or move it out of the base: a base holds base.yml, entries and history only."
    ),
    "C14b": DiagnosticPolicy(
        "structure", "agent", "Put the ogy entry into .mcp.json so a fresh clone starts ogy: uv run --frozen --no-sync ... ogy mcp."
    ),
    "C10a": DiagnosticPolicy("approval", "owner", "Compare the claimed meaning with the effective answer."),
}
