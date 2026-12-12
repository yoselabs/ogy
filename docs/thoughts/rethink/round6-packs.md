# Round 6 · What should a new base be able to check?

**Make all seven kinds available everywhere. Drop the pack switches.** A shop can start with one pain. The first time an agent records a call, ogy should ask where its results go. The difficult part is getting the agent to record the call in the first place.

This is an untested design review. The [owner’s answers 2–12](cut-sheet.md#owner-answers-2026-12-12) govern wherever they differ from the [v3 drawing](design-v3.html).

## The best case for packs

A shop keeping a glossary and a decision log might positively want to **exclude** behavior. Imagine it imports the definition of an animal from a larger shop. That term brings a reserved state with no way out in the local model. Suddenly the shop has questions about who releases reservations. An explicit boundary lets it refuse that import intact and explain why. It also lets a reader know up front that nobody maintains behavior here.

That is a real job for configuration if repositories need to prohibit content. It protects against accidental expansion even when an agent writes more than asked. A smaller help page alone cannot do that. And the behavior checks really do belong together. Reachability, branching and returns share a model of control passing between steps.

## What the switches cost

The [clean-room sketch](clean-room.md) made the layers look independent because a decision could set any address. Follow one option through [v2](design-v2.md) and the distinction between storing an address and understanding it matters.

A shop proposes releasing an animal after three calendar days. The decision sets a parameter and changes an expiry outcome. The outcome refers to that parameter and moves a state owned by a core term. Core can carry those targets opaquely. To preview the effects, check the units and bind approval to what will change, **somebody must understand the whole chain**. Switching off numbers leaves even an enabled behavior checker unable to interpret the timer.

There are useful modules inside the checker. The switches amount to a list of permitted kinds **and fields**, plus rules for combinations, disabled references, conversion previews and the interpretation of old receipts. All-on by default retains that entire second job. Neither example so far needs a repository to forbid a kind.

With one schema, keep the groups in help. Show the few fields relevant to the entry being written. Resolve every supplied target against its actual type. Keep the format version, stable identities, target baselines and stale-answer protection. Retire the active pack list, opaque dispatch, disable transitions and [C1d](round5-checks.md) for disabled features. An unreadable format still fails explicitly.

“Unused costs nothing” means no authoring or review work. The software still ships and tests all seven kinds. A pain alone may draw a hint. It owes no clerk, timer or test. Once a call exists, even a completely absent result path costs work. Trigger checks from the fact that creates the obligation, never from the presence of its answer.

## If packs survive, draw the boundaries here

| Boundary | Argument for separation | Where I would draw it |
|---|---|---|
| Parameter | A shop discussing abandoned holds may have no agreed duration. Keeping numbers separate discourages an agent from inventing one. | Put parameter in core. A refund ceiling matters before a refund flow exists. An unknown value can stay unknown. Making the kind available lets the first exact amount acquire a unit and a reason immediately. |
| Actor and flow | A clerk can have an explicit reason before anyone maps adoption. A supplier can provide a fact without performing a modeled step. | Keep actor with behavior, including term facts and states. The supplier is already part of that model. Allow the clerk alone under answer 4. A bare actor creates no duty to invent a flow. |
| Verification | Executing a shop’s expiry test has costs and needs a runner. A reader may only want to inspect the policy. | Keep optional `verify` on decision and parameter. Select execution separately. A shared duration can own a value test while the policy owns the midnight cutoff test. Plain `check` runs neither. |

## Three starts, one test

Give a new base the task of recording a skill that launches a detached session and immediately returns its id.

| Start | What it buys | How it fails |
|---|---|---|
| Core only | A firm boundary for the decision log. A typed call forces an explicit move into behavior. | The agent may finish with a perfectly valid decision about launching sessions. Nothing asks about silence. |
| All on | The agent can write the call immediately. A repository can still deliberately narrow its remit. | The same call can become inadmissible in another base. Every reader must know which configuration applied. |
| No packs | The same call always incurs the same obligations. Scope limits what a readiness report promises. | A shop loses the ability to reject a valid flow solely because it runs a glossary. An agent can still bury the launch in prose. |

The cut sheet’s B enables numbers and behavior. Here “all on” also makes contract declarations available. Execution always requires explicit selection. A template can teach the shop example under any start.

**What would change my mind?** In the trial once authorized, look for a real handoff where an unwanted but valid flow repeatedly creates review work despite narrow reports, and the owner needs writes refused. That would favor all-on with exclusions. Prefer core-only if exclusion is the common need and agents reliably cross the boundary on the first detached call. Missing a prose-only launch under every start would indict capture, not distinguish the defaults.

## Where the pieces rub against each other

The [field audit](round4-fields.md) counted places to write. The more useful measure here is how often two places can give different answers to the same question.

- **Reason and use.** A clerk may have a reason before a flow exists. Later the flow explains where the clerk acts. Keep the original reason and derive the list of uses. Making the author restate every flow’s reason on the actor would turn a useful early fact into maintenance.
- **Step and outcome.** If the launcher records a request before calling, that write survives a failed call. If it records the worker id only on acknowledgement, a failed launch has no id. Read step effects as common to every branch and outcome effects as additional. Listing the id in both places would let a global supply check pass while a failure handler reads an id it never got. Show both together for human inspection. A path prover would exceed the job.
- **Decision and parameter.** The option assigns three days. The parameter exposes the effective value. A timer consumes it. A second hand-entered “three days” in the flow or test inputs can drift. Bind the input by reference and keep the expected behavior independently testable.
- **Work and assent.** One missing timeout can be a hole, a question for the owner and a proposal waiting for assent. Show one item with all applicable descriptions. Parking the question leaves the hole. A missing route or a lone option remains advice. Replaying an agent choice after resuming a session changes no authority.

The published 74 omits four restored slots (actor reason, step reads and writes, parameter verification). On the same counting basis that makes 78. Dropping C1d leaves 17 checks plus six hints. Neither count measures how often a designer has to repeat a fact.

## Walk one detached run all the way through

**1. Capture the boundary.** Find the existing skill and inspect what returns immediately and what finishes later. Record a call from the launch step to the worker flow with `waits: false`. Record “return id” as the immediate continuation. Give the worker a completion for the finished report. If only an outside actor is known, leave the result description visibly incomplete. An empty list of declared completions must never make success coverage pass by default.

A writer can also use an ordinary outcome pointing to another flow. That means responsibility transfers. It evades call checks if the writer mistook the returned id for the entire job. At capture, ask who still needs the eventual result. Show the call or transfer interpretation in review. No checker can recover a missing call from an arbitrary sentence.

**2. Save and hand over.** Save the partial flow. Plain `check` can now say “Launch returns an id. Report completion, failure and silence have no handling action. Silence has no timing policy.” The continuation check can pass while result coverage fails. Group these findings under the launch. The agent can inspect the worker’s declared results. Who takes responsibility and how long to wait go to the owner when unknown.

**3. Review actual effects.** Offer caller polling, worker notification with receiving actions, or a bounded acceptance of no follow-up. Show what each leaves uncovered. A worker that goes silent cannot be relied on to announce its own silence. A notification option still needs someone watching the clock. Bind the cards, meaning, targets, effects and authority together. Cheap choices within a grant stay attributed to the agent and visible for veto. An unanswered proposal changes no effective policy.

**4. Trace the chosen design.** For example, suppose the owner chooses notification with a deadline. These are illustrative paths, each with an explicit continuation.

| Result covered at this call | Receiving action and continuation |
|---|---|
| Worker finishes report | Coordinator attaches the report to the originating request and completes it. |
| Worker fails | Coordinator sends the failure to the requester and ends the request as failed. |
| No result after the agreed duration from launch | Coordinator checks the run by id and escalates to the operator, who opens an investigation and completes the escalation. |

Show how the receiving action identifies the originating request. With two simultaneous launches, a common inbox alone tells nobody which request to close. A designer must inspect that association and what happens to a late report. Linked steps establish responsibility. They cannot prove delivery or correct matching at runtime.

**5. Ask precisely what is ready.** Check the named launch flow on a named snapshot, following the worker’s completions, receiving steps, timer and relevant decisions across area boundaries. Adding a new worker completion must reopen coverage even if the launch text never changed. Show separately whether the design is structurally complete, its policy is currently approved and a selected contract has current passing evidence. A proposed repair can pass the first while the old policy remains effective.

An accepted unbounded wait settles timing only. A bounded no-follow-up answer excuses exactly the named obligations, including timing only where explicitly waived. Print the approving decision, scope and missing actions beside the result. A new completion outside that scope still blocks. A pending exception, an ordinary deferral and a recipient without an action supply no coverage.

## Decision 1 · Recommended answer

**D — No packs.** Keep A (core only) for a deliberately restricted log, B (all kinds on) if repositories need exclusions, and C (template chooses) if those exclusions reliably follow repository type. D gives the same first capture as B and removes the continuing configuration burden.

**Cost to reverse later — medium, high if existing bases must shrink.** Start existing bases with everything enabled. Introducing restrictions then requires dependency checks, affected-entry previews and preserving the interpretation of earlier approvals. A narrower base needs recoverable conversion and batch review wherever meaning changes. Starting with switches and removing them later also requires reviewing what an old exclusion promised.

## Five further changes to v3

| Change | Why | What it removes or adds |
|---|---|---|
| Show the immediate return beside the eventual result at capture and review. | A worker id can look like success. | Adds a visible call-versus-transfer check for the writer. |
| Require a known result description before declaring call coverage complete. | An actor alone supplies no list of completions. | Removes the empty-list pass. |
| Show common effects once above conditional effects. | A failed launch may lack an id. | Adds a readable view of what each handler can rely on. |
| Follow dependencies from the claimed flow and group findings by obligation. | A remote change can break a local claim. | Adds the reason each dependency matters and removes repeated work items. |
| Match exceptions against the reviewed call and specific obligations. | Silence timing, missing handling and deferral have different effects. | Adds a visible limit to each waiver and prevents it spreading to new results. |

## Concerns for the owner

- No objection to answers 2–12. The main risk for the small prototype is starting with a hand-written call. That would skip the very mistake the trial needs to expose. Start with the real skill description and let the builder explain who acts when nothing arrives.

## Five-line summary

- Keep all seven kinds available from the first write.
- Let a modeled call trigger checks even when every result path is missing.
- Distinguish returning an id from handling the finished work.
- Show exactly what the owner accepted and what remains uncovered.
- Test the handoff from raw capture before replacing today’s ogy.
