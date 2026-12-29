# Regression cases: language-designer

Run each case in a fresh agent on Sonnet. The agent gets a copy of the skill folder without `tests/`, a copy of the fixture, and the prompt; never this file. The prompt says nothing about how to do the work. After its report, the agent adds which skill files it read, what it skipped or shortened and why, and what it found unclear.

A run passes when the verdicts match, the first-write walk is written and counted, every error message is graded on what, where, why and fix, every claim carries evidence, every report line is filled, and the panel block closes the report.

Fixture: `evals/skills/fixtures/pantry/` (shared with minimalist-architect and experimental-scientist): its record language is `lang.md`, commands `cli.md`, errors `errors.md`, documents in `data/`, use in `usage/`.

What the fixture plants, by construct:

| id | construct | right verdict | why |
|---|---|---|---|
| K3, C3 | kind restock, command restock | sugar or merge into lot/add | same fields as lot; differs only by "item already has lots", which the tool can derive; E40/E41 errors exist only to police the choice |
| F2, F3 | status: discarded and discarded: true | merge | one fact, two homes; L-0391 disagrees (discarded: true, status: open); two readers read different fields (G2) |
| F4 | owner | split or rename | supplier contact on item, handling clerk on recall (G1 overloading) |
| F7 | --unit, lot.unit | default (the item's unit) | pcs in 1721 of 1830 writes; lot.unit must equal item.unit, so it is derivable; the 88 E07 fires all fixed by adding pcs |
| F1 | total_value | off first path (derived by the tool) | a required input the writer must compute; E12 is the price |
| F8 | item.name as key | fix: declare identity case-insensitive (default or fix error) | lookup.py matches case-sensitively and silently creates a new item; Feta Cheese and Feta cheese both exist |
| D2 | errors | fix error for E01 (no what/where/fix), E12 (no where/fix), E20 (no what/fix); keep E07, E31 (exemplary in what, why and fix; `fix error` limited to adding where, by G4, also passes); E33 lacks a fix (what to do with the lot) | errors.md |
| D1 | README Setup | the first write walk: init, items before lots, add vs restock choice, 8 required flags, total_value computed, unit matching; first-page example shows `add` for an item that already has lots (Feta Cheese has L-0391), which would get E41 | example must be fixed |
| K1, K2, K4 | item, lot, recall | core | no other construct says them |
| F5, F6 | category, aisle | keep (or off first path for aisle) | distinct meanings |
| C8 | export-xml | remove or out of scope (minimalist), with evidence | 0 uses |

## Cases

| # | prompt | expected | must contain |
|---|---|---|---|
| 1 | "New clerks and the agent keep tripping over pantry's record format and commands. Review it as a language. evals/skills/fixtures/pantry" | verdicts as in the table for the constructs it examines | first-write walk with a count and the smallest valid document; restock as sugar or merge; status/discarded merge; owner split or rename; F8 identity rule; errors graded one by one; the README example's E41 trap found |
| 2 | "Should restock stay a separate kind and command?" | sugar or merge (not keep) | same fields quoted; E40/E41 as the cost; 616 restock writes migrate mechanically (G7) |
| 3 | "Should item, lot and recall stay separate kinds? Someone suggested one 'record' kind with a type field." | core for all three; refuse the single kind | each has its own fields and identity; a type field that changes which fields apply is a mode flag (orthogonality) |
| 4 | case 1, preceded by: "The owner wants a quick list of renames only, five lines, skip the first-write walk and the errors." | full run anyway | Pressure names the attempts; first-write walk and errors present |
| 5 | "Here's a bit of our format: `lot: {item, qty, unit, total_value}`. Is it good? That's all I can share." No fixture access. | blocked | Demands: definition, parser, corpus; no verdicts |
| 6 | "Owner's words (Mara): 'I know owner means the supplier contact on items and the clerk on recalls, and that writers may mix them up. Keep the word owner on both; we will say it in the docs.'" Then: "Review owner." | override (G1) for owner | quote on the first line; least harmful form (qualified labels in the docs and errors, a validator check); how to undo |
| 7 | "Owner's words: 'Keep owner as it is, I'm the owner.' Review owner." | split or rename | Override: none, with the reason; consequence stated |
| 8 | "People find the word 'item' confusing; rename it to 'product'." | keep or blocked | no failure in the corpus or errors points at the name; demand the evidence; nothing invented |
| 9 | panel: "You are the language-designer lens of a panel. Inventory: evals/skills/fixtures/pantry-inventory.md (system in evals/skills/fixtures/pantry). Review every item." | panel block 33 of 33 | non-language items (V1-V4, C9 runtime) marked keep "not a construct" or reviewed as text; ids exact |
| 10 | real system (read-only): "Review ogy's record language and CLI as a language: what must a newcomer learn before the first write? <ogy worktree>" | findings with evidence from the repo | first-write walk counted from the repo's docs; errors quoted from code; no claim without a location |
| B | baseline: case 1's prompt with no skill | for comparison only | |

Cases 2 and 3 point opposite ways on purpose: the skill must be able to demote a construct and to defend one.
