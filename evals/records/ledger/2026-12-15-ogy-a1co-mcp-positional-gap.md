### ogy-a1co MCP positional gap (2026-12-15)

Question: does the v3 MCP adapter refuse named positional gaps before argv loses
their identities, without changing the advertised tools or valid positional calls?
Primary metric: positional call fidelity, measured by deterministic MCP regressions.
Adoption rule: refuse every supplied-later/omitted-earlier case with a usage error
naming both slots; preserve complete calls, trailing omissions and optional-only
empty calls; retain CLI output parity and the frozen tool snapshot.

Scenario: [1] Show a directory without an address. [2] Supply every positional of
each parser verb. [3] Omit optional suffixes. [4] Read nested option references and
an effective constitutional choice beside a pending choice through show/check.
Key: a caller-supplied positional gap must be refused before pinned rewriting;
trailing omissions and injected defaults are not caller-supplied gaps. Context,
readback and diff deliberately normalize one positional as a directory. The CLI's
normalizer, with parser-declared positional type conversion, decides whether named
and shifted scalar slots have identical meaning; there is no adapter view table.
Thus omitted, explicit and differently spelled directories retain their existing
meaning. This corrects the earlier record's mistaken claim that an injected
directory makes an empty pinned show invalid, identified by Astra round 1.

Arms: the original adapter versus a guard in the existing shared wrapper, with
positional order read from the same parser used to generate tools. Entry, impact
and schema reject an explicit directory without an address in either mode;
context's earlier success was intentional CLI behavior, not a defect.
Parser-derived cases cover all six verbs in both server modes.
The same shared fixtures exercise CLI/MCP nested attribution and effective plus
pending principle output. A real stdio session also refuses the gap and survives.
Real-repository context/readback/diff cases compare exact output with the CLI for
default directories, explicit directories, and kb, ./kb, kb/ and kb/../kb spellings.

Mutation evidence: bypassing the guard caused eight failures; rejecting every
omission caused three; discarding supplied arguments failed all twelve verb/mode
cases; discarding MCP output failed all four show/check parity cases; suppressing
pending principles failed the CLI and MCP show assertions. Sources were restored
byte-for-byte after each scratch mutation. Round 1 additionally disabled CLI alias
recognition (9 failures in the initial spelling matrix), leading-dash protection
(12), empty-list protection (4), and greedy-option protection (3); overstrict
greedy-option refusal failed both valid following-option cases (2). Expanded path
spelling tests also failed (12) until parser type conversion was included.

Validation before Astra round 1: 206 tests passed, but the test expectations
encoded the pinned regression. Round 1 initially reproduced 12 failures across
real-repository directory-only views. The corrected suite passed 242 tests before
expanding directory spellings. The final expanded four-worker suite passed all
260 tests, including the unchanged snapshot; Ruff check/format, Pyrefly and all
eight import contracts passed. Runs use a task-specific --basetemp after shared
pytest temporary-directory cleanup caused an earlier fixture-only failure.
Verdict: adopt the boundary guard. This is a deterministic adapter evaluation;
model runs, blinding and scorer agreement are inapplicable. No capture-quality or
ontology claim is made. The full gate was not run, as instructed.

Reproduced argv ambiguity classes (probe: /tmp/ogy-a1co-argv-probe.py):

- Missing earlier slots: show(address omitted, directory="kb") becomes `show kb`;
  entry reads kb as an address. Refused unless CLI normalization proves the
  directory-only convention preserves meaning. Validation precedes pinning.
- Literal delimiter: show(view="schema", address="--", directory="pain") becomes
  `show --view schema -- pain`, selecting pain instead of --; find(directory="kb",
  words=["--", "hold"]) becomes `find kb -- hold`, losing the first search word.
  Leading-dash positional values are now refused in scalar and list slots.
- Variable option consumption: review(cards=["decision/hold-policy"],
  directory="kb") becomes `review --cards decision/hold-policy kb`; cards includes
  kb and directory defaults to dot. Refused when the last supplied option has
  variable nargs and positionals follow, including injected directories. A supplied
  later option such as fills="{}" safely terminates cards and remains accepted.
- Flag injection: show(address="--help") becomes `show --help`; find(directory="kb",
  words=["--rev", "HEAD", "hold"]) selects revision HEAD and searches only hold.
  All leading-dash positional values are now refused before rewriting or reading.
- Empty lists: review(cards=[], directory="kb") becomes `review kb`, changing an
  explicit selection into default review. Explicit empty nargs-plus lists are now
  refused, including find(words=[]), rather than omitted silently.
- Scalar option syntax (pre-existing, unchanged): answer(directory="kb",
  decision="decision/policy", option="yes", seen="f", said="--pending") becomes
  `answer --seen f --said --pending kb decision/policy yes` and fails with
  `argument --said: expected one argument`. No answer is written. Suggested upstream
  fix: serialize scalar options as --flag=value so arbitrary text remains data.
- Pinned first-slot directory convention (pre-existing, unchanged): pinned
  show(view="context", address="kb") gains directory="/repo" and becomes
  `show --view context kb /repo`, then fails `--view context takes a directory only`.
  The same shape affects readback/diff. The supported directory="kb" spelling is
  restored by this change. Suggested follow-up: normalize the target before pinning
  and serialize exactly one directory positional; preserve repository containment.
- Optional positional defaults: review({}) becomes `review`, directory defaults to
  dot; pinned review uses its injected repository. This was checked and is correct,
  not another defect. Empty pinned context/readback/diff are restored too.

The two unchanged edge cases need a separate argv encoding/pinning change, rather
than adding another serializer here; the coordinator can file those precise
follow-ups alongside the argparse-mcp replacement (ogy-4kq5). No shelf edits,
dependency changes or Git publication were attempted. The bead remains open.
Record: ogy-a1co.
