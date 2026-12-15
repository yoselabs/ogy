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
Key: a positional gap must be refused, never shifted; trailing omissions are not
gaps. A pinned directory is injected before validation, so an otherwise empty
pinned show has a gap; empty stdio context and empty pinned review remain valid.

Arms: the original adapter versus a guard in the existing shared wrapper, with
positional order read from the same parser used to generate tools. The four
initial show cases failed before the fix; both context cases incorrectly succeeded.
After the fix, parser-derived cases cover all six verbs in both server modes.
The same shared fixtures exercise CLI/MCP nested attribution and effective plus
pending principle output. A real stdio session also refuses the gap and survives.

Mutation evidence: bypassing the guard caused eight failures; rejecting every
omission caused three; discarding supplied arguments failed all twelve verb/mode
cases; discarding MCP output failed all four show/check parity cases; suppressing
pending principles failed the CLI and MCP show assertions. Sources were restored
byte-for-byte after each scratch mutation.

Validation: the final requested four-worker suite passed all 206 tests, including
the tool snapshot. A run failed during fixture setup when the shared pytest base
disappeared; the final run used `--basetemp=/tmp/ogy-a1co-final-pytest`.
Ruff check/format, Pyrefly and all eight import contracts passed.
Verdict: adopt the boundary guard. This is a deterministic adapter evaluation;
model runs, blinding and scorer agreement are inapplicable. No capture-quality or
ontology claim is made. The full gate was not run, as instructed.

Follow-up: the upstream argv identity loss belongs with the already tracked
argparse-mcp replacement (ogy-4kq5); no shelf edits, dependency changes or Git
publication were attempted. The bead remains open for the coordinator.
Record: ogy-a1co.
