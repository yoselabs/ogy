# Historical reads and frozen CLI output (ogy-8uky)

Deterministic regression evaluation; **untested as an agent eval**.
Because one-owner-per-fact, the production reader is restored byte for byte from
`origin/main` (02df732b). Shelf's `Repo.read_regular_many` owns validated path
resolution, ancestor validation, blob identity checks and refusal order. The
optimisation's tree resolver, prefetch and cache are removed; their jobs return
to shelf. Snapshot test doubles are restored to main's regular-read interface.

The lower-call optimisation is withdrawn. Acceptance uses the bead's written
reason exception: the pinned shelf API accepts a revision and paths, but cannot
consume already validated tree metadata. Reducing these calls inside ogy would
require a second tree resolver, violating the owner's one-version rule. The
correct place is a batched validated-tree read in git-porcelain; the owner will
file the shelf bead. No shelf changes are made here.

| Area ledgers | Main / retained reader | Withdrawn optimisation |
| --- | ---: | ---: |
| Zero | 12 | 7 |
| One | 13 | 7 |
| Two | 13 | 7 |
| 48 | 13 | 7 |

Normal pytest assertions retain main's actual 12/13/13/13 call counts, the command
sequence, one actual blob batch and every ledger's object id. A missing directory
stops after four calls, including when an unrelated malformed root entry exists.
The extra calls validate literal root and ancestor entries inside shelf rather
than sharing ogy's recursive enumeration as another authority.

Independent regressions retain competing refusals, missing blobs, reply identity,
empty and malformed subtrees, authoritative leaf and intermediate entries,
removed-ledger differential cases and ignored malformed deep ledgers. Cache reuse
and seven-call assertions are removed because they tested only the withdrawn
optimisation. The unlisted authoritative subtree test retains its byte assertion
without requiring caching. Round-4 regressions cover refusal order, lazy reads
independent of recursive enumeration, transient unavailable-tree recovery and the
four-call missing-directory path. These failed under the withdrawn resolver.
Acceptance now requires these main-compatible regressions, unchanged golden
output and a passing bare `just check`; no speedup is claimed.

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
