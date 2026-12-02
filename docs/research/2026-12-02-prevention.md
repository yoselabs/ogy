# Why agents err in ogy's knowledge base, and what prevents it

Read-only on the worktree at 8dc3aef5; `git status` is clean. Planted-fault puts went to a scratch clone. The chain sample is small (15 pairs, 5 stale rules), so the shares below are indications.

## 1. Problems by class

**Tool behaviour**
- **Search rewards a lucky guess.** `ogy find` needs every word as a substring: the newer question's own words found the older decision in 0 of 15 pairs; three hand-picked noun pairs did find theirs. `--area software/writes` prints "nothing found"; only the bare `writes` works.
- **The built "asked before?" printer ranks poorly.** It counts raw shared words of the question only (`src/ogy/asked.py`): the older decision is in its top 3 for 3 of 15. A decision has a median of 22 others over its threshold, and the older one tied with 13 to 49. It never reads rules.
- **One check hides the rest.** A record with 10 planted faults: round 1 reported only the missing `decided`; round 2 reported the other 7 refusable classes at once, in 29 lines (23 lines for 13 avoided-word uses). A put took 10 to 18 s. `--dry-run` is decided (`put-dry-run`) but `ogy put --help` has no such flag.

**Ontology shape**
- **No link says "this changes that".** For 5 stale rules, the newer decision names the old rule 0 of 5 times; 4 of those rules are set by another decision, so the sanctioned route is to ask that decision again. Re-asking is used (54 decisions have two answers), but in none of these chains.
- **Most answers are prose.** The chosen option sets nothing in 236 of 341 decisions (they pass as cited by code). Where `sets` exists, no address is set twice (145 addresses). The later decision of a chain set nothing in 11 of 14 (79%, base 69%).
- **One area is a heap.** `software/ontology` holds 153 of 341 decisions and 22 of the 24 chain members.

**Instructions**
- About 21% of instruction sentences restate another home (126 of 454 matched by word overlap across AGENTS.md, skills, guidance.md and kind files; 9 of 12 sampled were real; estimate). The AGENTS.md block and its source `agents.md` differ in 53 diff lines, both sides counted.
- AGENTS.md ("a proposal becomes a decision") contradicts answered `proposal-is-written`.

**Agent practice**
- Whole-sentence search, then patch until green. 15 of 53 ledger items are refuse-and-retry (my hand count; the ledger is self-reported).

## 2. Hypotheses

| | Verdict | Number |
|---|---|---|
| H1 partial view | Holds | 0/15 by sentence; printer 3/15; IDF-weighted, stemmed rank over id, title, question, labels and decided lines 14/15 (today's labels). Split: richer text alone 6/15, IDF alone 6/15, both on id+title+question 10/15 |
| H2 missing link | Holds | `because` reads the reverse way: `reason-changed-is-work` re-asks the citing decision when the cited one changes. `new-decision-meets-its-neighbours` cites 1 of its 3 neighbours |
| H3 two homes | Holds | about 21% (estimate) |
| H4 unknown words | Refuted as a refusal | Misses zoom: areas, names, map, flow, detail, band, zoom are all in a 10,000-word list. Flags 57% of entries (Google 10k), 44% (subtitle top 20k), 31% (subtitle 50k), 1 to 2 words per flagged entry; top hits `worktree`, `typescript`, `markdown`, `cannot` |
| H5 late feedback | Partly | 2 stages, not one per fault |
| H6 batch answers | Not supported | 54% of answers land in bursts of 5 or more; the later chain member did so 9 of 14 times (64%) against 61% for all decisions |
| H7 volume | Partly | Concentration: 92% of chain members in one area. The decided base is small: 6,383 words of chosen `decided` lines, 2,159 of rules |
| H8 (added) prose answers | Weakly | 79% against 69% |

On zoom, with today's checks run on the original text (`--rev 447cc15a work`): `sets nothing` and `number in text` fire; `list in text` does not flag the five band names. A capitalised word mid-sentence flags 17 of 341 questions (the band names, else Fable, Python, Git, Rust).

## 3. Recommendations, by problems prevented

Each is a proposal on a decision that already asks; none is new ground.

1. **Help that ranks, at put** (option on `question-asked-before`). Rank by IDF and stemming over id, title, question, labels and decided lines; include rules (the 5 stale rules ranked 1, 1, 1, 1, 2 of 77). No score separates true pairs (0.14 to 0.42) from the median nearest neighbour (0.31), so it prints a top 3 and cannot refuse alone. A stricter option: the put says `same`, `changes` or `apart` for each line; that reverses "never refuses" and costs three verdicts per decision. Without it: 12 of 15 neighbours stay unseen.
2. **Deterministic: a `changes` link, new to old** (option on `new-decision-meets-its-neighbours`; `later-answer-changes-an-earlier-set` rejected takeover, so the old decision keeps its address). Check: the old `decided` line and the rules it set are restamped in that put. Without it the rewrite duty hangs on a link with the reverse meaning.
3. **Deterministic: names that no longer exist.** A backticked `ogy <command>` must be a command: 20 mentions of 5 absent commands (`intro` 10, `view` 6) in 12 files, some in unchosen options or planned. Measured for commands only, 1 of the 8 hand-checked chains; `distinct` in rule `area-entry` is not backticked, so fields need the named-entry check first.
4. **Tool: build `put-dry-run`; fold the `decided` gate into the one pass; one line per avoided word and field** (bead ogy-7au covers part); make `--area <layer>/<area>` work or refuse.
5. **Help: decided lines by area.** `ogy find --kind decision` prints questions, not answers. `software/ontology` is about 2,900 words. It pulls against pain `too-much-to-read-first`, so per area and on request.
6. **Instruction: one home.** Check that the AGENTS.md block equals the render of `agents.md`; fix the line that contradicts `proposal-is-written`.
7. **Lasting answers set a rule** (option on `where-a-code-answer-lands`); weakest evidence here.
8. **Do not build the unknown-word refusal.** A capitalised-word hint is the cheap part worth having.

## 4. Before writing any entry

1. `ogy glossary <layer>/<area>`: a word used in a special sense is a term first.
2. `ogy find --kind decision --area <area>` and `--kind rule --area <area>` (bare area name): read the area's questions and rules whole.
3. `ogy find <noun>`, one or two nouns at a time, never the sentence; include removed hits.
4. `ogy show <hit>`: read `decided (computed)` and `Settles`. Same question: add an option there. It changes: rewrite its rule and decided line in your put.
5. `ogy impact <address>` and `ogy find --cites <address>` for whatever you change.
6. `ogy kinds <kind>`: a closed list is an enum, a number a quantity, a named thing a backticked address.
7. `ogy put` once; read every refusal and every "asked before?" line before retrying.
8. `ogy work <layer>` and `ogy check`: what the write left owing.

## 5. Not checked

- The sweep's ~59, ~30, ~20: only 15 pairs and 5 stale rules were verified.
- The ranker was scored on known pairs; its usefulness on unrelated decisions is unmeasured.
- Retries in session transcripts; field and kind names for recommendation 3.
- `ogy history` cut at 100 commits, so the first write of older chains was not read.

Scripts: /tmp/claude-501/-home-iorlas-Workspaces-ogy-e7ef37fafaf0a2b7-ontology-review-session-749f16/ab5f44fd-4b79-46e3-854b-ea3ff932d9ce/scratchpad/prev/
