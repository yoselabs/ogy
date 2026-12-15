### ogy-v18c4 Parallel eval record merges (2026-12-15)

**Untested as an agent eval**; deterministic regression only. Question: can union
preserve independent multi-line records in both eval files? Primary engineering
metric: missing or duplicated record lines and attribute-free control failures;
adopt at zero with distinct heading and last line per record.
The original single-line test missed union's shared-boundary refinement. Replacing
its fixture with multi-line records first produced two expected union failures
and two passing conflict controls. The new prefix guard then rejected both old
branch records before they were rewritten; historical records were untouched.
`tests/test_eval_merges.py` exercises repository merges and direct
`git merge-file --union` through git_porcelain, in both files and insertion
positions. Without the convention the direct driver shares the final sentence
and collapses paragraphs. With it both complete bodies survive exactly once,
including identical final sentences, headings and unique closing markers.
The pure prefix guard checks only records before the first legacy entry and has
synthetic missing-heading, missing-marker, mismatched-marker and multiple-record cases.
Validation: all 28 merge/shape cases pass; `just lint`, `just typecheck`
and `just ogy check` pass (lint needed one formatting correction). No model comparison or performance claim.
WHAT ELSE: coordinator full `just check` and delivery remain; concurrent edits to
historical records remain unsafe under union and must be new correction records.
Record: ogy-v18c4.
