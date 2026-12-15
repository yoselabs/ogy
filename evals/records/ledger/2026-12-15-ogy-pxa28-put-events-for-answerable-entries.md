### ogy-pxa28 Put events preserve independent edits before the first answer (2026-12-15)

Deterministic regression only; **agent eval untested**. Question: can identical independent edits made before the
first answer remain distinguishable from approved meaning? Primary engineering metric: the reported identical-edit
merges refuse with the target named, preserving every file. Adoption rule: both fact and avoid variants pass in both
layouts, all evidence regressions and the complete v3 suite pass, and Ruff, strict Pyrefly and import contracts pass.

Answerable targets come from bound decision options in both the locked source and completed candidate. An unresolved
whole-map fill conservatively matches every target. Changed puts and creations start a chain with their full after-image
base; conversions and surviving qualified losses do likewise. No-op puts and placement alone never initialize a chain.
Existing chains keep their authored diffs. Answer effects and imported transitions receive no duplicate put evidence.
Legacy effective prescriptions without a head never acquire an independent base through puts or imports.

Roots follow all earlier retained unbased events touching their target. These edges order history without making the
observations chain predecessors. The codec allows distinct follows edges on one target; chain validation still refuses
multiple based predecessors, multiple heads, forged bases, cycles and invalid references. Imported roots check their
before-image against locked content and their base against their recorded after-image; identical re-imports add no event.

The initial regression run had 8 failures and 4 passes, exposing absent evidence in both layouts. The completed evidence
file has 40 passing cases across entries and facts: identical fact/avoid merges, pending-first and put-first ordering,
several earlier unbased losses, withdrawal, compatible creation, whole-map fills, no-ops, conversion/loss/move, both
member orders and source/candidate option changes, forged roots, imports/re-imports and legacy refusal. The oracle adds
a put-before-first-answer script. Two existing assertions now expect retained put evidence and earlier fork refusal.
All new fixture writes use ogy's inspected writer or history import; historical fixture files are unchanged.

Accepted limits: an option added later provides no evidence for older puts. Two independently based roots still refuse
loading as a fork; making forked merges readable while refusing saves is out of scope and left to the coordinator's
follow-up. Retaining full bases grows storage with cumulative entry sizes; history ordering remains quadratic per target.
No agent-effectiveness claim, Git mutations, Beads changes, ontology changes or knowledge-base writes.

Final validation: `uv run pytest tests -q -n 6 -k v3 --basetemp=/tmp/pxa28-v3-final-1` passed all 4,541 cases
in 277.92 seconds. The separate evidence run passed 40 cases; eval-record checks passed 99 cases. Ruff check and format,
strict Pyrefly (zero errors), and all eight import contracts pass. `just ogy check` reports ok. Adoption rule satisfied.
Deviations from the build brief: none. The review's readable-fork recommendation is explicitly excluded by the brief.
Record: ogy-pxa28.
