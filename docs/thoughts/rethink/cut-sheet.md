<!-- check: looked-up ok | readings ok | sources ok | name ok | neighbours ok | close-second ok | helper ok | end-state ok | pains-read ok | new-word ok -->

# Before building ogy v3

Twelve choices for the owner; none is answered here. Baseline: [v2](design-v2.md), with [round 4](round4-fields.md) and [round 5](round5-checks.md) applied, as shown in [v3](design-v3.html). Gap routing also draws on [E15](../e15-key-gate-explained.md) and the owner's instruction for this sheet. Recommendations remain proposals. Design behavior is **untested**; no evaluation was run.

## 1. What does a new base start with?

**Why it comes up:** v3 separates basic meaning and decisions from numbers and behavior. The starting packs determine what a new shop can capture and check.

**Question:** Which packs are enabled at creation?

- **A — Core only.** The shop records animals, pains and policy choices; it explicitly enables numbers for a hold duration and behavior for reservation paths.
- **B — Core, numbers and behavior.** The shop can model hold values, clerks and expiry paths immediately; incomplete modeled behavior prints holes.
- **C — Repository template.** A shop template chooses its starting packs; a delegate-tool template can choose differently.

Verification is explicitly enabled under every option.

**Recommended:** A — basic capture need not claim behavior coverage.

**Cost of changing it later:** medium.

## 2. Who decides a gap?

**Why it comes up:** E15 exposed guesses presented as facts. v3 can record owner choices and bounded agent choices, but does not say which gaps go where.

**Question:** When may the agent settle missing meaning itself?

- **A — Costly or unguessable: owner; cheap and defensible: agent.** The owner chooses an unspecified expiry time or permission. Within an explicit grant, the agent chooses a harmless report order, records its own decision and reason, and shows it for veto. Doubt about the boundary goes to the owner.
- **B — Every gap: owner.** Even report order waits for an owner answer; the agent only proposes.
- **C — Agent within any explicit grant.** A grant covering reservation policy can let the agent choose even costly expiry details; choices remain attributed to the agent and visible for veto.

**Recommended:** A — it separates consequential uncertainty from routine judgment without disguising either as owner assent.

This is a capture rule using existing decisions, grants and read-back; it adds no automatic risk classifier. An agent cannot grant itself authority or replace an existing owner answer.

**Cost of changing it later:** high.

## 3. What must an approval receipt store separately?

**Why it comes up:** Round 5 merges separate scope and integrity fields into one binding. Approval must still mean exactly what was displayed, under the same packs and format.

**Question:** Keep the merged receipt or restore separate declarations?

- **A — One complete binding.** A three-day hold approval binds cards, meaning, targets, effects and authority, including readable pack/format context. Changed effects or context invalidate it; caller-recomputed data alone cannot prove display.
- **B — Separate readable scope.** The same hold receipt also stores its interpretation context in a distinct scope field.
- **C — Separate tool-issued integrity envelope.** The same hold receipt also has a distinct envelope establishing the display boundary; context remains in the meaning binding.
- **D — Both separate.** The hold receipt stores explicit scope and a distinct integrity envelope as well as its other members.

No option makes a local actor label proof of the owner's identity.

**Recommended:** A — retain one binding with all required inputs, because `one-owner-per-fact`; a second field must earn a distinct job.

**Cost of changing it later:** high.

## 4. Can an actor have a reason before a flow exists?

**Why it comes up:** Round 4 derives actor reasons from connected behavior. A future shop veterinarian may have a known purpose before anyone designs its flow.

**Question:** May an actor carry an optional explicit reason?

- **A — Derive only, as in v3.** The veterinarian can be captured early, but its structured reason waits for connected behavior; no invented flow clears that gap.
- **B — Allow an optional reason.** The veterinarian can cite an existing policy decision immediately; connected actors normally derive their reasons.

**Recommended:** B — preserve a known reason without forcing premature behavior design.

**Cost of changing it later:** low.

## 5. Where do shared inputs and unconditional writes belong?

**Why it comes up:** Round 4 moves step reads and writes onto outcomes. Shared work before several branches can then need an extra preparation step.

**Question:** Which step-level fields should remain available?

- **A — Neither, as in v3.** A preparation outcome reads contact and records the reservation before notification branches; notification failure cannot undo that earlier write.
- **B — Reads only.** The notification step declares its common contact input once; writes still belong to earlier outcomes.
- **C — Writes only.** The step declares a reservation write that precedes every call result; common inputs still use preparation outcomes or branch reads.
- **D — Both.** The step declares common inputs and unconditional writes; each outcome declares only its conditional effects.

**Recommended:** D — represent shared work where it happens, without artificial stages or repeated effects.

**Cost of changing it later:** medium.

## 6. Must every step name what follows?

**Why it comes up:** Round 4 removes the consequential-action flag and requires explicit outcomes everywhere. That catches silent success but adds routine declarations.

**Question:** How much sequencing shorthand should builders support?

- **A — Explicit outcomes everywhere, as in v3.** Even preparing a reminder names its next step; spawn must separately cover actual worker results.
- **B — Narrow structural shorthand.** An ordinary local preparation action may continue to the next step under a precisely defined safe shape; calls, interactions, writes, moves and the final step still need explicit outcomes.
- **C — Restore the consequential flag.** A writer marks preparation nonconsequential to allow implicit continuation; consequential or unknown actions require explicit outcomes.

**Recommended:** A — missing continuation stays visible without trusting a writer's risk classification.

**Cost of changing it later:** medium.

## 7. May the owner accept no delegate follow-up?

**Why it comes up:** A worker id proves a run started, not that anyone handles success, failure or silence. v3 proposes allowing an explicit accepted limitation.

**Question:** Can a bounded owner exception satisfy the review of a delegated run?

- **A — Yes, visibly and specifically.** The owner accepts no follow-up for one named run or scope; readiness reports the approving decision and limitation, never an invented handler.
- **B — No.** Every declared call needs designed success, failure and silence handling before its scope can claim readiness. It may still save and hand over unfinished.

**Recommended:** A — the owner can knowingly accept a limitation while ogy tells the truth about it.

**Cost of changing it later:** high.

## 8. Which advice may block an explicit readiness claim?

**Why it comes up:** Round 5 makes missing human routes and weak alternatives hints. A product might require accessible actions; a review might require actual alternatives.

**Question:** Should either become a narrowly scoped readiness requirement?

- **A — Neither, as in v3.** Missing collection access and a one-option hold question print hints, even during readiness checks.
- **B — Human routes only.** A product explicitly promising in-product access cannot claim readiness while collection has no route; weak hold alternatives remain hints.
- **C — Review alternatives only.** A ready-to-review hold question needs two alternatives or a value slot; missing collection access remains a hint.
- **D — Both.** Each requirement blocks only its corresponding explicit product or review claim.

Every option permits drafts and live answer capture; counting alternatives never proves meaningful choice.

**Recommended:** A — do not turn interface assumptions or judgments about English into universal barriers.

**Cost of changing it later:** medium.

## 9. Which executable contracts, and where?

**Why it comes up:** v2 asks what to verify first; round 4 removes contracts directly on parameters. A shared hold value may have no single natural governing policy.

**Question:** Choose an initial coverage level and a contract home.

Coverage options:

- **A — Selected money, time and permission policies.** Test expiry boundaries and refund limits; other shop policies remain explicitly unverified.
- **B — Every parameter and policy.** Each shop value and policy needs a contract, including routine wording choices; missing or failing contracts prevent the corresponding verification claim.
- **C — None initially.** Shop policy is captured and checked structurally, with no executable assurance; reconsider when selecting the first builder test.

Contract-home options:

- **1 — Decisions only, as in v3.** A hold boundary test attaches to its governing policy; a shared literal needs a policy host.
- **2 — Decisions or parameters.** A shared hold literal can own its boundary test directly; policy-specific tests stay on decisions.

Any coverage option can pair with either home. Plain check executes no contracts under any pair.

**Recommended:** A2 — verify consequential boundaries and keep each test beside the meaning it actually checks.

**Cost of changing it later:** medium.

## 10. Should read-back remember what was already shown?

**Why it comes up:** Round 5 drops permanent disclosure acknowledgement. Resumed sessions may repeat the same delegated choices.

**Question:** Persist a read-back position?

- **A — No, as in v3.** A resumed shop session may repeat the agent's report-order decision; session event ranges supply the read-back.
- **B — A narrow cursor.** The session remembers which events were disclosed and resumes after them; seeing a report-order choice grants no authority and approves no policy.

**Recommended:** A — disclosure remains separate from assent without another durable acknowledgement mechanism.

**Cost of changing it later:** low.

## 11. How should conversion handle changed meaning?

**Why it comes up:** Today's model and v3 differ. Renaming fields cannot guarantee that old agreements still mean the same thing.

**Question:** How should an existing base cross over?

- **A — Recoverable conversion with batch review.** Preserve the shop's old content, preview losses and review changed hold or expiry meaning in batches; changed meaning gains no automatic approval.
- **B — Parallel manual curation.** Keep the old shop base beside a separately curated v3 base; people transfer meaning and seek fresh agreement where needed. The two bases can drift until cutover.

**Recommended:** A — make losses and changed agreements inspectable without requiring a wholly manual reconstruction.

**Cost of changing it later:** high.

## 12. What should happen before replacement?

**Why it comes up:** v3 is a proposed, untested design. Field counts do not show that real capture or delegate handling works better.

**Question:** What next step should precede replacing today's model?

- **A — Small end-to-end prototype.** After explicit authorization to resume evaluation, try one real capture through review and builder handoff, exercising shop expiry and delegate result gaps before replacement.
- **B — Larger implementation first.** Build the wider model before testing those capture and handoff assumptions; more implementation rests on untested choices.
- **C — Keep today's implementation while reviewing.** Build no replacement yet; current capture limitations remain until the owner explicitly reopens implementation or a trial.

**Recommended:** A — test the proposed protections in an actual handoff before relying on the wider model.

**Cost of changing it later:** high.

| Number | Question | Recommended option |
|---|---|---|
| 1 | Starting packs? | A — Core only |
| 2 | Who decides gaps? | A — Owner for costly or unguessable; agent for cheap, defensible choices |
| 3 | Separate receipt declarations? | A — One complete binding |
| 4 | Actor reason before a flow? | B — Optional explicit reason |
| 5 | Step-level reads and writes? | D — Both available |
| 6 | Explicit continuation everywhere? | A — Yes |
| 7 | Accept no delegate follow-up? | A — Visible bounded exception |
| 8 | Routes or alternatives block readiness? | A — Both remain hints |
| 9 | Contract coverage and home? | A2 — Selected policies; decisions or parameters |
| 10 | Durable read-back position? | A — No cursor |
| 11 | Conversion losses? | A — Recoverable conversion and batch review |
| 12 | Before replacement? | A — Small authorized prototype |

## Owner answers, 2026-12-12

Recorded live; paraphrases, not quotes (verbatim in owner-inputs.md).

| # | Answer | Decided |
|---|---|---|
| 1 | D (no packs; raised by round 6) | No packs: all seven kinds are always available, and checks fire from the facts that create each obligation. |
| 2 | A | Costly or unguessable gaps go to the owner; cheap, defensible ones the agent decides as its own vetoable decision. |
| 3 | A | An approval stores one complete binding of cards, meaning, targets, effects and authority. |
| 4 | B | An actor may carry an optional reason before any flow exists. |
| 5 | D | A step may read and write directly, and its outcomes may too. |
| 6 | A | Every step names what follows it explicitly. |
| 7 | A | The owner may accept no delegate follow-up as a visible, bounded exception. |
| 8 | A | Missing routes and single-option decisions stay hints and never block a readiness claim. |
| 9 | A2 | Executable contracts cover selected policies only, hosted on a decision or a parameter. |
| 10 | A | Read-back keeps no durable "already shown" position. |
| 11 | A | Conversion keeps old content recoverable and sends changed meaning back for batch review. |
| 12 | A | Before replacing today's ogy, one small authorized prototype on a real handoff. |

Owner's words: "rest - I agree with recommendations".

Decision 1, later the same day after round 6 (Astra): owner chose D, no packs. Words: "Yes, no packs".
Round 6 proposals P1–P5 (design-v3.md, Open points): owner accepted all five, 2026-12-12. Words: "Accept all five".
Conflicts F1 and F2 (design-v3.md, Open points): owner accepted both working readings, 2026-12-12. Words: "Accept both".
