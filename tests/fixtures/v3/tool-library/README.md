# V3 tool library

Seven entries close the field gaps in the existing v3 fixtures. They were created together
through the real v3 `put` command, using an inspected batch with an absence assertion for
each address in a fresh temporary base; the resulting base was copied here without editing
its YAML. Existing fixture bytes are unchanged. No answers or authority were invented.

`tests/test_v3_fixture_coverage.py` reads all v3 fixture entries, including the separate
gap decisions, and checks every declared shape and field in `ogy.v3.schema`.
It also pins this base's findings and computed work:

| Finding | Subject | Work |
|---|---|---|
| C5c | flow/lend#outcomes/hand-over/given | hole, to ask: delivery needs onward handling |
| C5c | flow/lend#outcomes/hand-over/policy | hole, to ask: decision destination needs onward handling |
| C5c | flow/lend#steps/hand-over | hole, to ask: continuation has no completion |
| C5g | term/tool#states/available | hole, to ask: nonterminal state needs an onward action |
| C8a | decision/loan-policy | hint: one option has no fill-in |
| — | decision/loan-policy#proposal/delegate | waiting: proposed delegation awaits an answer |

There are no integrity findings or agent repairs. These intentionally incomplete entries
exercise delivery, decision and flow destinations, delegation, deferral, fact sources and
reads, conditions, source documents and parameter contracts. The original fixtures supply
the remaining fields, including accepted obligations and reviewed steps and outcomes.

Eval: `evals/records/ledger/2026-12-15-ogy-d926g-v3-fixture-coverage.md`.
