# Publication preserves the locked base root (ogy-hn7vi)

Engineering regression; **untested as an agent eval**. No model comparison or
capture-quality result is claimed; repeated blinded agent runs do not apply.

Question: can publication install its own envelope without changing the physical
root whose lock it holds? Primary metric: root-identity regression failures.
Adopt only with zero failures, both ambiguous cases red without the guard, no
live-tree changes or undo journal on refusal, normal layouts still writable,
and the coordinator-requested validation passing. The full gate belongs to the
coordinator and is not run here.

Frozen scenarios in `tests/test_v3_publication_layout.py`:

- Direct facts contain `area/work`, no format file, and either empty `entries/`
  or only an interrupted atomic-write temporary file. Real CLI put refuses with
  exit 3, identifies the base and ambiguous layout, leaves bytes, directories and
  modes identical, never calls journal persistence, and leaves no `.undo`.
  CLI show/check still succeed and an unrelated base still publishes.
- Naming that empty child cannot read the direct base's area (show exits 4).
  Removing the empty directory, including temporary residue, then permits the
  original put and show of the new term. This is the owner's manual filesystem
  action; no relocation or repair command is invented.
- A direct base without `entries/` first-publishes; an absent entries-layout root
  is created by publication; a populated entries-layout argument first-publishes;
  and an existing marked entries-layout base continues publishing.
- A publication that would itself create the redirecting `entries/` directory
  refuses before mutation, whether the format file already exists or is planned.

The control arm has no pre-check; the treatment shares `layout_root` with
`marked_root` and applies it to existing plus planned directories. `publish` is
the choke point because it has the concrete publication paths under the writer
lock and precedes immutable-directory preparation, undo and live writes. The
publication-file change is one import and one call; recovery is unchanged.

Observed red: both repro cases raised `ValueError: nested base roots overlap`,
then `ExceptionGroup: publication failed and rollback could not restore every
path`; the four normal-layout controls passed. Green: all eight scenarios pass.
Mutation: removing only the publication pre-check makes both repro cases fail
again (2/2); the call was restored.

Final validation: `just lint`, `just typecheck`, `just arch` (8 contracts), and
`just ogy check` pass. The v3, MCP v3, publication-process, contracts and eval-merge
selection passes 4,610 tests with `-n 4` in 320.62 seconds. Two simultaneous
publication/publication-process runs pass 110 tests each with `-n 4` and separate
private TMPDIRs (48.02 and 47.98 seconds). Every pytest invocation used its own
private TMPDIR and private lock namespace. The deletion mutation was restored.
Caps: storage lock 320 lines, publication 164, publication tests 758; the longest
function in those files is 66 lines. No workspace Git operations, credential
reads, `just check`, or access to the account's ogy cache. Bead remains in
progress for coordinator full-gate validation and integration.

WHAT ELSE: the guard prevents new ambiguous publications; inspection and
reconciliation of journals already made unreachable by older binaries is noted
on the existing ogy-sqlcp bead. Recovery code from ogy-d5grl is untouched here.

## Astra round 1 follow-up (2026-12-15)

The original validation above predates this fix round. Its eight layout cases
now live in the separate layout module, together with seven new cases:
child publication beside an unmarked direct parent, the same attempt with the
parent's disk image and retained undo captured immediately before envelope
installation, and fresh/project/sibling/KB/fixture controls. The parent guard
uses the reader's `working_paths` function through an injected callback; no
second document recognizer is introduced. The regular format-data predicate
is shared with marker discovery. Guidance permits removal only for an empty
directory or temporary atomic-write residue; otherwise it says to move it aside.

Adoption requires both child repros to fail with the parent check removed,
all layout cases to pass with it restored, and the requested explicit checks
and concurrent publication runs to pass with independent private TMPDIRs.
**Untested:** the current checkout contains unresolved merge-conflict markers
in `src/ogy/v3/publication.py:130–135`. `just ogy glossary` and the private-TMPDIR
four-worker layout run both fail on that SyntaxError before tests can collect.
This is an execution blocker, not the required behavioral red. No green or
mutation result is claimed for this follow-up. Git/merge resolution and the
comparison of `test_v3_publication.py` against origin/main belong to the
coordinator. The conflict was reported without attempting Git operations or
resolving it. Remaining checks, waiting count and dropped read-back cannot run
until imports work. Recovery code is unchanged; ogy-sqlcp remains the WHAT ELSE
follow-up for existing inaccessible journals.

`just lint`, `just typecheck`, `just arch`, `just ogy check` and `just ogy dropped`
were attempted and also fail on the same conflict. Draft-specific lint findings
were corrected from that output; no full lint rerun is claimed.
