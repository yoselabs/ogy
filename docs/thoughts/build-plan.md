# Build plan after the owner's answers (Fable, 2026-12-04, main 3922e060)

Fable's read-only plan, relayed. The work list (`just ogy work`) held 576 items: 479 knowledge-base, 97 build.
The answers of 2026-12-03/04 clear about 23; the rest is older debt.

## Classes
- `ogy put`, no code (350): number in text 113, named bare 75, typed fact 37, bare word 35, label names an unset entry 39
  (19 sibling options relabel; 20 chosen options need the owner), unknown command 10, list in text 6, names a sibling
  option 4, avoided word 1; new entries needing design: unread 12, unwritten 6, no-workflow 9, no-capability 2.
- Not put-only (129): unused 52 (satisfier or removal), uncited 57 (cite in code or kind file), answered since built 20, unscoped 1.
- Code (97): unbuilt 94, changed 2, code changed 1; 36 have no decision, 12 come from these answers.

## Slices (dependency order)
Tracker
- T-guard (S): tracker-written-from; tools/ogy_beads.py, justfile, tests. Parallel with everything. First: a stale worktree's `just beads --apply` corrupts the shared bd database today.
- T0 (M): any-tracker in shelf (protocol, pure plan, beads adapter; external ref, history, reopen), tag, pin bump. Blocks T1.
- T1 (M): task-identity, task-labelled, decision-items-close; src/ogy/tracker.py, tools/ogy_beads.py, justfile. Must migrate keys from metadata or every open task is closed and recreated.
- T2 (M): task-body, task-and-work-disagree, sync-log; tracker.py, brief.py, render.py.
- T3 (S): recheck-is-a-task; tracker.py; needs C3.
Change detection
- C1a (M): `tracked` and input schema, lints; which-kinds-need-proof, links-read-unless-reasoned, value-names-its-place; kinds.py, kindlint.py, paths.py, evidence.py.
- C1b (M): fill the kind files and ontology.yml.
- C2 (M): line format + migrate + baseline; built-line-writer (format), first-lines-are-baseline; built.py, snapshot.py, migrate.py, receipts.py. Ships with migrate (built.py requires exactly own, covers, sourced).
- C3 (M): work items and one reach function; readers-are-rechecked, satisfier-reaches-its-rule; receipts.py, graph.py, workcause.py.
- C4 (M): `ogy stamp --report` (JUnit), statements listed; built-line-writer, stamping-across-languages; stamping.py, cli.py, commands.py, justfile.
- C5 (S): work-brief, done-is-rolled-up; brief.py, render.py, status.py.
Writes
- W1 (S): set-edited-with-no-answer; check.py. Parallel.
- W2 (S): new-field-declared-and-linted; put.py, trial.py. After C1a.

Spine: C1a -> C1b -> C2 -> C4; without C2 and C4 nothing new can be stamped, so C3, C5, T3 cannot be proven.
Tracker track, change-detection track and W1 share no files except justfile (C4, T1).

## Risks
- tasks-runner says `just beads [--rev HEAD]`; the rules say `just tasks`, and `--rev` defeats main-tip. Needs a put before T1.
- any-tracker is absent from shelf; beads-client exposes no external ref (bd 1.3.1 has `--external-ref`).
- Noise: 299 number/bare/typed/label items sit on answered decisions, 155 in `context`. numbers-in-any-text was answered every-text; the design's T6 puts record kinds outside it. Re-ask that decision instead of editing 299 histories.
- 20 chosen-option labels: inside the decided_of hash, and W1 refuses sets edits; they need new answers.
- error-first has no work item tracking it; it needs its own sweep of warnings.
- Keep C2-C4 free of pytest (Rust rewrite).
- Open gap (C1b): an `input` is `content`, picked `fields` or picked `parts`, never fields and parts together, and it cannot differ per target kind. So `then` reads a whole step or workflow beside the end (`content`), `interface.serves` reads the step's choices but not its fields, and a picked field must exist on every target kind.
- C2: the links of list parts (`effect.on`) must enter the row's hash; today no input path of case, choice or timeout reads them (pinned by `tests/test_build_hash_order.py`).
- C5: a removed entry's built line never clears: `unstamp` runs only on a red proof, and `ogy built --removed` (design 3.4) is unbuilt, so removal work stays until the line is deleted by hand. Needs its own slice; `tests/test_done.py::test_a_removed_entrys_brief_says_what_its_line_still_names` (line 179) pins the gap.
- Build hashes are order-independent (a hash computed across a cycle cut is not memoised); `attribute.of` and `derived` rely on it.

## Not checked
No tests run; decision YAML read directly; receipts.py, kindlint.py, migrate.py, commands.py unopened (C1-C5 file lists follow the design); `^` as an input; whether new declarations move existing hashes; the shelf worktree mentioning a task spec.
