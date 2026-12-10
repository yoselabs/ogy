# The six holding rules

`ogy review --all` ends with "held out of review: 23 new decision(s) until built" (22 cards shown when this was written). The
six rules below are answered, constrain `product/review/entity/decision`, and have no built line (`src/ogy/held.py`).

| # | rule | must check | decision that set it |
|---|---|---|---|
| 1 | software/writes/rule/put-tries-changed-options | a put tries as if chosen only the options it adds or changes (effect fields), and all of them when it writes the proposal | software/writes/decision/put-tries-changed-options |
| 2 | software/ontology/rule/dates-and-round-ids-in-text | a date after answered/agreed/chose/said is refused only beside a named entry holding an answer or agreement (prints the recorded date); a round id always | software/ontology/decision/note-facts-and-record-facts |
| 3 | software/ontology/rule/notes-hold-measurements | the number check reads title, says, label, decided and question only; a context or `why` number is never work | software/ontology/decision/note-facts-and-record-facts |
| 4 | software/ontology/rule/starter-card-reason | a decision that heard a sentence may carry `because: [unknown]`, a side wait until answered | software/ontology/decision/starter-card-reason |
| 5 | software/writes/rule/new-field-declared-and-linted | a rule or option naming a new field declares it as data (kind, name, type); the put's trial applies it in memory, runs the kind lint, refuses on failure | software/writes/decision/new-field-declared-and-linted |
| 6 | software/writes/rule/rule-decision-runs-its-check | a rule-setting decision links an `evals/` script whose stored output (commit, hash of what it read) covers the base, shipped fixtures and recipe readings; a put without it or with a stale hash is refused; the card prints the output | software/writes/decision/rule-decision-runs-its-check (bead ogy-q15v) |

All six release the same set: every unanswered decision outside the inbox. Built is one test-proved line per rule, so the set is
released only when all six are built.

## State found

Rules 1 to 4: the behaviour is already in `src/ogy` (code docstrings say "Built here"; tests exist) but the rule entries carry
no `proof` or `src`, so no built line exists. The work is naming the proof and stamping.

## Notes

### Rules 1 to 4: proof named

Each rule entry now carries `proof` (tests that already existed and pass; docstrings now cite the rule address) and `src` (the
code symbols), written with `ogy put` and the `seen` fingerprint. `just stamp` writes the built lines. Tests were green before
the proof was named; no behaviour changed.

| rule | proof | src |
|---|---|---|
| put-tries-changed-options | tests/test_put_tries_changed.py (5 tests) | trial.py `_to_try`, `would_fail` |
| dates-and-round-ids-in-text | tests/test_typedfacts.py (3 tests) | typedfacts.py `typed`, `_record`, `_days` |
| notes-hold-measurements | tests/test_textwork.py::test_a_number_is_work_in_says_decided_and_question_and_never_in_a_context_or_a_why | prose.py `noted_fields`, textwork.py `_numbers` |
| starter-card-reason | tests/test_decision_reasons.py (3 tests) | requires.py `_heard_unknown`, donow.py `relayed` |

### Rule 5, new-field-declared-and-linted: needs an owner decision, not built

The decision says: "The field that carries the declaration is named and declared by the build's own decision before it is built."
No such decision exists (`ogy find`). To build it someone must decide: which kind carries the declaration (rule, option, or
both), its field name, its shape (kind, field, type), and what the trial does with a rule that names a field in free text
(Fable found most backticked words are no field). Writing that field is itself a kind-file change that would trigger this very
rule. A proposal for the owner: a decision asking where the declaration lives, then the build in `src/ogy/trial.py` plus a kind
lint call on the in-memory kind.

### Rule 6, rule-decision-runs-its-check (bead ogy-q15v): needs an owner decision, not built

The rule needs: a field linking an `evals/` script (name, kind, shape not decided), a stored-output data file format carrying
the commit and a hash of what the script read, the script itself (ogy runs no program from `src`, so the script and its runner
live under `evals/`), the fixtures and "each example the agent instructions prescribe" as inputs, and a refusal at put when the
link is missing or stale. Open questions only the owner can answer: the field's name and home; whether every existing
rule-setting decision (answered ones included) is grandfathered, since the put would otherwise refuse any touch of them; what
"what it read" hashes; how the stored output is refreshed. This is a design of several parts, not a proof gap. The bead has been
in progress since 2026-12-03 with a lapsed lease.

Consequence: while rules 5 and 6 stay unbuilt, `src/ogy/held.py` still holds the same 22 decisions; `held()` releases only
when no holding rule is unbuilt.
