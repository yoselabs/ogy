### ogy-a1co MCP positional gap (2026-12-15)

Question and metric: positional call fidelity at the v3 MCP boundary. Adopt only
if named gaps fail with both slot names, valid prefixes and complete calls retain
their meaning, CLI/MCP output agrees and the frozen tool contract passes.

Baseline: entry calls reported unrelated snapshot integrity failures after
shifting the directory into the address slot. The earlier context success was the
CLI's intended directory-only convention; the earlier guard and expectation were
wrong, as Astra round 1 identified. Twelve real-repository context/readback/diff
regressions failed before the round 1 correction.
Treatment: a parser-derived positional guard on caller values before pinning,
allowing scalar aliases only when CLI normalization proves their meanings equal.
The parser's positional types are applied before comparison, preserving ./ and
trailing-slash spellings. Greedy option consumption is checked again after pinning
without treating injected defaults as caller-supplied gaps.
Round 2 uses one parser-derived token predicate for positional strings, positional
list items and option-list items. The parser classifies negative numbers and
single `-` as data unless its own option declarations say otherwise. Token
validation runs after pinned directory resolution, while caller-gap validation
remains before it. The old blanket prefix refusal was a compatibility regression.
Six verbs × two modes are tested for complete forwarding and every applicable gap
or optional suffix; stdio show/review and pinned review also exercise empty calls.
Thirty real-repository view cases exercise default, explicit and differently
spelled directories, comparing exact context/readback/diff results to the CLI.
Shared fixtures compare exact exit codes and output for nested attribution and
effective plus pending constitutional choices through both show and check.

Initial sensitivity: five scratch mutations were detected. Guard bypass: 8 failed;
overstrict omission handling: 3 failed; lost argument forwarding: 12 failed;
lost MCP output: 4 failed; lost pending principle display: 2 failed.
Each mutation was restored exactly before proceeding. These counts describe
deterministic regression sensitivity, not model quality or statistical confidence.
Round 1 mutations: lost directory alias recognition caused 9 failures in the
initial spelling matrix; lost dash protection 12; lost empty-list protection 4;
lost greedy-option protection 3; overstrict greedy refusal 2. Every source change
was restored byte-for-byte. The expanded spelling cases failed 12 times before
parser-declared type conversion was included.
Round 2 sensitivity: the eight dash-data acceptance cases and six option-list
refusal cases were observed red first. Four scratch mutations caused 8 failures
(broad prefix refusal), 4 (raw directory syntax checking), 6 (missing option-list
protection), and 4 (ignoring negative-number option declarations). Each mutation
was restored exactly. Live CLI observations verify word order, duplicates, parsed
directory and unchanged valid cards, rather than merely checking successful exits.

Validation: the final requested four-worker suite passed all 260 tests with
`--basetemp=/tmp/ogy-a1co-r1-expanded-final`, including all 30 directory-only view
cases. Repository-wide Ruff check and format passed; Pyrefly reported zero errors;
lint-imports kept all eight contracts. The snapshot remains unchanged. Deterministic
probe results and precise inputs, wrong argv, outcome and suggested fixes for the
unchanged scalar option and pinned first-slot convention edges are in the paired
ledger record. Optional positional defaults were checked and retain CLI meaning.
Round 2 final validation: all 278 tests passed in the requested four-worker suite
with `--basetemp=/tmp/ogy-a1co-r2-final`, including the unchanged tool snapshot.
Repository-wide Ruff check/format passed, Pyrefly reported zero errors and
lint-imports kept all eight contracts. Acceptance explicitly includes words=["-"],
["-1"], ["-.5"] and ["hold", "-", "hold"] in both modes, with the pinned cases
also selecting a real directory named -kb inside the repository.
Verdict: adopt; round 2's compatibility cases and static checks are green.
The earlier 206-test result did not justify the wrong pinned expectations, nor did
the round 1 result justify the blanket dash refusal.
The full gate, commits, pushes and bead closure are outside this lane's scope.
Record: ogy-a1co.
