---
name: ogy-build
description: Build what an ogy knowledge base describes and prove it built - pick a work item, implement it, write the test
  that proves it, name that test as the entry's proof, and let a test run write the built line. Use when implementing,
  fixing or re-proving entries that `ogy work` lists as unbuilt or changed, or when asked what proving or stamping means.
---

# OGY build (draft, 2026-11-27)

Built here: decision software/ontology/decision/stamping-across-languages.

Status: **proposed, untested as a skill** (evals/ledger.md). Decisions behind it: `software/ontology/decision/built-line-writer`
(a test report writes the lines; a statement too, listed to the owner), `software/ontology/decision/stamping-across-languages` (this skill for now; a deterministic
writer for every language later), `software/ontology/decision/which-kinds-need-proof`, `done-is-rolled-up`. The knowledge
base says what to build and why; this skill says how a build becomes "built" in it. Never write a built line or kb YAML by hand.

## 1. What "built" means

| word | what it is |
|---|---|
| proof | a field on an entry: the tests that show it works, each `<path>::<function>` (`<path>::<Class>::<method>`); the file must exist and define it (`ogy check` refuses otherwise) |
| built line | a line ogy keeps under `docs/kb/built/`: the entry's build hash when its proofs last passed, and the hashes of its `src` |
| built | the entry's line matches the entry now; `ogy work` stops listing it |
| changed | the entry, its proofs or a build input changed after its line was written: prove it again |
| done (planned, `ogy-d6h`) | a workflow, capability or goal whose provable entries are all built; computed, never written |

Kinds that need a proof: the rows of a workflow (choice, case, timeout), a rule, an interface, a setting, a workaround, and an
entity while it has transitions. A step, a handler, a quantity, a goal, a capability, a pain, a decision or a principle never
carries one: what is above the provable entries is done when they are (`ogy kinds <kind>` says which).

## 2. The loop

1. **Pick** a work item from `ogy work <layer>` under "build" (unbuilt or changed). Read it whole: `ogy show <address>`, its
   workflow, the goal and pains above it, the decisions that set it and the rules it is held to (`ogy work <address>` will print
   all of it, `ogy-i6v`). An item with a why or a description still missing is not build work: it goes back to design.
2. **Implement** the behaviour the entry states. The entry's sentence is the contract; if the code must do otherwise, the entry
   is wrong: change it through `ogy put` (the owner sees it again), never the code alone.
3. **Prove**: write the test at the highest level that shows the behaviour (`docs/agents/testing.md`), one scenario per row or
   rule. See it red before it is trusted: break the code, watch it fail, restore.
4. **Name it**: `ogy put '[{"address": "<entry>", "seen": "<fingerprint>", "proof": ["tests/test_x.py::test_y"]}]'` (`seen`: the
   fingerprint `ogy show <entry>` printed). Several tests may prove one entry;
   all must pass for it to be built.
5. **Stamp**: run the tests with stamping (section 3). Commit the built lines with the code and the entry.
6. **Hand over**: `ogy work <layer>` no longer lists the entry; `ogy check` is clean.

## 3. Stamping

A test report writes built lines, so a line means a test passed; the one other writer is a statement (below), marked `how: stated` and listed to the owner. `ogy stamp --report <file>` reads a JUnit XML report;
no runner is run by ogy and none is a dependency.

- **Any language**: write the report with the runner (pytest `--junitxml=<file>`, vitest or jest with the junit reporter, cargo
  nextest's junit output), then `ogy stamp --report <file>`. A proof item is `<path>::<name>` as the report spells the test: a
  Python test by its classname, a TypeScript one by the file path as `classname` and the name as printed, a Rust one by the `file`
  attribute. A parameterised test is every case with that name, and all must pass.
- **Python in ogy**: `just stamp` runs pytest and then stamps from its report. A proof that failed, for any parameter, deletes the
  entry's line. Skipped, expected-to-fail and missing proofs leave the entry as it was, so a partial run is safe; a skip must
  give a reason, and a report that names no proof is refused. The gate does not stamp: it runs in the Git hooks, and writing
  there would leave files uncommitted.
- **A changed entry** is written only when its own test or place moved with it. When it does not, the run prints
  `changed, no test moved with it` and the hash; change the test, or say why with a statement:
  `ogy stamp <address> --seen <hash> --nothing "<why>" --where ai:<session>` (`--did "<what>"` for an entry built by what reads it,
  `--via <builder>` names the builder whose test moved). Every statement is listed to the owner by `ogy dropped`. A statement
  clears a change only: never an unbuilt entry, a recheck or a code change. Do not write a built line by hand.
- **A recheck** is an entry that reads a changed entry (`ogy impact` and the brief say which: the change marks its nearest readers, and goes on only
  through entries with no test of their own). A green `just stamp` clears it once the entry it waits for is in order; no hands needed unless it fails.

## 4. When something is off

| you see | do |
|---|---|
| `missing-proof ... names no test` | the test was renamed or moved: point the proof at it with `ogy put` |
| an entry stays unbuilt after a green run | one of its proofs did not run, was skipped or is not named; run them all |
| `changed` after a refactor | a rerun does not clear it: change the entry's own test or place so they move with it, or say why with a statement (section 3) |
| `code changed since captured` | the `src` symbol changed: check the entry still says what the code does. A run of the tests never clears it; read the entry against the code, then `ogy stamp --confirm <address> --seen <token> --where <who>` (it prints each receipt replaced, old -> new) is the one way out |
| `cited code gone` | the cited place is not there: `ogy work` names the search (git rename, name, body hash) and what it found; reads never write. Name the new place with `ogy put` on the entry's src (or restore the code), then `ogy stamp --confirm <address> --seen <token> --where <who>` |
| `cited code moved` | the search found a place. An `exact move` (the same body, new there) is applied and printed by `ogy stamp`; a proposed place (another body, or code that was already there) is a row (an untracked file is never exact): check it is the same code, `ogy put` the src with it, then `ogy stamp --confirm <address> --seen <token> --where <who>` |
| `cited code names several places` | the citation is not gone, it is ambiguous (a pattern matching twice): name one place with `ogy put`, then `ogy stamp --confirm <address> --seen <token> --where <who>` |
| `citation not recorded` | the entry cites a place its built line holds no receipt for (a swapped citation, a re-pinned document): read that the entry says what the place does, then `ogy stamp --confirm <address> --seen <token> --where <who>` records it |
| `receipt of an uncited place` | the line holds a receipt for a place the entry no longer cites: the same confirm drops it (the token covers the entry's own text as well as the receipts, so edit the entry first, then read the row again) |
| a test fails | its entry's line is deleted on the next stamping run: fix the code, or change the entry with the owner |

## 5. What this skill does not do

It does not decide what to build (that is `ogy work` and the owner's decisions), it does not capture requirements
(`ogy-capture`), and it does not make proofs deterministic for every language: that is decided later.
