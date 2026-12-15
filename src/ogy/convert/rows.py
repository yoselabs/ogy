"""The design-v3 §9 rows that cut or move a v1 kind or field, quoted so the loss report cites them."""

from __future__ import annotations

KIND_ROWS: dict[str, str] = {
    "actor": "§9 kinds, actor: Kept. actor, including typed nature or unknown.",
    "answer": "§9 kinds, answer: Merged. Tool history answer event. Current answer derived on decision.",
    "area": "§9 kinds, area: Kept. Placement independent of identity.",
    "attribute": "§9 kinds, attribute: Merged. term.facts and read/write links. Scalar storage schema stays in code.",
    "capability": "§9 kinds, capability: Merged. flow before steps are designed.",
    "case": "§9 kinds, case: Merged. Automatic guarded outcome.",
    "choice": "§9 kinds, choice: Merged. Person-selected guarded outcome.",
    "decision": "§9 kinds, decision: Kept. decision with sparse alternatives and independent proposal.",
    "dependency": "§9 kinds, dependency: Merged / cut. Outside behavior → actor. Package pins → manifest, no duplicate entries.",
    "effect": "§9 kinds, effect: Merged. Outcome/step writes, moves and destinations. Database transaction detail → code.",
    "end": "§9 kinds, end: Merged. Explicit labelled completion destination and call outcome coverage.",
    "entity": "§9 kinds, entity: Merged. term with optional owned facts/states.",
    "enum": "§9 kinds, enum: Merged. parameter with list value and `one of` unit.",
    "goal": "§9 kinds, goal: Merged. pain.wanted. Distinct remedy results may be policy decisions.",
    "handler": "§9 kinds, handler: Cut. Code owns implementation. Optional `verify` declares a contract; its check is deferred.",
    "input": "§9 kinds, input: Merged. Entry route plus fact writes. Business absence rules → decision.",
    "interface": "§9 kinds, interface: Merged. Flow entries for starts and interactions. Detailed screen composition → design/code.",
    "option": "§9 kinds, option: Merged. decision.options.",
    "pain": "§9 kinds, pain: Kept. pain, optionally wanted.",
    "principle": "§9 kinds, principle: Merged. Settled decision in distinguished constitution area.",
    "proposal": "§9 kinds, proposal: Merged. decision.proposal. Independent of the effective answer.",
    "quantity": "§9 kinds, quantity: Kept. Renamed parameter, exact value and unit.",
    "rule": "§9 kinds, rule: Merged. Applicable policy decision. Literal values → parameter.",
    "setting": "§9 kinds, setting: Cut / merged. Runtime binding → code. Agreed default → parameter. Override permission → decision.",
    "state": "§9 kinds, state: Merged. term.states.",
    "step": "§9 kinds, step: Merged. flow.steps with stable key.",
    "term": "§9 kinds, term: Kept. Canonical word is its id.",
    "timeout": "§9 kinds, timeout: Merged. Timed outcome with after → parameter.",
    "transition": "§9 kinds, transition: Merged. Outcome-owned Move. Reverse state exits derived.",
    "workaround": "§9 kinds, workaround: Cut / merged. Adapter detail → code. Observable consequence → flow/decision/parameter.",
    "workflow": "§9 kinds, workflow: Kept. Renamed flow.",
}
# A v1 kind with no §9 row of its own: older names, renamed or dropped before §9 was written.
OLD_NAMES = {
    "attr": "attribute",
    "value": "quantity",
    "set": "enum",
    "external": "dependency",
    "operation": "handler",
    "guess": "proposal",
    "deviation": "workaround",
    "config_key": "setting",
    "view": "interface",
    "command": "interface",
    "guard": "case",
}
FIELD_WHY: dict[str, str] = {
    "proof": "Test proof reaches code through `verify` contracts; their check is deferred (decision v3-ready-unbuilt-checks).",
    "title": "No v3 kind has a title field: `says` and the id name an entry.",
    "context": "No decision field holds background text; the question and options carry the meaning.",
    "built": "§9 commands, stamp: Cut. No universal build ledger.",
    "agreed": "An owner agreement is an answer: it waits for phase 4b (owner decision).",
    "order": "Automatic branches run in list order; v3 keeps the order of the outcomes list.",
    "satisfies": "v3 declares no satisfies link; policy reaches behavior through decision.applies_to.",
    "realizes": "v3 declares no realizes link; a flow explains itself through `because`.",
    "performs": "§9 kinds, handler: Cut. Code owns implementation.",
    "form": "§9 kinds, interface: Detailed screen composition → design/code.",
    "inputs": "§9 kinds, input: Merged. Entry route plus fact writes; no input record remains.",
    "type": "§9 kinds, attribute: Scalar storage schema stays in code.",
    "optional": "§9 kinds, attribute: Scalar storage schema stays in code.",
    "many": "§9 kinds, attribute: Scalar storage schema stays in code.",
    "max": "§9 kinds, attribute: Scalar storage schema stays in code.",
    "pin": "§9 kinds, dependency: Package pins → manifest, no duplicate entries.",
    "workarounds": "§9 kinds, workaround: Adapter detail → code.",
}
NO_ROW = "no §9 row names this field; the kind row is cited"


def kind_row(kind: str) -> str:
    kind = OLD_NAMES.get(kind, kind)
    return KIND_ROWS.get(kind, f"no §9 row names the v1 kind {kind}")


def cut_row(kind: str, name: str, why: str = "") -> str:
    """The row that cuts one field of a kind, its own reason when one is written, else the honest absence of one."""
    head = kind_row(kind)
    if name:
        head = f"{head} Field {name}: {why or FIELD_WHY.get(name.rsplit('.', 1)[-1], NO_ROW)}"
    elif why:
        head = f"{head} {why}"
    return head
