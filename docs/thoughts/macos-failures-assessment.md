# Assessment: the nine macOS test failures (ogy-w96gs)

Source: YoseFactory first run, 2026-12-16, main d7acbad7, macOS (APFS, Python 3.15.2), `just check` step `root:test`, 9 failed.
Status of evidence: this assessment was written on Linux. Nothing here ran on macOS. Each cause below is marked **read** (found in the
code, not reproduced) or **reported** (taken from the bead's output, not re-checkable).

## The nine, by class

| class | tests | OS assumption that broke | evidence |
|---|---|---|---|
| 1. Descriptor to path via `/proc` | 5: `test_publication_process::test_hung_grandchild_is_killed_and_reaped`, `test_v3_base_chain::test_interrupted_base_publication_recovers_events_and_content_together`, `test_v3_publication::{test_kill_at_every_publication_boundary_preserves_complete_answer_batch, test_kill_at_every_recovery_boundary_finishes_the_original_rollback, test_redirected_rollback_preserves_other_bases_acknowledged_edit[True]}` | The test helper turns an open file descriptor into a path with `/proc/self/fd/N`. macOS has no `/proc`, so the forked child raised and exited 1 ("publication grandchild failed (exitcode 1)"). A second assumption sits behind it: a descriptor names the *resolved* path, and macOS temp folders live behind the `/var` -> `/private/var` symlink, so the root had to be resolved before comparing. | **read**: `tests/publication_process.py` `publication_boundaries`. Not reproduced. The bead's note that the child hides its stderr is true of the failure message only. |
| 2. File names must be valid UTF-8 | 3: `test_temp_leftovers::test_unknown_name_is_one_ascii_line[stray-\udcff]`, and two parametrized cases of `test_hooks::test_pre_commit_uses_one_index_for_selection_and_contents[.git/alternate-\udcff]` | Linux file names are bytes, so a file named with byte `0xff` can exist. APFS refuses it: `OSError: [Errno 92] Illegal byte sequence` (EILSEQ) when the test creates it. | `test_temp_leftovers` **read**. The `test_hooks` cases are **reported** only: `tests/test_hooks.py` was deleted with v1 (commit ac4ff6e4), so they no longer exist on main. |
| 3. Case folding | 1: `test_v3_history::test_event_imports_refuse_filesystem_identity_collisions[files]` | The test writes `one.yml` and `One.yml` and expects two files. On a case-insensitive volume (the macOS default) the second write replaces the first, so no collision is ever on disk and the assertion `collision in errors` is false. | **read**. The `import` and `later-import` variants pass: they go through the batch writer, which checks the identity before any file is made. |

Not seen in the nine, but checked for: GNU vs BSD tools (no `subprocess` in `src/` or `tests/`; Git goes through shelf's `git-porcelain`), line
endings, locale, directory listing order. None is implicated.

## What to do per class

### Class 1, `/proc` and resolved paths: (a) fixed locally, plus a small shelf candidate
- **Local fix (PR for ogy-w96gs):** `descriptor_path(fd)` in `tests/publication_process.py` uses `fcntl.F_GETPATH` where it exists, else `/proc`; the root is resolved first.
- It is test-only code (a boundary recorder that watches a child's file operations). Production `src/` has no `/proc` use (`grep` is empty).
- **Shelf check:** `grep` for `F_GETPATH`, `/proc/self/fd` and `fd_path` across `shelf/packages` finds only a sqlite-store test. No package owns "what path does this descriptor name".
- **Verdict: (a).** One 4-line helper with one caller does not meet DEEP / STABLE / WINS. If a second consumer needs it, the home is `any-file` (it already owns path checks: `resolve_within`, `repo_path`, `safe_name`) as `any_file.fd_path(fd)`. Not proposed now.

### Class 2, UTF-8 names: (a) fixed locally; (b) not needed
- **Local fix:** the test skips with a stated reason when the filesystem answers EILSEQ on create.
- The skip is the right shape: the behaviour under test (how the tool reports a leftover whose name is not UTF-8) cannot occur on that volume, so nothing is lost there.
- **Shelf check:** `any-file` normalises names to NFC and refuses unsafe ones (`safe_name`), but nothing probes what a volume accepts.
- **Verdict: (a).** A "can this volume hold X" probe would have exactly these callers (this test, and the deleted hooks cases). It is a test helper, not a type a consumer holds.

### Class 3, case folding: (a) fixed locally; the production side is already (b) and ogy does not use it
- **Local fix:** the `files` variant skips on a case-folding volume, detected by writing a probe file and looking it up under another case. The other two variants still run there.
- **Shelf already owns the concept.** `any-file` ships `name_collision(existing, name)` ("one file on macOS, two in git": case folding + NFC), and `unsafe_path` folds case when matching `.git`.
- **ogy hand-rolls it:** `src/ogy/history.py` `index_history` uses its own `collision_key(key)` for "event file identity collision". It works (the `import` variants prove it) but it is the copy the shelf loop warns about.
- **Verdict: (b) for production code.** Move `collision_key` onto `any_file.name_collision` or an `any_file` function that returns the folded key. That is an adoption by ogy, not a new package, and it is the owner's call. It would not change any test result on macOS; it removes ogy's own copy of the rule.

## Should OS behaviour live in one shelf package? (the owner's hypothesis)

**Not as a new `any-os` / `any-platform`.** The three classes share no behaviour:
a descriptor lookup, a name-encoding limit and a case-folding rule have nothing in common beyond "differs on macOS". A package named for the
*OS* would be a grab bag (the shelf rules say to name the thing a domain has, not the library or the problem: `any-<domain>`).
The shelf already splits this by domain, and two of the three classes sit in domains it has:

| domain | existing package | what it owns | gap |
|---|---|---|---|
| file and path names | `any-file` | NFC names, case-fold collisions, escape-proof paths, `.git` look-alikes | `fd_path(fd)` (class 1) if a second caller appears; ogy does not call it yet (class 3) |
| process start / limits | `any-proc`, `child-env`, `stream-proc` | POSIX child handling | none seen here |
| app folders | `app-dirs` | XDG layout, same on macOS | none seen here |
| exclusive access | `any-lease`, `process-lock` | one holder at a time | none seen here |

**Recommendation (a proposal only; nothing created or changed in the shelf):**
1. Do not create a new package for these nine.
2. Adopt `any-file`'s `name_collision` in `src/ogy/history.py` in place of `collision_key` (class 3, production). Separate bead, owner decides.
3. Add a `macOS` leg to the gate, not a package. All three failures were found by a person running the gate on a Mac; nothing in CI would catch the next one. That is the only change that stops "no consumer meets OS issues again" from relying on someone's laptop. Cost and where it runs is the owner's decision.
4. Revisit `any-file.fd_path` if the shelf or another consumer grows a second need for it.

## What stayed unverified
- All of class 1's cause: found by reading, never run on macOS. If group C still fails there, the next place to look is the child's own traceback (the child prints it to stderr, `fork_publication`; it is hidden only inside the test's assertion message).
- The `test_hooks` cases: the file is gone, so their cause (EILSEQ creating `.git/alternate-\udcff`) is the bead's report only.
- That the two skips fire on a real APFS volume: written to the documented behaviour (EILSEQ, case folding), tested on Linux only by checking they do not fire there (all 234 tests in those files pass).
