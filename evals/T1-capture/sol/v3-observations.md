# Phase 3 slice 3: source observations

Status: **untested as an agent eval**; deterministic CLI probe only (2026-12-13, ogy-kmhq).

Question: does C1c surface each uninspectable source while preserving existing structure findings?
Primary metric: deterministic acceptance failures, required zero. Adoption requires `just check`
green, the existing 46 identities unchanged and exactly 45 added observation identities.
No agent arms, blind scoring or capture-quality measurement ran.

`just ogy3 check evals/T1-capture/sol/entries` exits 1, with 91 findings:
45 C1c unknown source revisions, 12 C5d handling holes, 2 C5f timing holes and 32 C4/C6
reason/data findings. The existing 46 identities have no change. C1c is new because slice 3
inspects supplied Sources; unknown revisions cannot establish an observation. Each source
gets its own structured field path and printed diagnostic, including repeated sources of one entry.
The frozen capture was not edited. No observation is inferred from its working-copy files.

`tests/test_v3_observations.py` compares the full old identity set, covers committed locations,
duplicate Markdown heading anchors and line ranges, unknown/missing/unavailable sources,
checkout deletion/replacement/symlinks, committed symlinks/submodules and option-parent diffs.
Observation holes print during structural readiness but do not veto that claim. Plain check
still reports them and exits nonzero; the plain-check exit contract changes in slice 14.

The new findings all have check `C1c`, category `observation` and reason `unknown revision`:

| Entry | Field path |
|---|---|
| `decision/live-access` | `src[0].revision` |
| `decision/refresh-policy` | `src[0].revision` |
| `decision/resume-eligibility` | `src[0].revision` |
| `decision/selection` | `src[0].revision` |
| `decision/worker-restrictions` | `src[0].revision` |
| `flow/inspect` | `src[0].revision` |
| `flow/inspect` | `src[1].revision` |
| `flow/launch` | `src[0].revision` |
| `flow/launch` | `src[1].revision` |
| `flow/live-view` | `src[0].revision` |
| `flow/live-view` | `src[1].revision` |
| `flow/refresh` | `src[0].revision` |
| `flow/refresh` | `src[1].revision` |
| `flow/resume` | `src[0].revision` |
| `flow/stop` | `src[0].revision` |
| `flow/worker` | `src[0].revision` |
| `pain/panel-cannot-call-tools` | `src[0].revision` |
| `pain/quota-failure` | `src[0].revision` |
| `pain/unsafe-command-accidents` | `src[0].revision` |
| `parameter/activity-cap` | `src[0].revision` |
| `parameter/deepseek-model` | `src[0].revision` |
| `parameter/design-claude-model` | `src[0].revision` |
| `parameter/grok-model` | `src[0].revision` |
| `parameter/implement-effort` | `src[0].revision` |
| `parameter/implement-review-claude-model` | `src[0].revision` |
| `parameter/page-poll` | `src[0].revision` |
| `parameter/provider-order` | `src[0].revision` |
| `parameter/quota-fallback` | `src[0].revision` |
| `parameter/review-design-effort` | `src[0].revision` |
| `parameter/roles` | `src[0].revision` |
| `parameter/scout-claude-model` | `src[0].revision` |
| `parameter/scout-codex-model` | `src[0].revision` |
| `parameter/scout-effort` | `src[0].revision` |
| `parameter/web-idle` | `src[0].revision` |
| `parameter/web-port` | `src[0].revision` |
| `parameter/web-start-wait` | `src[0].revision` |
| `parameter/work-codex-model` | `src[0].revision` |
| `parameter/worker-timeout` | `src[0].revision` |
| `parameter/worker-timeout` | `src[1].revision` |
| `term/attempt` | `src[0].revision` |
| `term/harness` | `src[0].revision` |
| `term/owner` | `src[0].revision` |
| `term/role` | `src[0].revision` |
| `term/session` | `src[0].revision` |
| `term/transcript` | `src[0].revision` |
