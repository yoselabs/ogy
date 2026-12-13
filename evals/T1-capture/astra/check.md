# Delegate · paper check

Snapshot D is the supplied working-copy capture in entries, format v3. Constitution selector is area/custody. Placement is recorded here as tool metadata. Entry keys follow §8.

- **area/custody** contains `actor/delegate`, `area/coordination`, `area/custody`, `area/runtime`, `decision/access`, `decision/uncertain-stop`, `decision/write-scope`, `flow/stop`, `pain/overreach`, `pain/wrong-process`.
- **area/coordination** contains `actor/coordinator`, `actor/requester`, `decision/follow-up`, `decision/late-result`, `decision/silence`, `flow/launch`, `flow/resume`, `pain/lost-work`, `parameter/deadline`, `term/invocation`, `term/owner`, `term/session`.
- **area/runtime** contains `actor/host`, `actor/page`, `actor/service`, `actor/supervisor`, `decision/fallback`, `decision/spend`, `flow/dispatch`, `flow/idle-shutdown`, `flow/inspect`, `flow/live`, `flow/open-page`, `flow/worker`, `pain/blocked-role`, `pain/stale-service`, `parameter/activity-cap`, `parameter/brief-limit`, `parameter/field-limit`, `parameter/idle`, `parameter/order`, `parameter/port`, `parameter/provider-profiles`, `parameter/providers`, `parameter/quota`, `parameter/refresh`, `parameter/role-profiles`, `parameter/roles`, `parameter/scope`, `parameter/startup`, `term/environment`, `term/harness`.

## Plain check · integrity passes

52 entries. No refusal or broken link. The base can be handed over with holes. Every row below concerns D. No selected contracts, evidence claims, approved prescriptions, effective exceptions, parked work or waiting proposals. No hints identified under the readings in notes.md.

### Structure · hole and to ask

| Check | Subject | Finding and next action |
|---|---|---|
| C5d | flow/launch#steps/spawn | No handler for flow/worker#outcomes/prepare/skip (Exited before execution without writing a new result). Owner to assign follow-up. |
| C5d | flow/launch#steps/spawn | No handler for flow/worker#outcomes/finalize/unsafe (Unknown outcome recorded). Owner to assign follow-up. |
| C5d | flow/launch#steps/spawn | No handler for flow/worker#outcomes/finalize/cancelled (Stopped result recorded). Owner to assign follow-up. |
| C5d | flow/launch#steps/spawn | No handler for flow/worker#outcomes/finalize/failed (Failed result recorded). Owner to assign follow-up. |
| C5d | flow/launch#steps/spawn | No handler for flow/worker#outcomes/finalize/report (Done result available in the registry). Owner to assign follow-up. |
| C5d | flow/launch#steps/spawn | No handler for call failure after dispatch. Owner to assign failure reporting. |
| C5d | flow/launch#steps/spawn | No handler for silence. Owner to name an independent observer and action. |
| C5f | flow/launch#steps/spawn | No silence duration or effective unbounded exception. Owner to specify timing. |
| C5d | flow/resume#steps/spawn | No handler for flow/worker#outcomes/prepare/skip (Exited before execution without writing a new result). Owner to assign follow-up. |
| C5d | flow/resume#steps/spawn | No handler for flow/worker#outcomes/finalize/unsafe (Unknown outcome recorded). Owner to assign follow-up. |
| C5d | flow/resume#steps/spawn | No handler for flow/worker#outcomes/finalize/cancelled (Stopped result recorded). Owner to assign follow-up. |
| C5d | flow/resume#steps/spawn | No handler for flow/worker#outcomes/finalize/failed (Failed result recorded). Owner to assign follow-up. |
| C5d | flow/resume#steps/spawn | No handler for flow/worker#outcomes/finalize/report (Done result available in the registry). Owner to assign follow-up. |
| C5d | flow/resume#steps/spawn | No handler for call failure after dispatch. Owner to assign failure reporting. |
| C5d | flow/resume#steps/spawn | No handler for silence. Owner to name an independent observer and action. |
| C5f | flow/resume#steps/spawn | No silence duration or effective unbounded exception. Owner to specify timing. |
| C6a | parameter/deadline | Value and unit unknown. Owner to supply both or review an explicit timing exception and withdraw the unused draft if appropriate. |

Both spawns keep the allocated request even on immediate error. Only acknowledgement gives the coordinator a usable return id. Resume also records the successor. These immediate paths satisfy C5c. A classified failure record and failure of the call itself are distinct obligations. Each worker completion has a description. No continuation on either spawn has `covers`.

The worker persists results and may send a desktop notice. The skill explains what to report on inspection. Neither establishes who must inspect a run after the caller exits. The page refresh, idle period, startup budget and worker watchdog cannot discharge C5f here.

### Observation only · agent repairs

Each source location was readable in the supplied material. No immutable revision was supplied. The following 87 rows block checked observation only. Recheck locations against the pinned copy before making that claim.

| Check | Entry | Source and next action |
|---|---|---|
| C1c | decision/access | input/delegate/src/delegate/server.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/access | input/delegate/src/delegate/web.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/fallback | input/delegate/src/delegate/worker.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/fallback | input/delegate/src/delegate/routing.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/follow-up | input/delegate/skills/delegate/SKILL.md — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/follow-up | input/delegate/src/delegate/worker.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/late-result | input/delegate/src/delegate/registry.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/late-result | input/delegate/src/delegate/server.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/spend | input/delegate/src/delegate/harnesses.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/spend | input/delegate/src/delegate/routing.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/uncertain-stop | input/delegate/src/delegate/panel.html — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/uncertain-stop | input/delegate/skills/delegate/SKILL.md — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/write-scope | input/delegate/src/delegate/server.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | decision/write-scope | input/delegate/src/delegate/routing.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/dispatch | input/delegate/src/delegate/server.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/dispatch | input/delegate/src/delegate/upgrade.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/dispatch | input/delegate/src/delegate/web.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/dispatch | input/delegate/README.md — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/idle-shutdown | input/delegate/src/delegate/web.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/idle-shutdown | input/delegate/src/delegate/panel.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/inspect | input/delegate/skills/delegate/SKILL.md — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/inspect | input/delegate/src/delegate/server.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/inspect | input/delegate/src/delegate/registry.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/inspect | input/delegate/src/delegate/__main__.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/launch | input/delegate/skills/delegate/SKILL.md — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/launch | input/delegate/src/delegate/server.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/launch | input/delegate/src/delegate/routing.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/launch | input/delegate/src/delegate/harnesses.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/launch | input/delegate/src/delegate/worker.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/live | input/delegate/README.md — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/live | input/delegate/src/delegate/web.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/live | input/delegate/src/delegate/panel.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/live | input/delegate/src/delegate/panel.html — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/open-page | input/delegate/src/delegate/web.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/resume | input/delegate/skills/delegate/SKILL.md — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/resume | input/delegate/src/delegate/server.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/resume | input/delegate/src/delegate/registry.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/resume | input/delegate/src/delegate/worker.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/stop | input/delegate/src/delegate/worker.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/stop | input/delegate/src/delegate/registry.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/stop | input/delegate/src/delegate/server.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/stop | input/delegate/src/delegate/__main__.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/stop | input/delegate/src/delegate/web.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/stop | input/delegate/src/delegate/panel.html — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/stop | input/delegate/skills/delegate/SKILL.md — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/worker | input/delegate/src/delegate/worker.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/worker | input/delegate/src/delegate/policy.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/worker | input/delegate/src/delegate/harnesses.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/worker | input/delegate/src/delegate/routing.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/worker | input/delegate/src/delegate/registry.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/worker | input/delegate/src/delegate/shell.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/worker | input/delegate/src/delegate/matchers.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | flow/worker | input/delegate/skills/delegate/_vendor/any_agent/supervisor.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | pain/blocked-role | input/delegate/src/delegate/routing.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | pain/blocked-role | input/delegate/src/delegate/worker.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | pain/lost-work | input/delegate/skills/delegate/SKILL.md — revision unknown. Agent to obtain a pinned copy. |
| C1c | pain/lost-work | input/delegate/README.md — revision unknown. Agent to obtain a pinned copy. |
| C1c | pain/overreach | input/delegate/src/delegate/policy.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | pain/overreach | input/delegate/src/delegate/shell.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | pain/overreach | input/delegate/src/delegate/matchers.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | pain/stale-service | input/delegate/README.md — revision unknown. Agent to obtain a pinned copy. |
| C1c | pain/stale-service | input/delegate/src/delegate/upgrade.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | pain/wrong-process | input/delegate/src/delegate/registry.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | pain/wrong-process | input/delegate/src/delegate/worker.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/activity-cap | input/delegate/src/delegate/registry.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/brief-limit | input/delegate/src/delegate/server.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/field-limit | input/delegate/src/delegate/server.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/idle | input/delegate/src/delegate/web.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/order | input/delegate/src/delegate/routing.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/port | input/delegate/src/delegate/web.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/provider-profiles | input/delegate/src/delegate/routing.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/providers | input/delegate/src/delegate/harnesses.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/quota | input/delegate/src/delegate/routing.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/refresh | input/delegate/src/delegate/panel.html — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/role-profiles | input/delegate/src/delegate/routing.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/roles | input/delegate/src/delegate/routing.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/scope | input/delegate/src/delegate/server.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | parameter/startup | input/delegate/src/delegate/web.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | term/environment | input/delegate/src/delegate/harnesses.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | term/environment | input/delegate/src/delegate/web.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | term/environment | input/delegate/src/delegate/upgrade.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | term/harness | input/delegate/src/delegate/harnesses.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | term/invocation | input/delegate/src/delegate/server.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | term/invocation | input/delegate/src/delegate/__main__.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | term/owner | input/delegate/README.md — revision unknown. Agent to obtain a pinned copy. |
| C1c | term/session | input/delegate/src/delegate/registry.py — revision unknown. Agent to obtain a pinned copy. |
| C1c | term/session | input/delegate/src/delegate/worker.py — revision unknown. Agent to obtain a pinned copy. |

### Work without additional diagnostic ids

- **Owner, to ask** — decision/access, decision/fallback, decision/follow-up, decision/late-result, decision/silence, decision/spend, decision/uncertain-stop, decision/write-scope. See owner-questions.md for consequences.
- **Agent** — recover revisions, then draft explicit receiving actions, correlation, timing and coverage for review once the owner selects a policy. No grant or assent is recorded.
- **Waiting** — none. Observed defaults and candidate options confer no authority.

## Is each flow ready on D?

**No flow has established approval.** C10a in the table applies when claiming the candidate as approved. There is no effective answer snapshot for these meanings. No C9d conflict. Observation would fail separately for each flow's C1c sources and those of its dependencies. Verification is unselected throughout. Plain check requests neither approval nor execution.

Each row includes its steps, actors, reasons and referenced settings. Fact dependencies include the writers or outside providers of the named inputs and the relevant session transitions. A writer's unrelated downstream obligations stay with its caller. A caller supplies a start for worker and open-page. Responsibility for a callee's return follows the call outward from the caller.

| Flow | Structure | Approval claim | Dependencies and reason |
|---|---|---|---|
| flow/dispatch | Blocked | C10a | Routes to launch, resume, inspect and stop, inheriting both sets of C5d/C5f and shared C6a. Its separate waiting call to open-page handles reachability, failure and silence using startup. |
| flow/launch | Blocked | C10a | Role, provider, preference and readiness inputs select work. Spawn calls worker, so all launch rows apply. Decision/silence uses deadline (C6a). Write scope, spend, fallback, follow-up and late delivery affect this work. |
| flow/resume | Blocked | C10a | Reads reconciled status, saved request, vendor reference and previous successor to authorize a new run. Calls worker again. All resume rows and the same C6a apply. Access and retained permissions also matter. |
| flow/worker | Complete | C10a | Uses the allocated request, selection, host readiness, identity and stop evidence. Quota, write scope, spend, activity cap and fallback affect execution. The two callers owe the missing handlers. |
| flow/inspect | Complete | C10a | Scope and access select records. Reads allocation, worker records and host observations to reconcile state. No promise to initiate inspection after launch. |
| flow/stop | Complete | C10a | Access, run identity and host observations govern targeting. The uncertain-stop choice affects the displayed report. |
| flow/live | Complete | C10a | Uses the shared URL, session records and refresh interval. Transfers a requested stop to flow/stop, including its access and uncertainty policy. |
| flow/open-page | Complete | C10a | Dispatch supplies the start. Port and host reachability determine the endpoint. The caller handles failure and silence. |
| flow/idle-shutdown | Complete | C10a | Listener check reads current statuses and host activity against idle. This governs the shared listener only. |

“Complete” here means no declared structural blocker. No row establishes runtime correctness or approval. Owner review is needed for every C10a claim.
