### ogy-0h5fu Agent answers as proof-only steps; the owner answers that end a decision (2026-12-16)

**Untested as an agent eval**; deterministic, from Fable's per-row review (rules R1, R2, R3, R7, R6; R8 dropped: the owner answered Q1 himself on 2026-12-16, the seven "Owner, delegated to Fable" commits of 19-21 Nov carry his yes, so those answers carry as owner answers, still without `delegates`).
Question: does the decision's last owner answer carry when the chain also holds an agent's answer or an owner answer Git cannot prove? Change: an answer under a delegation is a step kept only so the next owner step's
before-image is what the agent left, never an event (no `delegates`, no agent event); history is compared over the owner answers only (`ogy move` rewrites an agent answer's `delegated` address); a step sharing its commit
or failing its proof no longer lists the decision: the run of proven owner steps that ends at the last owner answer is emitted and the earlier owner answers are reported as superseded; an agent's answer in force that sets what the
owner's set writes nothing, one with no owner answer (or a different effect over a carried owner answer) becomes the decision's pending proposal, restored when the owner's chain fails v3's replay.
Result: 250 of 585 carried (213 before), 335 listed; 37 more events. The v3 replay stays the judge.
Tests: agent steps proof-only, agent with equal effect, agent alone as proposal, owner run after an unproven answer, shared commit, replay failure restores the proposal.
Record: ogy-0h5fu.
