### ogy-a1co MCP positional gap (2026-12-15)

Question and metric: named tool-value fidelity at the v3 MCP boundary. Adopt only
if genuine gaps fail with both slot names, previously valid inputs retain their
meaning, literal data is preserved, CLI/MCP output agrees, the frozen contract
passes and source is shorter than the committed safe fallback.

Baseline: argparse-mcp's argv construction loses positional identities and
confuses option syntax with data. The original missing-slot defect, injected
pinned-directory regression and overbroad dash refusal were corrected in earlier
rounds. The 225-line safe fallback still refused encodable literal values and
cards followed by a directory; said="--pending" still failed in argparse.
Treatment: one parser-derived argv encoder uses attached scalar values and a
separator before positional data, with repeated attached append values. Only
variable-nargs option items retain leading-dash protection. Empty required lists
and genuine caller gaps still fail; gap checks precede pinning. Pinned security
scanning stops at the separator, and batch containment accepts attached --file.

Pre-adoption probe: 12 real-fixture CLI comparisons passed, all six parser verbs
with default and flag-bearing calls. Old invocations and attached/delimited
invocations gave identical exit codes and output, including check findings,
preview, review cards and effective/pending answer writes. No per-verb fallback
was needed. Adapter source decreased from 225 to 221 lines; schemas did not change.

Acceptance observations: literal find lists ["-"], ["-1"], ["-.5"],
["hold", "-", "hold"], ["--", "hold"], ["--help"], ["--rev", "HEAD", "hold"]
and ["-h"] reach the real CLI unchanged in both modes. Pinned cases use a real
-kb directory. Exact show address "--" with directory "pain" reaches the address
lookup. Two real answer-event tests persist said="--pending" verbatim as an
effective answer, resolving ogy-4ocs5 for coordinator closure. Four review cases
preserve explicit, omitted and injected directories alongside valid card lists.
Parser-declared append options preserve repeated literal values in both modes.
Six unsafe variable-nargs card cases and four empty-list cases remain refused.
All-verb forwarding, actual stdio transport, genuine gap, optional suffix and
optional-only empty-call coverage remain. Thirty pinned context/readback/diff
cases retain exact CLI output. Shared fixtures retain exact nested attribution
and effective plus pending principle output through show and check.

Sensitivity, current treatment: removing the separator caused 13 failures;
separating scalar values 2; scanning beyond the separator for pinned flags 1;
bypassing the gap guard 6; removing card-item protection 6; separating append
values 2; dropping attached-file support 3. All seven scratch mutations were
restored byte-for-byte. These are deterministic regression observations, not
model-quality estimates. The paired ledger records the historical sensitivity
counts and the remaining pre-existing pinned first-slot directory convention.

Validation: all 292 tests passed with four workers and
--basetemp=/tmp/ogy-a1co-cause-final, including the unchanged tool snapshot.
Repository-wide Ruff check/format passed, Pyrefly reported zero errors and
lint-imports kept all eight contracts. No ontology or capture-quality claim is
made. Earlier 206/260/278-test results are superseded by these compatibility
observations; they did not establish literal-value support.
Verdict: adopt cause removal for all six verbs. The full gate, Git publication and
bead closure remain outside this lane's scope.
Record: ogy-a1co.
