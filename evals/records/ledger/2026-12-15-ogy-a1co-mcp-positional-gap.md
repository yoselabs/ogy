### ogy-a1co MCP positional gap (2026-12-15)

Question: can the v3 MCP boundary preserve named tool values when generating CLI
argv, refusing genuine positional gaps without changing tool schemas?
Primary metric: positional call fidelity, measured by deterministic regressions.
Adoption rule: preserve previously valid calls, accept literal positional and
scalar-option data, refuse ambiguous gaps with both slot names, keep CLI output
parity and the frozen tool snapshot, and use less source than the safe fallback.

Scenario: [1] Show a directory without an address. [2] Supply every positional of
each verb. [3] Omit optional suffixes. [4] Read nested option references and an
effective constitutional choice beside a pending choice through show/check.
[5] Search for dash-prefixed words and a literal delimiter. [6] Record an answer
whose said value resembles an option. [7] Select review cards and a directory.
Key: only caller-supplied values establish a gap, before pinned rewriting.
Context/readback/diff intentionally normalize one positional as a directory. The
CLI normalizer, with parser-declared type conversion, decides whether named and
shifted scalar slots mean the same thing; there is no adapter view table.

Arms: the committed 225-line fallback used parser-derived token refusals; the
221-line treatment removes the serialization cause. Before editing the adapter,
12 real-fixture CLI comparisons passed: all six verbs, each with defaults and
explicit flags/options. Both arms had identical exit codes and output, including
preview, store_true, cards, revision and effective/pending answer writes. No verb
needed a fallback predicate. The one shared encoder reads the actual parser,
attaches scalar option values, then inserts `--` before positionals. Append-style
list options repeat attached values; variable-nargs options retain a narrow
leading-dash-item refusal. Pinned repository/revision scanning stops at the
separator, and batch containment supports the attached file spelling. The
argparse-mcp-generated signatures, schemas and result model remain in use.

Historical corrections: Astra round 1 found that the earlier guard mistook an
injected pinned directory for a caller-supplied gap. Astra round 2 found that a
blanket dash-prefix refusal rejected valid negative numbers and the single dash.
The prior 206/260/278-test results respectively missed those compatibility issues
or still refused values now safely encoded. The current treatment replaces the
round 2 token predicate and greedy-option refusals instead of adding more guards.

Reproduced ambiguity classes and final outcomes:

- Missing slots: show(directory="kb") formerly became `show kb`, shifting the
  directory into address. Genuine gaps are refused before pinning; intentional
  directory-only normalization, trailing omissions and defaults remain accepted.
- Literal delimiter: show(address="--", directory="pain") formerly selected pain;
  find(directory="kb", words=["--", "hold"]) lost the delimiter word. Both now
  reach the real CLI with their exact named values, over stdio and pinned MCP.
- Positional option syntax: show(address="--help") formerly invoked help;
  find(words=["--rev", "HEAD", "hold"]) selected another revision. Delimited
  positionals now remain data, including --help, -h, --rev, -, -1, -.5 and repeated
  words. Negative-number option declarations cannot change these data values.
- Greedy nargs: review(cards=["decision/hold-policy"], directory="kb") formerly
  included kb among the cards. The separator now preserves both named values,
  including pinned injected directories and calls with a following fills option.
- Scalar option syntax: answer(said="--pending") formerly failed with
  `argument --said: expected one argument`. Attached values now store exactly
  --pending in one effective answer event in both modes. This fixes ogy-4ocs5;
  that bead is ready for coordinator closure and was not closed in this lane.
- Option-list syntax: cards=["decision/hold-policy", "--", "kb"] formerly lost
  the delimiter; cards=["x", "--fills", "{}"] became an option. Variable-nargs
  cards with leading-dash items remain refused. Append-style options safely
  repeat attached literals instead, verified with a parser-declared test option.
- Empty lists: cards=[] or words=[] formerly disappeared, changing the selection.
  Explicit empty nargs-plus lists remain usage errors.
- Optional defaults: review({}) keeps the CLI default directory, and pinned review
  keeps its injected directory. Pinned context/readback/diff remain reachable for
  omitted and explicit directories, including ./kb, kb/ and kb/../kb. A real
  pinned directory named -kb is accepted and resolved inside the repository.
- Pinned first-slot directory convention (pre-existing, unchanged):
  show(view="context", address="kb") gains the pinned directory and still fails
  `--view context takes a directory only`; the same shape affects readback/diff.
  Use directory="kb" for these views. A follow-up could normalize the target
  before pinning while retaining containment; this change preserves the fallback's
  behavior. This is distinct from the restored valid omitted/directory calls.

Sensitivity: removing the positional separator caused 13 failures covering literal
search/address values and greedy review; separating scalar values caused two
said-event failures; scanning positional data for pinned options caused one
literal --rev failure; bypassing the gap guard caused six failures; removing card
item protection caused six; separating append values caused two; dropping attached
batch-file support caused three. Each scratch mutation was restored byte-for-byte.
Prior-round mutation counts remain historical evidence: initial guard/omission/
forwarding/output/pending mutations caused 8/3/12/4/2 failures; round 1 alias/dash/
empty/greedy/overstrict mutations caused 9/12/4/3/2; round 2 broad-prefix/raw-name/
list-protection/negative-option mutations caused 8/4/6/4.

Validation: all 292 tests passed in the requested four-worker suite, including
both MCP adapters, contracts and the unchanged snapshot, deletion waves, eval
records, show fixtures and CLI show. Repository-wide Ruff check/format passed;
Pyrefly reported zero errors; all eight import contracts passed. Source is
221 lines versus the fallback's 225; test files remain below 800 lines.
Verdict: adopt cause removal for every v3 verb. This is a deterministic adapter
evaluation; model runs, blinding and scorer agreement are inapplicable. No
capture-quality or ontology claim is made. No dependency or shelf edits occurred.
No full gate, Git publication or bead closure was performed, as instructed.
Record: ogy-a1co.
