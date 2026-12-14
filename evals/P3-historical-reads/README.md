# Historical reads and frozen CLI output (ogy-8uky)

Deterministic regression evaluation; **untested as an agent eval**.
Because deterministic-first and error-first, reuse validated tree metadata while
retaining shelf's raw ancestor and object-identity checks. No shelf change.

Adopt at at most seven Git calls, zero golden mismatches and a passing bare
`just check`.

| Area ledgers | Before | After |
| --- | ---: | ---: |
| Zero | 12 | 6 |
| One | 13 | 6 |
| Two | 13 | 6 |
| 48 | 13 | 6 |

Six calls remain: repository discovery, commit resolution, tree resolution,
complete recursive listing, one ancestor tree batch and one blob batch.
The ancestor batch retains raw mode checks hidden by Git's normalized listing;
validation is cached across lazy reads. Regressions cover reply identities,
empty and malformed subtrees, competing corruption precedence, regular modes,
v1/v3 removed parts and ignored malformed deep ledgers.

Output regression coverage lives in the normal pytest test
[`test_frozen_cli_output`](../../tests/test_v3_cli.py), collected by `just check`.
Its [golden data](../../tests/golden/v3) cover **285 CLI invocations**: all four
v3 fixture directories and T1 at working copy and a fixture commit, plus seven
working-copy gap overlays. Commands include check, readiness for every flow and
show for every entry. The command list is checked against fixture identities,
so a new entry or flow also requires its expected output.

Each command stores exit code, stdout lines and stderr once. Explicit placeholders
substitute the temporary fixture/repository paths, the fixture commit and requested
revision metadata. Actual output is compared without normalization or filtering.
The historical read uses a commit created inside the test's temporary repository;
it needs no baseline revision, remote or second copy of the source.

The pytest test owns fixture setup, invocation, capture and byte comparison.
Normal pytest collection supplies the gate entry point. Source export, source
switching and baseline validation are removed with the standalone command.
Golden capture used the previously verified outputs; one-use capture/probe scripts
are removed. A changed stdout probe failed the golden assertion, and the ordinary
fixture tests pass with zero golden mismatches.

No model arms, blind scoring, timing benchmark or agent metric measured.
Large-ledger throughput and building the live-part index once per home remain
outside this change.
