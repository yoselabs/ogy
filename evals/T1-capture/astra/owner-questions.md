# Owner review · D

**Agent decisions I would make now — none.** There is no effective grant. These choices affect loss of work, disclosure, cost, permission or a user's ability to rely on a stop. Looking up sources, tracing result names and checking references are analyst work. They need no policy answer.

Each question below is an open decision. Options describe consequences for review. No changes, exceptions or selections have been activated. Once scope and values are known, display the exact patches and bind them to review before answering.

## decision/follow-up · Owner

**Who takes responsibility for eventual outcomes of run and resume?**

The coordinator receives an id and link immediately. Later the worker may record done, failed, stopped or unknown, exit before execution, fail outside the result path or never answer. The macOS notice is optional and the live view needs a viewer. For polling, specify cadence and who takes over after disconnect. For notification, name the receiver and independent watcher. Either needs an action for every result, including an unavailable transcript. For an exception, list each covered call, run or scope and each omitted action. Any new completion would remain uncovered.

- **poll** — Coordinator polls by id, matches the result to the request and reports it. Provide a successor when the caller exits.
- **notify** — Send results and failures to a durable receiver. Assign an independent watcher for missing results.
- **exception** — For explicitly reviewed calls only, accept missing result, failure and silence handling. Unnoticed loss is possible. Timing requires a separate choice.

## decision/silence · Owner

**When is an outstanding detached result overdue?**

Name the investigator, escalation recipient and action if nothing arrives. The worker has no overall timeout by default. Its stall detection and the page startup timeout say nothing about this wait. An exception for result handling alone leaves timing open.

- **bounded** — Specify a duration and unit from launch for the responsible party to investigate.
- **unbounded** — Explicitly accept an unbounded wait for named calls, leaving handling obligations open.

## decision/late-result · Owner

**What happens when a result arrives after escalation or a resume?**

Consider two runs under one parent and a resumed run with a new id. A title or shared vendor conversation alone cannot identify which request to close. The code stores records separately but does not settle who needs a late update.

- **attach** — Attach to the original request by run id and alert the responsible party to reconcile any successor.
- **archive** — Preserve the late result under its original id for inspection without another notice. A requester could miss it.

## decision/access · Owner

**Which sessions may another parent inspect, stop or resume?**

The parent filter defaults to this caller. The live link shows machine-wide data and permits stops. MCP lookup can resume across parents. A display name or unverified thread id cannot establish permission.

- **machine** — Keep machine-wide lookup and controls, including the shared view and stop capability.
- **parent** — Restrict visibility and control to a verified parent and define recovery for unscoped sessions.
- **split** — Allow shared inspection but require separate authority to stop or resume.

## decision/write-scope · Owner

**Does explicit provider selection also authorize workspace writes?**

An explicit model request currently changes write access relative to a read-only role. The user may have intended only to choose a model. A resumed request retains its scope.

- **current** — Keep workspace writes for explicit requests and implement, read-only for other roles. Preserve scope on resume.
- **restricted** — Require separate write authorization for explicit requests. Default those runs to read-only.

## decision/fallback · Owner

**May quota fallback send prior work to another ready provider?**

The implementation can include a previous attempt result in the next prompt after quota failure. Earlier edits may still be present. Confirm which provider boundaries may be crossed.

- **automatic** — Continue in configured order with prior attempt details and a warning about possible edits.
- **confirm** — Stop at quota and require approval before another provider receives prior work.

## decision/spend · Owner

**Which providers may consume credit without a further cost decision?**

Readiness and login do not establish permission to spend. No budget or price ceiling is supplied. This affects initial choice and retry.

- **ready** — Continue to route by readiness and configured order, with an exact free-model check for DeepSeek only. Other costs may be unknown.
- **free** — Exclude paid and unknown-price routes until specifically authorized. Some roles may have no usable candidate.

## decision/uncertain-stop · Owner

**How should the live page report an uncertain stop with no reported survivors?**

The API returns survivors and uncertainty separately. The skill requires candor and the CLI treats either as a problem. The page currently checks survivors alone. I recommend warn because an unverified identity leaves the stop unconfirmed.

- **warn** — Display uncertainty and request inspection even if the survivor list is empty.
- **existing** — Keep the current clean indication based on survivors alone, risking false reassurance.
