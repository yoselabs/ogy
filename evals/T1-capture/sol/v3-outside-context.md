# Outside-scope diagnostic context (ogy-q8iz)

Untested as an agent eval. Deterministic CLI comparison only.
Because one-owner-per-fact, outside findings reuse the registered `Finding.details()`
metadata, as plain and scoped findings already do. No new formatter or finding policy.

The comparison ran plain check and readiness for every live flow on all three v3
fixture directories, frozen T1 and each of the seven gap-decision YAML variants
overlaid individually on delegate-missing, as in `tests/test_v3_checks.py`.
The before arm used the original render method (only the added details call removed);
the after arm used the updated method. Exit codes and every other line matched.
Repeated pairs are listed once, with every affected command below.
`<gap-variants>/<name>` denotes the temporary delegate-missing copy with that variant.

```text
40 CLI cases; 57 changed line occurrences; 10 distinct line pairs.
T1: {'C1c': 45, 'C4a': 14, 'C4b': 17, 'C5d': 12, 'C5f': 2, 'C6a': 1, 'C8a': 5}

Commands:
check <gap-variants>/parameter-reason --ready flow/launch
check <gap-variants>/parameter-reason --ready flow/worker
Before: outside: C1 decision/deadline-policy#options/patch/parameter/deadline target decision/missing must resolve to pain/decision  | affected: decision/deadline-policy#options/patch/parameter/deadline, parameter/deadline, decision/missing, decision/deadline-policy#options/patch
After:  outside: C1 decision/deadline-policy#options/patch/parameter/deadline target decision/missing must resolve to pain/decision  | category: structure | snapshot: . | responsible: agent | next: Repair the typed reference or local selection. | affected: decision/deadline-policy#options/patch/parameter/deadline, parameter/deadline, decision/missing, decision/deadline-policy#options/patch

Commands:
check evals/T1-capture/sol/entries --ready flow/inspect
check evals/T1-capture/sol/entries --ready flow/launch
check evals/T1-capture/sol/entries --ready flow/live-view
check evals/T1-capture/sol/entries --ready flow/refresh
check evals/T1-capture/sol/entries --ready flow/resume
check evals/T1-capture/sol/entries --ready flow/stop
check evals/T1-capture/sol/entries --ready flow/worker
Before: outside: C1c term/harness src[0].revision: source has unknown revision; location not inspected | affected: term/harness
After:  outside: C1c term/harness src[0].revision: source has unknown revision; location not inspected | category: observation | snapshot: . | responsible: agent | next: Supply an inspectable source location and revision. | affected: term/harness

Commands:
check evals/T1-capture/sol/entries --ready flow/inspect
check evals/T1-capture/sol/entries --ready flow/launch
check evals/T1-capture/sol/entries --ready flow/live-view
check evals/T1-capture/sol/entries --ready flow/refresh
check evals/T1-capture/sol/entries --ready flow/resume
check evals/T1-capture/sol/entries --ready flow/stop
check evals/T1-capture/sol/entries --ready flow/worker
Before: outside: C1c term/owner src[0].revision: source has unknown revision; location not inspected | affected: term/owner
After:  outside: C1c term/owner src[0].revision: source has unknown revision; location not inspected | category: observation | snapshot: . | responsible: agent | next: Supply an inspectable source location and revision. | affected: term/owner

Commands:
check evals/T1-capture/sol/entries --ready flow/inspect
check evals/T1-capture/sol/entries --ready flow/launch
check evals/T1-capture/sol/entries --ready flow/live-view
check evals/T1-capture/sol/entries --ready flow/refresh
check evals/T1-capture/sol/entries --ready flow/resume
check evals/T1-capture/sol/entries --ready flow/stop
check evals/T1-capture/sol/entries --ready flow/worker
Before: outside: C1c term/role src[0].revision: source has unknown revision; location not inspected | affected: term/role
After:  outside: C1c term/role src[0].revision: source has unknown revision; location not inspected | category: observation | snapshot: . | responsible: agent | next: Supply an inspectable source location and revision. | affected: term/role

Commands:
check evals/T1-capture/sol/entries --ready flow/inspect
check evals/T1-capture/sol/entries --ready flow/launch
check evals/T1-capture/sol/entries --ready flow/live-view
check evals/T1-capture/sol/entries --ready flow/refresh
check evals/T1-capture/sol/entries --ready flow/resume
check evals/T1-capture/sol/entries --ready flow/stop
check evals/T1-capture/sol/entries --ready flow/worker
Before: outside: C1c term/transcript src[0].revision: source has unknown revision; location not inspected | affected: term/transcript
After:  outside: C1c term/transcript src[0].revision: source has unknown revision; location not inspected | category: observation | snapshot: . | responsible: agent | next: Supply an inspectable source location and revision. | affected: term/transcript

Commands:
check <gap-variants>/parameter-reason --ready flow/launch
check <gap-variants>/parameter-reason --ready flow/worker
Before: outside: C4a decision/deadline-policy supply a known reason | affected: decision/deadline-policy
After:  outside: C4a decision/deadline-policy supply a known reason | category: structure | snapshot: . | responsible: agent | next: Recover the reason; propose any remaining choice. | affected: decision/deadline-policy

Commands:
check <gap-variants>/parameter-reason --ready flow/launch
check <gap-variants>/parameter-reason --ready flow/worker
Before: outside: C4b decision/deadline-policy#options/patch/parameter/deadline ground the reason chain in a pain or settled constitution decision | affected: decision/deadline-policy#options/patch/parameter/deadline, parameter/deadline, decision/deadline-policy#options/patch
After:  outside: C4b decision/deadline-policy#options/patch/parameter/deadline ground the reason chain in a pain or settled constitution decision | category: structure | snapshot: . | responsible: agent | next: Trace the reason to a pain or settled constitution decision. | affected: decision/deadline-policy#options/patch/parameter/deadline, parameter/deadline, decision/deadline-policy#options/patch

Commands:
check tests/fixtures/v3/delegate-missing/entries --ready flow/launch
check tests/fixtures/v3/delegate-missing/entries --ready flow/worker
check <gap-variants>/accepted --ready flow/launch
check <gap-variants>/accepted --ready flow/worker
check <gap-variants>/foreign-coverage --ready flow/foreign
check <gap-variants>/foreign-coverage --ready flow/launch
check <gap-variants>/foreign-coverage --ready flow/worker
check <gap-variants>/new-worker --ready flow/launch
check <gap-variants>/new-worker --ready flow/worker
check <gap-variants>/parameter-reason --ready flow/launch
check <gap-variants>/parameter-reason --ready flow/worker
check <gap-variants>/resume --ready flow/launch
check <gap-variants>/resume --ready flow/resume
check <gap-variants>/resume --ready flow/worker
check <gap-variants>/rogue --ready flow/launch
check <gap-variants>/rogue --ready flow/rogue
check <gap-variants>/rogue --ready flow/worker
check <gap-variants>/second --ready flow/launch
check <gap-variants>/second --ready flow/worker
Before: outside: C6b parameter/deadline declare a consumer | affected: parameter/deadline
After:  outside: C6b parameter/deadline declare a consumer | category: hint | snapshot: . | responsible: owner | next: ask: What choice should govern parameter/deadline (C6b)? | affected: parameter/deadline

Commands:
check <gap-variants>/parameter-reason --ready flow/launch
check <gap-variants>/parameter-reason --ready flow/worker
Before: outside: C7a decision/deadline-policy#options/patch/pain/timeout-needed link a response, proposal or explicit deferral | affected: decision/deadline-policy#options/patch/pain/timeout-needed, pain/timeout-needed, decision/deadline-policy#options/patch
After:  outside: C7a decision/deadline-policy#options/patch/pain/timeout-needed link a response, proposal or explicit deferral | category: hint | snapshot: . | responsible: owner | next: ask: What choice should govern decision/deadline-policy#options/patch/pain/timeout-needed (response)? | affected: decision/deadline-policy#options/patch/pain/timeout-needed, pain/timeout-needed, decision/deadline-policy#options/patch

Commands:
check <gap-variants>/parameter-reason --ready flow/launch
check <gap-variants>/parameter-reason --ready flow/worker
Before: outside: C8a decision/deadline-policy single option without a fill-in; provide alternatives | affected: decision/deadline-policy
After:  outside: C8a decision/deadline-policy single option without a fill-in; provide alternatives | category: hint | snapshot: . | responsible: owner | next: ask: What choice should govern decision/deadline-policy (options)? | affected: decision/deadline-policy
```
