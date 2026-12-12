# Read-only v3 checker against snapshot D

Untested as an agent eval: this is deterministic implementation validation, not a capture-quality comparison under the eval protocol.
The frozen input is `entries/`; the reference is `check.md`. No observation, policy approval or test evidence is claimed for those entries.

Run from the repository root:

```sh
just ogy3 check evals/T1-capture/sol/entries
just ogy3 check evals/T1-capture/sol/entries --ready flow/launch
```

Both exit 1. The first prints twelve C5d findings and two C5f findings. Each spawn in `flow/launch` and `flow/resume` owes
handling for the worker's report, failed, stopped and uncertain completions, generic failure and silence. Each call also owes
a known silence duration. No other selected check fires on snapshot D.

The implementation lives independently in `src/ogy/v3/`. `tests/test_v3.py` exercises the CLI and the module entry point;
`tests/fixtures/v3/` holds the shop example and delegated launches with and without handling. The regression adds a worker
completion without changing its caller and verifies that the previously ready caller becomes incomplete.

## Every difference from the paper check

| Difference | Reason |
|---|---|
| Plain check exits 1 rather than passing integrity and showing unfinished work. | Slice 1 explicitly requires exit 1 for findings; the design's separate handoff barrier is not implemented. |
| C5d prints six separate obligations per spawn rather than one grouped sentence per spawn. | One line per missing result identifies precisely what handling is owed. Coverage and the two call subjects match the paper. |
| C5d/C5f wording is shorter and imperative; it does not print snapshot D, assign owner/builder roles or describe accepted exceptions. | This slice prints check id, subject and missing action. Authority and accepted-gap matching are outside its scope. |
| C1c findings are absent for every Source listed in the paper. | Revision/location observation checks are outside the selected C1 typed-link checks. Sources load but are not inspected or executed. |
| C4a, C4b and C6a findings are absent for every subject listed in the paper. | Reason completeness, grounded reason chains and general parameter completeness are outside slice 1. Known timer duration is still checked by C5f. |
| C8a hints are absent for the five observed-policy decisions. | Decision alternatives are outside slice 1; decisions load and their typed references resolve. |
| The work display, overlapping status counts and owner question queue are absent. | This slice implements check and show, not computed work, answer, review or authority. |
| Readiness is structural for the selected checks only. `launch` and `resume` fail on C5d/C5f; `worker`, `inspect`, `stop`, `live-view` and `refresh` pass those checks. | The paper also blocks all seven flows on C4/C6 reasons or values. This slice does not claim approval, observation or verification, or follow data writers backwards. |
| Readiness prints scoped findings or ready, without the paper's dependency explanations, approval/evidence columns or grouped work labels. | The thin CLI follows outgoing dependencies, including callee completions, receiving flows and timers; broader claim presentation is deferred. |

C1, C5a, C5b, C5c, C5g and C5h produce no additional findings here, matching the paper's conclusions for those checks.
No comparison of capture quality or other agent metric was run.

## Follow-ups

- `docs/thoughts/rethink/design-v3.md`, sections 3–5: reconcile plain-handoff exit status and add claim presentation beyond the thin checker.
- `src/ogy/v3/calls.py`: slice 2 must match effective accepted gaps to each reviewed call/result/timing obligation (P5).
- `src/ogy/v3/cli.py`: reason, observation, approval and verification claims remain outside this slice.
