# The storage layer: one port, one clash rule, shared often

2026-12-27. Design only; step 1 is being built on `lane/document-store`. All of it is proposed until the owner decides
(`decision/one-storage-port`, `decision/how-a-second-person-joins`). The papers it draws on are not in the repository.
Marks: **[run]** measured or tried on a copy; **[read]** read in code; **[paper]** argued, not run.

## 1. The picture

- The **shared place** is where people's work meets: today a Git repository of text files, later perhaps a database.
- The **working database** is where a command works fast: today a local SQLite file that follows the files and can be deleted.
- A product reaches both through one **port**: read the base, save changes against what was read. Sending to others and
  asking what happened to one entry join the port when they are built (sections 4 and 8).
- Above the port sits one **clash rule**, the same whatever is behind the port: it takes the version two people started
  from and what each made of it, and returns the sum, or the fields a person must choose between.

```
     ogy: entries, events, settling, checks            a2kay (later): notes, graph, search
                    \                                        /
                     +---- the clash rule (one module) -----+
                     +---- the port: read, save ------------+
                                      |
     files base (now): text files in Git + local SQLite        database base (later): one shared PostgreSQL
```

## 2. What the owner said on 27 December, as I read it

His words were dictated; these are readings, to be checked with him.

| reading | what it changes here |
|---|---|
| a. Share often. Git should work like a database that commits at every change; long separate branches for knowledge are "weird" | a third call, `sync`; the tool commits and sends; reopens when an answer is published (section 8) |
| b. History belongs behind the abstraction too; its database form can wait | a fourth call, `history`, when a2kay arrives (section 4) |
| c. A save is never lost because sharing failed: keep it, say so, send later | `save` and `sync` are two steps; `sync` reports what is unsent and never takes a save back (section 7) |
| d. Hand edits: ogy no. a2kay: possible, discouraged, taken in and reconciled | a setting where the base is built: refuse, or take in as one more side of a meeting |
| e. One strategy for clashes on any backend, perhaps a shelf module | the clash rule becomes its own module (section 5); the event I named for it has come |

## 3. What each set-up gives and lacks

| | Git + text files + local SQLite | one shared PostgreSQL |
|---|---|---|
| others see a change | after a commit and a push; at once only if the tool does both at each save | at the save |
| two changes meet | when one side takes in the other | at the second save |
| a base that differs per code branch | free | none, unless built |
| offline | free; sent later | none: the owner accepts this unless ogy becomes a web application |
| old states, review beside the code | any commit; the pull request | none, unless built |
| sign-in, rights, backup | the Git host | someone must run them |
| whole batch or nothing | built: ogy's journal, 465 lines | free |
| history of one entry | commits, or ogy's event files | rows that someone must design |

With "share often" the left column moves toward the right one, which is the owner's point. What stays different is the row
on code branches, and section 8 is about it.

## 4. The port

```python
@dataclass(frozen=True)
class Document:   fields: Mapping[str, Plain]; body: str | None = None
@dataclass(frozen=True)
class Unreadable: reason: str; data: bytes
@dataclass(frozen=True)
class Stored:     digest: str; content: Document | Unreadable

@dataclass(frozen=True)
class View:       id: str; documents: Mapping[str, Stored]
@dataclass(frozen=True)
class Put:        name: str; document: Document
@dataclass(frozen=True)
class Delete:     name: str
class Stale(Exception): ...                      # the base is not the view you read; nothing was saved

class Base(Protocol):
    def read(self, at: str | None = None) -> View: ...          # an old state a base lacks is refused by name
    def save(self, changes: Sequence[Put | Delete], *, seen: str) -> View: ...   # whole or nothing, or Stale
    # step 5, after the owner's card:
    def sync(self) -> Shared: ...                # Shared(unsent: int, problem: str | None); never undoes a save
        # when a2kay arrives:
    def history(self, name: str, limit: int = 20) -> Sequence[Step]: ...   # Step(state, at, by, note)
    # and View gains `apart`: for a name Git left unmerged, Apart(base, mine, theirs)
```

- `View.id` is the hash of all names and digests. No lock is held between `read` and `save`.
- Two calls now, as settled. `sync` is the third, on the owner's card. `history` and `apart` come with a2kay.
- `apart` would hand over the common version and both sides of a file that a stopped merge left in two versions; a
  database base never has one, since there the second save meets the first and gets `Stale`. a2kay needs it to stop
  locking its whole vault. ogy does not: it settles from its events and the conflict text (`Unreadable.data`), and it also
  asks Git which operation stopped and whether a revert takes history files away, which `apart` does not carry. So
  `storage/unmerged.py` (167) keeps its Git reads for now. That leak stays, stated.
- `history` answers "what happened to this entry, when, by whom", newest first; a `state` fits `read(at=)`. It does not say
  what a change followed, because that cannot be asked of every carrier: 833 of ogy's 1,069 events name nothing [run]. On
  Git it is the commit log of one file, which is what a2kay's `History.log` and `read_at` are today [read]; in a database
  it is rows. ogy does not call it: its events are its own documents and survive a squash. So a2kay's ADR 0040 can
  stand: history stays "the commits", reached through the port, with no second log.
- Settings where a base is built: create-only names, the format mark (a newer one is refused before any read or write),
  and what a hand edit is (refused, or taken in).

## 5. The clash rule, as one module

What stopped the second architect's design still holds: ogy's events cannot be the shared stored thing (833 of 1,069 follow
nothing; ogy's own rebuild returns 41 of 541 entries without their files; its rule reads other entries) [run]. But the
owner did not ask for a shared change set. He asked for one rule. A rule needs only three versions, and every backend can
supply them: the view read and the view after `Stale` on a database; the stopped merge on Git; events in ogy.

```python
def meet(base: Document | None, sides: Sequence[Document | None], rule: Rule) -> Met: ...
def settle(met: Met, choices: Mapping[Path, Plain]) -> Document: ...
# Rule: for a field path, "one" (one value), "members" (a set, merged by member) or "text" (merged by line);
#       and whether the same new value on both sides agrees or is still asked
# Met:  document (the sum of what does not meet), open (each field with its base value and every side's value)
```

Pure: no storage, no Git, and the order of sides does not change the result. The product supplies the rule per field, what
a person is shown, and where an unsettled clash is kept.

**ogy does not call `meet`.** Its rule does not work on a start version and sides: it compares single writes pair by pair,
by which event saw which (`events/history_merge.py:76-97`), and it knows which answer holds which field. That is what sank
the handed-in `join`, and a flat list of held fields would repeat it. So ogy keeps its ledger and its fold (about 1,000
lines in `events/`), and what the two products share is the kernel below them: which fields differ, whether two changes
touch one field, and carrying a change onto a version (`entries/fields.py`, about 45 lines). `meet` is that kernel with a
front for a product that has no ledger: a2kay, and any product on a database after `Stale`. "One strategy" is then one
rule (different fields both stand, one field is asked) in one kernel; it is not one function that both call.

Tried [run], one start version and two sides:

| case | ogy's kernel (`entries/fields.py`) | shelf `yaml_merge.merge3` | plain `git merge` of a note |
|---|---|---|---|
| different fields | both stand | both stand | **conflict** (the lines touch) |
| same field, different values | ask | conflict | conflict |
| same field, same new value | **ask** | agrees | agrees |
| both append to a list | ask | conflict | not tried |
| body changed in two paragraphs | not covered | not covered | merges |

So the rule exists three times: in the shelf, in ogy (differing in one line: the same value still asks) and in Git's text
merge, which disagrees on the commonest case. One kernel should survive; which code it is built from is step 4's to settle,
on plain values, with an absent side against an empty mapping, and with three sides, none of which I tried. For "the same
on every backend" a2kay's sync must call the module per file and not trust Git's text merge.

| walk | over Git | over a database |
|---|---|---|
| a2kay: Alice edits paragraph 1 and sets `status: done`; Bob edits paragraph 3 and sets `status: blocked` | each server commits; the one that syncs gets the three versions, body by line gives the sum, `status` is open. Only this note is marked; the vault is not locked | Bob's save gets `Stale`; he reads again; the same `meet`; he is there, so he is asked now |
| ogy: Alice answers a card with option a, Bob with b | two event files, both arrive; ogy's ledger sees two answers that never met; whoever took the other in is asked (`ogy resolve`); the settling event follows both | Bob's save gets `Stale`; ogy reads again and, as built, refuses him: he sees her answer and answers again. Storing his as a challenge, the same data as over Git, needs two rules changed (section 10, tests 1 and 3) |

Against the known ways: **diff3** merges lines and is right for a body, wrong for fields (first row of the trial).
**Field-level three-way** is the owner's ruling (different fields both stand, the same field is asked) and is the module.
**CRDTs**: his instinct fits in two places. The result must not depend on who merges first, which is the property CRDTs
are built for; and ogy's events are already the simplest one, a set that only grows. It does not fit in one: a CRDT settles
the same field by itself, usually newest wins, and he ruled that a person is asked. Keeping every value until someone
chooses is what ogy's fork is. A CRDT library also needs its marks on every change, which a hand-edited note cannot carry.

## 6. Inside and above

Inside the files base: reading the working copy and a commit (`git_reader.py`, 350), staging in a stopped
merge (`staging.py`, 97), the journal and recovery (465), the write (`publication.py`, 203), the lock (285), the YAML
spelling and the memo (about 250, new). Later: committing and sending.
Above, in ogy: events, the ledger, settling, checks. Still reading Git around the port, about 370 lines: `unmerged.py`
(167) and `leftovers.py` (60); `write/look_at_main.py` (144), which `sync` replaces; `check/src_inspection.py`, which reads
code and not the base.

Each product writes about 100 lines: where the base is built, the mapping to `Document`, the read-again loop, and, without a ledger, its rule
for `meet`. New shared code stays under 500 lines by the critic's count, plus the module. a2kay's 16-method store is not shown
to shrink to this.

## 7. Saving

**One rule for both products: whole or nothing on the machine; never taken back because the remote was away.** `save` ends
when the files hold everything. `sync` is a separate step; when it fails the save stands and `Shared.problem` says what to
fix. a2kay's commit and push are already "best effort" in this sense [read]. ADR 0040, in two halves: "history is the
commits, no second log" stands (section 4). "What landed is kept" (`core/write_scope.py:14`) would change in one narrow
case, a save of several files that dies half-way, which would be finished or taken back. The owner's "no" to undoing I read
as about the remote; the narrow case is not covered by his words and needs its own card.

**Direction, measured** [run, trial on a full copy, 25 runs]: files first and SQLite first do not differ in speed.

| | figure |
|---|---|
| storage step of a save, 1 entry / 10 entries | 1.5 to 2.4 ms / 10 to 13 ms, every design that writes files |
| the next command reads it | 105 to 159 ms, every design |
| to notice what Git changed: stat every file / read and hash every file | 2.8 ms / 26.7 ms |
| first load with no memo; a later load | 8.6 to 11.6 s; about 0.06 s |
| a branch comes back, memo keyed by content / by file | 120 ms, 0 parsed / 344 ms, 200 parsed |

What decided it was loss, not speed. With the save in a file, `git switch`, `git pull` and `git worktree remove` refused
every time. With it only in SQLite, Git saw a clean tree and went ahead every time, and a stream that outlived the command
lost acknowledged saves. So: **the files hold the save before the command says done.**

**The exact rule:** no entry, event or answer exists only in SQLite once a command has said done; deleting every SQLite
file then loses nothing. For the length of one save the base may keep, there or beside the lock as today, what it needs to
finish or take back that save.

**Could an intent record in SQLite replace the journal (465 lines)?** In the model (design F) it was whole at all 7 kill points and
never mixed batches in 24 rounds of six writers, in 48 lines of its own; plain files first left half a batch at 2 of 6. Against what the real journal covers: on paper only, and smaller than it looks.

| the journal covers | the intent model |
|---|---|
| fsync and power loss | not tried (tmpfs). SQLite must run with full sync; the shelf's packages set the weaker mode |
| SQLite deleted between intent and files | tried: half a batch, no word. The memo's rule is "delete when in doubt", so the intent needs a file of its own |
| a hand edit, or a `git switch`, between kill and recovery | tried: taken back with a line saying so, the hand edit kept |
| create-only history files, file modes, links, folders made | not modelled; this is most of `publication_recovery.py` (325) and stays |
| writers of overlapping but different batches | not kept apart in the model: one intent table for the base |
| staging in a stopped merge; deletes and moves | not modelled |
| an older ogy finding a half-done save | it looks for today's journal file, finds none, and reads a torn base |

The honest saving is the journal's own encoding (140 lines), for a second SQLite file and a break with older ogy. Step 3
stays as it is. It becomes a later step if a kill test on the real files base, on a real disk, at every step, with deletes,
history files, a stopped merge, the SQLite file removed after the kill and an older ogy reading, shows all old or all new.

## 8. Sharing often, while the shared place is Git

| rival | what it is | what it costs |
|---|---|---|
| 1. as today | the base travels in code branches; ogy never commits | others see an answer at a merge; this is what he calls weird |
| 2. commit and send at each save, on the branch that is checked out | a2kay's way: commit the touched files, push soon after, take in and meet | small; but on a feature branch nobody sees it until the merge, so knowledge work must be done on main |
| 3. one knowledge line the tool owns (its own branch or repository, its own checkout) | a2kay's owned vault; every save lands on the one line from any worktree | behaves like the database; loses review beside the code and "the base at this code commit"; a large move for ogy, not sized |
| 4. a side ref that carries answers only | decided against in `answer-publish-moment`; in the trial an old tool's write never reached it and hand edits were never read [run] | rejected |

**The strongest objection to his view.** Some knowledge is a statement about code that is not merged. About 50 of 541 live
entries name a place in the code [run, text search: 45 name `src/`, `tests/` or `tools/`; 51 carry a `code:` or `doc:`
link], and `ogy check` reports a place that does not resolve in the checkout (`C1.source-location`) [read]. On one shared
line, an entry that names a test on someone's branch gets that finding on main. Whether the finding counts as work left
or as an error I did not establish. 111 of 190 merged branches changed the base; 23 changed base and code together.

**Is "proposed until its code is merged" a state in the data?** Partly, already. A decision is proposed until answered, and
"decided" is apart from "built" (the built records, a proof). Review of a decision is the owner's answer, not the pull
request. What may be missing is one state: "names code that is not in this checkout yet", shown as work waiting.

**My choice:** rival 2 now, as the mechanism, because it is the same code whichever line is chosen later, it is what a2kay
runs, and it gives ogy a complete hand-edit check (a base file that differs from the last commit and that no save explains
was edited by hand; today ogy can tell for 55 of 541 entries [run]). Rival 3 is where his words point, and it is the only
one in which Git and a database behave alike; it should be his card, once the finding above is known to be work left or made so.

Protected main and pull requests: rival 2 on main needs the right to push `docs/kb` without a pull request, or a pull
request that merges itself. A red gate: `ogy check` runs before the push; a clash is data and is sent, a broken base is
not. A refused push: take in, meet, push again. Offline: commits wait, `Shared.unsent` counts them.

**Answered decisions this reopens:** `answer-publish-moment` (chose not-now; needs a new option: at once, by commit and
push, no side ref); `unsettled-clash-blocks` (chose "nothing else changes on that branch"; on one shared line that stops
everyone, which is the a2kay lock he wants gone, so "only what it touched"); `look-before-answer-save` (taking in before a
save replaces it); the rule that ogy never commits (found by search in `decision/v3-history-layout`, not read through).
`who-may-answer-shared-kb` stands, but becomes urgent: 3 of 1,069 events carry a person's name.

## 9. Steps

| step | what | accepted when | deletes |
|---|---|---|---|
| 1 | Read side with the memo, keyed by content (being built) | reads after checkout, stash, pull and back equal reads with the memo deleted; a damaged memo is rebuilt; a changed word inside the memo is caught or the risk is written down (the trial showed it unnoticed) | YAML parsing at call sites |
| 2 | Repair the history check; a "checked" memo only if needed | same findings on every fixture; 2.8 to 5.3 s falls | repeated ledgers |
| 3 | `save` behind the port over today's journal; memory base; one suite | suite green on both; kill at every step leaves old or new; newer mark refused; `read(at=)` refused by name on the memory base | `reuse.py` (82), the second load, `stage_candidate`'s copy |
| 4 | The field kernel and `meet` as a module with no ogy import, inside ogy first; to the shelf when a2kay calls it | the trial table as tests, plus plain values, an absent side against an empty mapping, three sides; ogy's fixtures unchanged; a body meets by line | one of the three copies of the rule |
| 5 | `sync`: commit each save and send. After the cards | a save made offline survives and is counted; a refused push ends sent; a hand-edited base file is named | `look_at_main.py` (144) |

Steps 1 to 3 do not depend on any reading in section 2. Step 4 moves earlier than I had it. Step 5 is new.

**Not now:** `history`, `apart`, Markdown, `Move`, `get` (a2kay on the port); a `seen` per document (many writers at once); the
intent journal (its kill test); `Traits`; PostgreSQL (a second person who does not use Git); the knowledge line of rival 3.

## 10. The critic's 15 tests

| test | stands |
|---|---|
| 1 two answer online | files only as built. On a database the second answer is refused and asked again. Storing it as a challenge needs `refuse_forks` in `save_locked` changed: today any fork stops every write (`check/checks.py:33`), and on a shared base that stops everyone (`decision/unsettled-clash-blocks`) |
| 2 two answer offline | files only; the owner accepts no offline on a database alone |
| 3 both stand | files only as built. On a database ogy refuses a patch when the entry changed since (AGENTS.md, `seen`); that rule must become "read again, save when no field is shared". a2kay through `meet`: on paper |
| 4 undo with dependants | partly: ogy's gaps stay (an option that withdraws an entry) |
| 5 kill mid-save | passes once step 3 is built; one rule for both products needs the owner's yes on a2kay |
| 6 hand edit | ogy: 55 of 541 today, all with step 5. a2kay: taken in as a side of a meeting, on paper |
| 7, 8 checkout under the memo; delete the memo | pass with step 1 |
| 9 old reader | passes once step 3 is built |
| 10 third product | about 100 lines and a rule for `meet`; a2kay not shown to fit |
| 11 old events | passes: never touched |
| 12 one suite; 14 missing power | pass once step 3 is built |
| 13 delete travels | waits on slice 5 of `settling-a-clash.md` |
| 15 move house | ogy on paper (2,479 files spell back byte for byte [run]); a2kay's history stays in Git |

## 11. Rejected

- **A set of changes as the stored shared thing.** The facts in section 5. Its `join` and `sync` were right as calls; the
  stored model and the store calling the product's rule were not.
- **SQLite first with a stream to files.** Section 7: no faster, and it lost saves.
- **Trusting Git's text merge for notes.** It stops on two different fields.
- **A CRDT library; a PostgreSQL base now; one engine with switches; no port at all.** Sections 5 and 3; and 68 of 136
  modules import `ogy.storage`, so the memo needs a seam anyway.

## 12. What would prove it wrong

1. The kernel cannot be shared: ogy's fold and a2kay's `meet` need different answers to "do these two changes touch one
   field". Then there are two rules, and the owner's "one strategy" is not met.
2. a2kay's sync cannot hand over three versions per file without stopping the merge for the whole vault.
3. `Stale` is frequent with several agents in one worktree, and reading again costs more than the lock did.
4. Commit at each save floods code pull requests or reviewers; then rival 3 is forced, with its cost.
5. The memory base needs a call the files base lacks; or ogy needs a hook inside `save` after all.
6. a2kay cannot be put on four calls.

## 13. Not checked

- Nothing in sections 4, 5 and 8 is built. `meet` was not written; the trial ran the two existing rules and Git only.
- The 47 code-citing entries were counted by field name; how many of the 111 branches touched only such entries is unknown.
- a2kay code was read at `origin/main`, not run. No SQL was run. Power loss was not tried by anyone.
- Why 14 entries rebuild from history to something other than their file.
- Whether the owner's "no" on undoing covers a half-done save on one machine; that he accepts no offline on a database
  is also my reading of dictated words.
- How `ogy check` grades `C1.source-location`; which decision holds "ogy never commits".
