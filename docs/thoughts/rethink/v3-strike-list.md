Outcome: decision `software/ontology/decision/v3-proposed-sections`, answered `merged` on 2026-12-14: strike six, cut two down in ogy-dqfo, keep nine agreed.

# v3: the 17 proposed sections, one line each (strike list, 2026-12-14)

These sections of `design-v3.md` are marked "(proposed, slice N)". Astra wrote them while the owner was away, and slices 1–14 are built on them. Strike any you do not want. The rest become agreed. A struck section is taken out of the spec, and its slice's code is listed for removal.

Reply with the numbers to strike, for example `strike 7, 12`, or `none`.

| # | Slice | Section (design-v3 line) | What it says |
|---|---|---|---|
| 1 | 1 | Snapshot reader syntax (675) | `check` and `show` take `--rev`; `.` is the working copy; a revision resolves once to a Git tree; a target outside the repository is refused. |
| 2 | 2 | Structured finding metadata (529) | Every finding carries the snapshot context, its category, the responsible party and the next action. |
| 3 | 2 | Accepted-gap snapshot syntax (808) | The prototype reads an effective answer as `decision.answer: {chose: <option>}`; this is supplied data, not proof of the owner's authority, until a history adapter exists. |
| 4 | 3 | Source inspection (502) | Each source is checked on its own; a missing revision, commit, location or anchor blocks observation of that source only. |
| 5 | 4 | Effective assignment comparison (748) | Conflicting values are compared only after effective answers; a pending proposal prescribes nothing (agreed 5 days and proposed 3 days do not conflict). |
| 6 | 5 | Approved meaning requests (780) | A readiness claim may require approval over named fields of an entry; with no request, nothing is missing. |
| 7 | 6 | Evidence claims (109) | An explicit claim names a verify step and an optional recorded result (pass, fail, not run, unavailable); declaring a contract alone claims nothing. |
| 8 | 7 | Selected execution (137) | `--run HOST#verify/N` runs one declared check on request; plain check, readiness without `--run`, and help never launch anything. |
| 9 | 8 | Definition and route hints (267) | Hint when two terms or facts carry the same definition (after normalising); never merge them. |
| 10 | 9 | Coverage and choice hints (211) | Hints for consumers that are not linked, and for deferred work an effective option names explicitly. |
| 11 | 10 | Transaction previews (304) | `put --preview` validates a batch without saving; no writer, history or authority claim yet. |
| 12 | 10 | Area placement (323) | An entry's area may stay `unknown` in a draft; identity fills stay refused; previews use the same reserved-id and collision checks. |
| 13 | 11 | Stale inspection (449) | A preview can carry an inspection envelope for save validation; a bare list stays an unsaveable preview. |
| 14 | 12 | Protected batch interface (579) | A preview takes typed members, answers, claims and a receipt in memory, before durable history exists. |
| 15 | 13 | Computed work display (367) | Count work items, not entries: each finding and each pending proposal or answer is one item. |
| 16 | 13 | Status-first lines (375) | Every work line starts with `status:`; findings keep their check code first. |
| 17 | 14 | Barrier display (411) | Plain `check` exits 0 for ordinary findings and waiting work; integrity problems exit 3, usage 2, unavailable 4, a blocked named claim 1. |

Note on #3: this is the projection that the merged ogy-urj6 bead questioned. It stays until ogy-pl65 and slice rows 19 and 21 replace it, and phase 4 waits on that.
