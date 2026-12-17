# v1 to v3 converter dry run (phase 4a, ogy-0hdb, ogy-h4zr)

**Untested as an agent eval**: a deterministic dry run. Question: can a raw v1 knowledge base be read and mapped to v3 with
every entry, part and field accounted for, and what has no v3 home? Primary metric: **accounting**, the share of v1
top-level fields with exactly one status (converted, partial, lost, refused or awaiting phase 4b); `partial` means the
field was read and part of it has no home, and each dropped part is a row in `loss-detail.md`. A status is a claim the
tests check on synthetic cases, not proof that nothing was lost. Adoption rule: 100 percent, the
converter writes nothing into the knowledge base, and every converted entry passes `validate_entry`.

Run (read only; the only files written go to `--out`):

```bash
uv run python -m ogy.convert docs/kb --out evals/convert/own-kb
cp -r tests/fixtures/tool-library /tmp/tl && printf 'evidence:\n  code: [.py]\nproof: [.py]\n' > /tmp/tl/ogy.yml
uv run python -m ogy.convert /tmp/tl/docs/kb --check --out evals/convert/tool-library
```

### `--base DIR`: the converted base as files

```bash
uv run python -m ogy.convert docs/kb --base /tmp/v3base
```

`DIR` must be absent or an empty folder (a non-empty one is refused, nothing written). It cannot be `docs/kb`: the converter reads
v1's files and Git history there. What it writes is the v3 base layout, the files v3's own publication names for the converted snapshot:

- `DIR/base.yml`: `format: ogy-v3` and `constitution: area/principles`;
- `DIR/entries/<kind>/<id>.yml`: one file per converted entry;
- `DIR/entries/history/events/<key>.yml` and `history/content/<key>.yml`: the owner-answer events and their retained content.

The run then reads `DIR/entries` back with v3's loader and runs v3's check on it, and prints the saved base's findings next to the
in-memory check (`--base` implies `--check`): `v3 check on the saved base: N findings; in-memory check: N findings (equal)`. The
exit code is 1 when v3 cannot read it back or the two differ. The check counts include the answer events (history).

Putting it in this repository in place of v1 (switch steps, owner's go first): convert from the commit that is to be replaced
(`--base` to a folder outside the repository), remove v1's `docs/kb` with `git rm -r docs/kb` in the switch commit, copy
`DIR/base.yml` to `docs/kb/base.yml` and `DIR/entries` to `docs/kb/entries`, run `ogy3 check` there and compare with the printed count, and commit.
The v1 history stays in Git; the converter reads it only from that earlier commit.

Why the files are not written with v3's batch writer (`save_batch`), which refuses the converted set: (a) an answer event's
before-image can name an entry the same batch creates (`decision/agent-hooks-print-what-is-owed`, set by an answer on
`decision/agent-hooks`), and the writer compares it with the base as it was before the batch; (b) two answers that leave one entry
unchanged count as a fork (`flow/answer-under-delegation`, set by both options of `decision/capabilities-realize-goals`),
which the writer refuses and the loader tolerates. Neither trips a real answer on the saved base: answering
`decision/agent-hooks` and `decision/capabilities-realize-goals` on it was accepted (`can_save`; the findings it printed are
the base's own, already counted).

The command first runs v1's own `check` (the ontology resolved as `ogy check` resolves it) and **exits 3 and builds nothing** unless
it is clean; the fixture needs an `ogy.yml` naming its evidence suffixes, as its own tests do.

| Run | v3 entries | invalid | events | groups merged | clashes refused | fields: converted / lost / refused / awaiting 4b |
|---|---:|---:|---:|---:|---:|---|
| `own-kb` (docs/kb, v1) | 676 | 0 | 260 | 49 | 5 | 2317 converted / 268 partial / 1101 lost / 55 refused / 439 awaiting |
| `tool-library` (fixture) | 28 | 0 | 1 | 2 | 2 | 86 converted / 16 partial / 53 lost / 18 refused / 9 awaiting |

Files per run: `loss-report.md` (summary by §9 row), `loss-detail.md` (every loss, one row each, with address, field path
and what was lost), `identity-map.md` (v1 address to v3 identity, parts and options included; one v1 address may map to
several rows), `events.yml` (the loss events and the owner-answer events with their retained content; `answers.md` lists every v1 answer as emitted or listed with its reason). The fixture run also ran the v3
check over the converted entries: 43 findings: missing reasons and alternatives, flows with no start. The same check on the 676 entries of `own-kb` takes about 12 s now and gives 829 findings (861 over the entries alone, without the answer events); `docs/thoughts/phase4-rehearsal.md` reads them.

## Reading

- Conversion is conservative: **no id is invented.** Entries of one id merge into one v3 entry in five shapes: a decision with a rule,
  a decision with a principle, a decision with both, an entity with a term, an actor with a term (owner, 2026-12-17,
  `software/ontology/decision/v3-convert-id-clash-kinds` = merge). The host keeps its fields and its `says` (a merged principle puts the entry in the constitution's area, the only way v3 knows a principle, so the 12 principles stay 12); the other entry lends its
  sources and reasons (a rule its `constrains`, a term its `avoid` to an entity) and its own sentence is carried whole in the host's `says`, after ` — Merged <kind>:` (a v3 entry has one `says`; a
  receipt shows the question the owner saw, not the merged sentence). An option's effect on the merged-in entry has no v3 form and is listed. Every
  other clash (a decision with a quantity, a capability or a term) is refused whole and listed: the owner's answer names no host for them.
- `docs/kb` has 49 merged groups: 41 rule/decision pairs, 3 entity/term pairs, 4 principle/decision pairs and the
  `rigid-where-checked` rule, principle and decision. 5 clashes stay refused.
- Removed ledgers: 117 items; 77 became `remove` events (whole entries rebuilt from their snapshot through the live mappers,
  and the parts `facts`, `states`, `steps` with their outcomes, `options`, `cases` and `choices`, ordered by UTC instant);
  the rest are listed (a cut v1 kind has no v3 identity to reserve, an owner removed itself, a removed id reused by a
  live entry is refused, a malformed item is refused or listed unread). v1 recorded no attribution, so `by` is `agent`, `where` is `unknown`.
- Built lines (`built/`, 147 files in `own-kb`) are a listed loss.
- Slice 17 qualified-loss `put` events (the second input class of ogy-h4zr) occur only in a base that already carries v3
  history; no v1 base has one, so none is converted here (follow-up).

- Option effects: an effect on a rule that merged into a decision, a goal removal, and two effects landing on one v3 entry that
  overlap are listed losses, never restated as a different effect (a rule patch would have rewritten the decision's question,
  a null would have deleted the decision). A goal's `says` patch becomes the pain's `wanted`.
- Flows: references are qualified (`flow/x#steps/s`); the declared start step is placed first (v3 enters the first stored
  step); a start entry takes the start step's actor as source, a `schedule` trigger becomes a schedule entry and an `event` trigger an event entry whose source is the state the transition
  enters (the transition itself has no v3 name, so the field is partial; with both triggers the schedule wins); a choice step gets mode `choice`, a case step `automatic` with cases in `order` and the fallback last, a call step `call`;
  a creation transition is a listed loss; guard parameters go to `uses`, facts and states to `reads`.
- Deferred, each a listed loss and a follow-up: `write` effects, `covers_ends` (callee completions to `covers`), a creation
  transition (v3 checks every Move against a prior state; the initial state stays), parts of an entry that was itself removed
  later, the slice 17 qualified-loss events. The v3 check over the 657 own-kb entries runs in about 12 s.
- No local id is invented: a second interface entry of one flow, and a timeout beside a choice named `timeout`, are listed gaps.

## Owner questions this run raises (none answered here)

1. Entity and term of one id (`entry`, `decision`, `review-round`, `loan`; `member` is an actor and a term): the same refusal as other clashes, or merge like rule and decision?
2. Principle and decision of one id (5 groups): refuse both, or keep the decision and make the principle a settled option?
3. A layer is not carried: one area name in two layers folds into one v3 area (4 cases; the product and software `ontology` areas are refused with the term `ontology`); the layers principle is open.
4. Attribution of converted removals (`by: agent`).
5. A dependency with no pin read as an outside actor, a pinned one cut; a setting is cut. The §9 row says "merged / cut" without a test.
6. A rule with no decision of its id becomes a decision whose `says` is the rule sentence, with no options (59 live rules; 79 counting the 20 removed ones).

## Input integrity (PR 93 recheck)

- A directory that cannot be read is listed as unread with its path; a root that cannot be read stops the run, and a root that does not
  exist is a usage error, not an empty base.
- A removed part finds a moved owner only by its original v1 kind and id; a removed item must sit in its ledger's own area, at the depth of
  its kind, with its immediate parent named.
- A decision that cannot be built refuses its merged rule with it; neither stays `merged`.
- `tests/test_convert_inputs.py` holds a hand-written inventory of the fixture's entries, answer-bearing decisions and ledger item; each must
  appear in the identity map or the loss list, whatever the converter's own discovery found.

## Recheck 2 (PR 93)

- Directory entries whose type cannot be told are named as unread, like unreadable directories; the default summary prints every unread
  path (`unread inputs: N`).
- A rule and a decision merge only when their ids are identical; ids that differ in case are a refused clash.
- A removed part needs a legal owner chain (a state under an entity, a case under a step under a workflow, ...), the right address depth
  and a whole parent envelope; the ledger must hold a real list of items.
- A start, schedule, event, options or steps value that cannot be read is a named loss, not a converted field. A decision build that fails
  takes its rows back and the merge count is taken after construction.
- The fixture inventory in `tests/test_convert_inputs.py` lists all 44 live entries and the ledger item, resolves each destination, and has a
  negative control that omits `product/shared`.
- Still open as beads: YAML syntax errors, an unreferenced workflow end, check coverage disclosure, owner chain from the live ontology.

## Accounting by sweep (coordinator decision C17)

Every raw v1 entry and ledger item is read through a tracked mapping (`src/ogy/convert/track.py`); a leaf is consumed when a mapper
reads it. A final sweep (`sweep.py`) lists every leaf, by path with list indices, that was not read, not named by a loss row and not
deferred to phase 4b as an `unaccounted` loss row, and a top-level field that held one is `partial`, never `converted`. A value of
the wrong shape (`cases` as a list, `when` as text, a scalar `proposal`) reads as nothing and is named by the sweep. The summary prints
`unaccounted values: N` (0 on both runs here) and the command exits 1 when anything is unread or unaccounted.

- A scalar a mapper reads and then drops is not seen by the sweep; the mapper must list it (an actor `nature` outside human, ai and
  program is one such loss). An end no outcome names is listed with its sentence.
- Removal envelope, owner chain, home and ledger shape: superseded by the gate below (v1's own check; `chain.py` is gone).
- A YAML error is listed for its file. A removed item whose kind v1 no longer has is cut and listed, not refused.

## Gate: v1's own check first (coordinator decision C18)

Mappers are not made defensive. Invalid input never reaches them: `python -m ogy.convert` runs v1's `check` (landing checks on) over the
folder, with the ontology `ogy check` resolves, and exits **3** with the findings (first 20 printed) unless there are none; nothing is
built or written. The gate lives in `ogy.convert.__main__`, the only module that imports v1; the import-linter contract has exactly one
ignore for it (`ogy.convert.__main__ -> ogy.*`). The sweep's wrong-shape handling (`decline`, the coerce fallbacks) and the duplicated
envelope, owner-chain and parent checks (`chain.py`) are cut: v1's check owns them, and `tests/test_convert_gate.py` runs one mutation
table (25 malformed bases) that each exit 3 and build nothing.

- A removed snapshot goes through the mappers only when v1's field check (`fields_problems`, nested parts too) accepts it for the
  item's kind. Otherwise one loss row (`snapshot`) carries it whole: a whole entry keeps its removal event with only its sentence, a part is
  cut. The own base has 29 such snapshots of 117 items.
- A removal whose original home v1 does not allow (a kind not marked shared in `product/shared`, a bad folder) makes no history; it is cut and
  listed, decided by v1's `layout.locate`.
- A removal's `title` and `said` that differ from the snapshot's sentence are listed losses.
- A principle with a `because` keeps it; a resolvable `why` beside it is a listed loss, not a replacement. A fallback case's or a
  choice's `order` is a listed loss. A transition counts as performed only by a workflow that was built.
- The fixture inventory is now built from v1's own loader (every address, parts included) plus the ledger ids; negative controls drop an
  attribute, an option, a flow entry and all history, and each makes the inventory non-empty.
- Counts after C18 (own base): 651 entries, 76 events (82 before: six items went from a rebuilt event to a whole-snapshot listing or a
  cut), identity rows converted 2081, folded 4, lost 46, merged 125, refused 47, removed 92; unaccounted 0, unread 0. The fixture is
  unchanged except one loss row less (107). Fable's estimate was 52 of 117 snapshots listed whole; the field check here is partial
  (missing required fields do not fail a snapshot), which gives 34.

## Round 5 (Astra on 1855e714)

- **The gate is v1's own CLI path.** The target comes from `ogy.cli.target_of` (flags over `ogy.yml`, so the configured ontology; the converter reads the
  worktree, so a configured revision is not honored) and the findings from `ops.run_check(target, landing=True)`, so the repository name and the merge base are in. The folder must
  be `<repository>/docs/kb`. Regression cases in `tests/test_convert_gate.py` for `product-area`, `bad-path` (a configured ontology),
  `removed-unrecorded` and `edited-append-only` (a Git repository with a land branch and a work branch).
- **Snapshots are checked strictly** (missing required fields fail), nested parts too. Every envelope `title` and `said` is kept in the
  content actually retained for the item or is a listed loss; tested for a snapshot with no sentence, an option (`label`) and an attribute
  (only a `type`). A removed attribute's or state's `parent.position` is a listed loss (v3 holds them by key). A snapshot listed whole is
  shown whole (no truncation).
- **Historical ownership comes from the resolved ontology**: the kind's layer or fixed folder, a single-file kind's id, the owner chain of
  a part (`part_of`) and the key it sat under (`key`), then `layout.locate`. Eight impossible addresses (area `other`, an actor in the
  software layer, a pinned dependency in the product layer, a state under a term, an option under a rule, a wrong parent key, a part with
  no parent, an entity with one) are listed, never events.
- **The inventory verifies output**: every claim for an address must hold (all rows, not one); a `removed` row needs an event whose before
  fingerprint is retained content; destinations resolve in their own scope (an outcome in its step). Nine negative controls delete the
  real output (option, attribute, step, flow entry, proposal, one outcome, all events, all content, both) and keep the claims; each makes the
  inventory name the right gap.
- Counts (own base): 651 entries, 77 events, 29 whole-snapshot rows; identity rows converted 2081, folded 4, lost 44, merged 125, refused
  48, removed 93; unaccounted 0, unread 0. The fixture is unchanged (25 entries, 1 event).
- Not fixed (beads): integer priorities above 2^53 still convert as floats; v1's worktree source skips symlinks and the converter's scan
  follows them; container shapes inside snapshots (an effects mapping, a timeout list) reach a mapper.

## Round 6 (Astra on 78f24ac1)

- **Removal positions**: a removed attribute's or state's `parent.position` is a listed loss whenever v3 does not restore the part at
  that index (it was recorded under a name the tracker never matched, and read as taken). Own base: 6 such rows. Tested against the
  actual loss rows for positions 0, 1 and 7.
- **Names**: the whole entry's id and every part key of a removed address must be v1 names (lowercase kebab-case) before history is made.
- **Snapshot shapes**: a part field must have its declared holding shape (a keyed mapping, a list, or one mapping) before its items are
  looked at, so an empty `timeout: []` or `proposal: []` lists the snapshot whole instead of inventing a part.
- **Symlinks**: v1's worktree source skips them, so the converter names a link as unread instead of reading what v1 never checked.
- **Inventory**: a merged end must find its own sentence among the flow's completions; a removal's retained content must hash back to its
  fingerprint through v3's reader. Four new controls mutate the contents of existing destinations (a completion deleted or replaced by
  the other end, a retained sentence deleted, retained content emptied).
- Counts (own base): 651 entries, 77 events, 2298 loss rows, 29 whole-snapshot rows; unaccounted 0, unread 0. Fixture unchanged.

## Round 7 (Astra on fdabd282)

- **Priorities stay integers** through sorting and restoring (they were floats, so `2^53` and `2^53+1` tied). Tested for live and for
  removed cases.
- **An explicit null part** (`proposal: null`, `timeout: null`) is a present value with no declared shape: the snapshot is listed whole.
- **One accounting rule replaces the per-shape inventory walks** (ogy-jzvw; `tests/convert_inventory.py`). Every leaf of every v1 input
  (a live entry or part, or a removal's snapshot) is found in the re-read output at its mapped identity, listed as a loss, a reading or
  a waiting answer, or refused. A part with no row of its own is held to its owner's destination. An outcome's `then` is found in that
  outcome alone (its own end, never another in the flow). A removal needs an event whose before fingerprint hashes back through v3 to
  content of that entry holding that very qualified part. The same rule passes on the tool-library fixture and on `docs/kb` (0 gaps).
- A conditional case's `order` is now a listed reading ("its position among the outcomes"), so the rule can see it moved.
- Counts (own base): 651 entries, 77 events, 2298 loss rows, 1831 reviewed readings (they were 1813); unaccounted 0, unread 0. Fixture:
  25 entries, 1 event, 107 loss rows, 31 readings (27).

## Round 8 (Astra on 74b2f1e7)

Two losses, fixed as classes, and one inventory rule that replaces the looser lookups.

- **A literal that collides with a v3 sentinel is never coerced.** v3 reads the string `unknown` as the unresolved marker wherever a form
  admits it, and `{fill: x}` as a fill. The converter now writes its own deliberate unresolved marker as `Intended` (`sentinels.py`), and
  after each build re-reads every entry (live, restored whole, restored part) through v3: a place that comes back unresolved or as a fill
  while the converter did not write it is a listed loss with its exact path (`value.2` for an enum member `unknown`). The built value is
  the plain text, so nothing is silently changed. The own base has no such collision (0 rows).
- **A source is decoded only in the forms the converter knows** (`doc:<revision>:<location>`, `code:<location>`). Any other string, such
  as `http://...` or `mailto:...`, is kept verbatim as the location with revision `unknown`; it is never cut at a colon.
- **A removed case names its losses from the whole entry** (`steps.<step>.cases.<key>.when.reads`), as a live one does; before, the step
  was missing from the name.
- **One exactness rule** (`tests/convert_inventory.py`, ogy-jzvw). Each v1 leaf, at its exact path with list indices, has one account: v3
  re-read holds an equal typed value at the place its identity row and a small shared rename table map it to, or a loss, reading or
  waiting answer names that leaf or a container above it. A nearby loss excuses nothing else, and nothing is "found somewhere in the
  base". A null deletion and a patch target count (`sets` keys are translated through the rows). An outcome's `then` is compared as the
  destination it resolves to (a step identity or an end's text). A removal is matched to the event of that item (its `event_key`, its own
  instant and reason), whose before holds the qualified part and whose after does not; its snapshot leaves are checked inside that part
  (a part's own removal row says where) or listed against it. The colon-fragment matching, the base-wide fallback and the inherited whole
  decision scope are deleted.
- Damage controls (`tests/test_convert_exact.py`): Astra's seven reproductions (swapped `term/tool` descriptions, swapped sources, a
  proposal choosing another option, a deleted patch, a vanished guard, a deleted or redirected null deletion, a guard text equal to the
  completion sentence with swapped destinations) and the removal reversals (later event deleted with the first reconnected to the live
  entry, a snapshot changed and hashed again, a retained body swapped with a stranger, swapped instants, a retained case that leads
  elsewhere while a live sibling holds the destination). Each must name the exact identity.
- Counts are unchanged: own base 651 entries, 77 events, 2298 loss rows, 1831 readings; fixture 25 entries, 1 event, 107 loss rows, 31
  readings; unaccounted 0, unread 0, inventory gaps 0 on both.
