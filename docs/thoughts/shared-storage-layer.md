# The storage layer: one port now, and what sharing often needs first

2026-12-27. Design only; step 1 is being built on `lane/document-store`. All of it is proposed until the owner decides
(`decision/one-storage-port`, `decision/how-a-second-person-joins`). The papers it draws on are not in the repository.
Marks: **[run]** measured or tried on a copy; **[read]** read in code; **[critic]** the critic's run or count, not mine;
**[paper]** argued, not run. Sizes are rough estimates unless a file is named.

## 1. The picture

- The **shared place** is where people's work meets: today a Git repository of text files, later perhaps a database.
- The **working database** is where a command works fast: today a local SQLite file that follows the files and can be deleted.
- A product reaches both through one **port** with two calls: read the base, save changes against what was read.
- The **clash rule** (different fields both stand, one field is asked) is the same whatever is behind the port. Today it
  is a rule written down and held by each product's own code, not one function.
- Whether knowledge is **shared often** is the owner's to decide. The port and the first steps are the same under each
  answer; section 8 says what each answer then needs.

```
     ogy: entries, events, settling, checks            a2kay (later): notes, graph, search
                     +---- the port: read, save ----+
                                    |
     files base (now): text files in Git + local SQLite        database base (later): one shared PostgreSQL
```

## 2. What the owner said on 27 December, as I read it

Dictated words; these are readings.

| reading | what it changes here |
|---|---|
| a. Share often: Git should work like a database that commits at every change; separate branches for knowledge are "weird" | section 8: one knowledge line the tool owns is proposed, and four things it needs first |
| b. History belongs behind the abstraction; its database form can wait | a `history` call when a2kay arrives, with three limits (section 4) |
| c. Asked whether a failed a2kay save may be undone: "No", then reasons about being offline, and "or something else is broken" | fits two readings; not settled here (section 7) |
| d. Hand edits: ogy no; a2kay possible, discouraged, taken in | a setting where a base is built |
| e. One strategy for clashes on any backend, perhaps a shelf module | section 5: what can be shared today is a table of cases and three functions |

## 3. What each set-up gives and lacks

| | Git + text files + local SQLite | one shared PostgreSQL |
|---|---|---|
| others see a change | at a merge today; in seconds only on a line the tool commits to and sends from | at the save |
| a base that differs per code branch | free today | none, unless built |
| offline | free; sent later | none; he accepts this unless ogy becomes a web application (my reading) |
| old states; review beside the code | any commit; the pull request | none, unless built |
| sign-in, rights, backup | the Git host | someone must run them |
| whole batch or nothing | built: ogy's journal, 465 lines | free |
| history of one entry | commits, or ogy's event files | rows that someone must design |
| one person on newer code writes an entry | on a branch: nothing. On one shared line: every older reader stops (section 8) | the same: every older reader stops |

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
class Stale(Exception): ...                      # the base is not what you read; nothing was saved

class Base(Protocol):
    def read(self, at: str | None = None) -> View: ...          # an old state a base lacks is refused by name
    def save(self, changes: Sequence[Put | Delete], *, seen: str) -> View: ...   # whole or nothing, or Stale
```

- `View.id` is the hash of all names and digests. No lock is held between `read` and `save`. Settings where a base is
  built: create-only names, the format mark (a newer one is refused before any read or write), what a hand edit is.
- A save of several documents is whole or nothing. A product that wants "keep what landed" saves one document at a time.
  So the port serves both readings of section 7 unchanged.

**What comes with sharing, together and not one by one** (the critic showed they cannot be split):

- `sync() -> Shared(unsent, problem)`: commit, send, take in. It never takes a save back.
- `apart`: taking in can stop on a file two people changed. The base must not call the product's rule, so it hands the
  pieces back: for such a name, the common version and both sides. A database base never has one.
- **`seen` per document.** One id for the whole base means any save by anyone makes every waiting save `Stale`, and ogy's
  read and check between `read` and `save` take 7 to 25 s. `seen` widens to the names a change relied on, each with its
  digest; `Stale` then names what moved. A view id stays valid as "everything", so today's callers do not change.
- A list of what a base can do (`Traits`): once some bases have `sync` and `history` and some do not, "refused by name"
  needs a list to refuse from.
- `history(name) -> Sequence[Step(state, at, by, note)]`, with a2kay. On Git it is the commit log of one file, which is
  a2kay's `History.log` today [read]; ogy does not call it, since its events are its own documents. Its limits: it cannot
  say what a change followed (833 of ogy's 1,069 events name nothing [run]); a moved document loses its past unless the
  base follows moves; a squash turns many steps into one; and a `state` that fits `read(at=)` asks a database base to keep
  old states. a2kay's ADR 0040, "history is the commits, no second log", can stand.

Each is a new method or a wider argument. Whether the two-call tests survive them unchanged is not shown; stubs on the
memory base would not show it, since what changes is `seen` and `View`, not the presence of a method.

## 5. The clash rule: a table of cases and three small functions

The owner asked for one strategy on any backend. What is true today:

- ogy's rule cannot be a function of a start version and two sides. It compares single writes pair by pair, by which event
  saw which (`events/history_merge.py:76-97`), over any number of lines, and it knows which answer holds which field on
  another entry [read]. That sank the second architect's handed-in `join`. ogy keeps its ledger (about 1,000 lines).
- a2kay has no rule; on a conflict it locks the whole vault [read]. The shelf has `yaml_merge.merge3`: two sides, key by key,
  raises at the first clash.
- Shared honestly: three functions in `entries/fields.py` (66 lines): which fields differ, whether two changes touch one
  field, carrying a change onto a version. And **a table of cases with the expected result, which both products run.**

Tried [run], one start version and two sides:

| case | ogy (`entries/fields.py`) | shelf `merge3` | plain `git merge` of a note |
|---|---|---|---|
| different fields | both stand | both stand | **conflict** (the lines touch) |
| same field, different values | ask | conflict | conflict |
| same field, same new value | **ask** | agrees | agrees |
| both append to a list | ask | conflict | not tried |
| body changed in two paragraphs | no body | no body | merges |

So the rule exists three times and they disagree in two rows. The table, with the owner's ruling per row, is the thing to
write down first. Building one function is for the day a2kay calls it, and then by growing `merge3`, not by a new module
(the shelf's rule: evolve the near fit). It needs: every open field returned instead of a raise, any number of sides, a rule
per field, the same-value switch, a body by line. And one fault designed out: `merge3` lists the keys of "ours" before
"theirs" (`three_way.py:57`) [critic, read], so two people merging the same pair from opposite sides would write the same
values in a different order. **The result must be the same bytes whichever side merges first.** Key order is one cause; `merge3` also carries the
result into "ours" with its comments and quoting. The test is to merge each way and compare bytes; how is left open. a2kay's taking-in must then call it per file and not trust Git's text merge.

| walk | over Git | over a database |
|---|---|---|
| a2kay: Alice edits paragraph 1 and sets `status: done`; Bob edits paragraph 3 and sets `status: blocked` | today: Git stops, the vault locks. With the function: body by line gives the sum, `status` is open, only this note is marked | Bob's save gets `Stale`; he reads again; the same function; he is there and is asked now |
| ogy: Alice answers a card with option a, Bob with b | two event files, both arrive; ogy's ledger sees two answers that never met; whoever took the other in is asked (`ogy resolve`) | Bob's save gets `Stale`; ogy reads again and, as built, refuses him: he sees her answer and answers again. Storing his as a challenge needs two ogy rules changed (section 10) |

Against the known ways: **diff3** is right for a body and wrong for fields (row one). **Field by field with a start
version** is his ruling. **CRDTs**: his instinct fits where it says the result must not depend on who merges first, and
ogy's events are already the simplest one, a set that only grows. It does not fit where a CRDT settles one field by itself;
he ruled that a person is asked, and a hand-edited note cannot carry a CRDT's marks.

## 6. Inside and above

Inside the files base: reading the working copy and a commit (`git_reader.py`, 350), staging in a stopped merge
(`staging.py`, 97), the journal and recovery (465), the write (`publication.py`, 203), the lock (285), the YAML spelling and
the memo. Above, in ogy: events, the ledger, settling, checks. Still reading Git around the port, about 370 lines:
`unmerged.py` (167), `leftovers.py` (60), `write/look_at_main.py` (144) and `check/src_inspection.py`, which reads code.

| new code | size |
|---|---|
| for two calls: port 60, memory base 80, memo 250 | under 400 [critic's count for two calls] |
| moved from ogy into the files base, with its tests | about 1,300 |
| each product, to use the port | about 100 |
| `sync` with `apart` | not counted by me; a2kay's own is 1,021 lines in two files, tied to its server |

## 7. Saving on one machine

- **ogy: whole or nothing, as today.** Nothing changes.
- **a2kay: open.** Today it keeps what reached the disk and says so (`core/write_scope.py:14`). His answer fits "never
  undo because the remote was away" and also "never undo, keep what landed". He is asked when a2kay joins. The port works
  under both (section 4), so nothing is built on either reading.
- Never in doubt: a save is not taken back because sharing failed. Sending is a separate step that reports what is unsent.

**Direction, measured** [run, a trial on a full copy, 25 runs]: files first and SQLite first do not differ in speed.

| | figure |
|---|---|
| storage step of a save, 1 entry / 10 entries | 1.5 to 2.4 ms / 10 to 13 ms, every design that writes files |
| the next command reads it | 105 to 159 ms, every design |
| to notice what Git changed: stat every file / read and hash every file | 2.8 ms / 26.7 ms |
| first load with no memo; a later load | 8.6 to 11.6 s; about 0.06 s |
| a branch comes back, memo keyed by content / by file | 120 ms, 0 parsed / 344 ms, 200 parsed |

What decided it was loss. With the save in a file, `git switch`, `git pull` and `git worktree remove` refused every time.
With it only in SQLite, Git saw a clean tree and went ahead every time, and a stream that outlived the command lost
acknowledged saves. So **the files hold the save before the command says done.**

**The exact rule:** once a command has said done, no entry, event or answer exists only in SQLite, and deleting every
SQLite file loses nothing. For the length of one save the base may keep, there or beside the lock as today, what it needs
to finish or take back that save.

**Could an intent record in SQLite replace the journal?** In the model it was whole at all 7 kill points and never mixed
batches in 24 rounds, in 48 lines; plain files first left half a batch at 2 of 6. Against what the real journal covers:
SQLite deleted after the kill left half a batch and no word [run]; power loss, create-only files, file modes, staging,
deletes and overlapping batches were not modelled; an older ogy would look for today's journal file and read a torn base.
The honest saving is the journal's encoding, 140 of 465 lines. Step 3 keeps the journal. The intent record becomes a step
only if a kill test on the real files base, on a real disk, with those cases, shows all old or all new.

## 8. Sharing often, while the shared place is Git

**What is measured, and what it does not say.** Here an answer reaches main about 26 minutes after it is made (median
0.44 h over all 1,069 events), and about half of that wait is before any commit, while the answer is a changed file in one
worktree [critic]. Of 415 merges on main, 142 changed the base, 90 of them nothing else, and 39 changed the base together
with code, tests, tools, skills or evals [critic]. This is one owner whose agents merge small branches fast. It says
nothing about a team of people with slow review, which is the case he describes.

**The proposal: one knowledge line that the tool owns**, a branch or a repository of its own with its own checkout, which
ogy saves to and sends from at every change, from any code branch. It is the only rival that does what his words say, and it
is how a2kay works. Committing on the checked-out code branch is not proposed: nobody reads a feature branch, so it gives
the same 26 minutes, and it meets a person's index, hooks and rebases. He is being asked; the section stands under each
answer:

| his answer | what follows |
|---|---|
| one line of its own | the four needs below, then `sync` with `apart` and a `seen` per document. Lost: decisions in the same pull request as their code, and "the base as it was at this code commit" (`gate-reads-committed-tree`) |
| as today | steps 1 to 3 and need (a). Others see an answer at the merge |
| a shared database later | the port takes it; needs (a) and (d) are owed there too |

**What the line needs first**

| need | what it is | size | useful whatever he answers |
|---|---|---|---|
| (a) an entry this ogy cannot read is held out | today one unknown field or kind gives "no trustworthy base" and nothing loads [critic, run]. Kinds and their fields are in ogy's code (`entries/model.py:120-127`, `:188`) [read], so the line cannot carry them. On a shared line or database, the first person on newer code stops everyone | 200 to 400 lines in ogy, a guess; the risk is in the history check | yes: a repository that only uses ogy meets it when one person upgrades first |
| (b) "waiting for its code" | a cited place that does not resolve is graded a hole today, and the hint tells an agent to "repair" a reference that is right on its branch [critic, run]. Worked out on each tree from the checkout; the entry keeps one fact the tool wrote at the save, the branch its code comes from. Nobody flips anything; when the place resolves the grade is gone. About 50 of 541 entries name code [run, text search] | 100 to 150 lines in ogy's check | no: only for the line |
| (c) a ruling that the tool commits and sends without the code hooks | a commit here runs `ogy check` and a secret scan and must name an eval; a push runs the whole gate [critic, read]. AGENTS.md says "Never `--no-verify`" and "Commit only on the owner's yes" | a decision, no code | no |
| (d) a `seen` per document | section 4. It gains ogy nothing until a save can name less than everything: today `save_locked` reloads and rechecks the whole base [read] | 60 in the port; ogy's part not sized | yes for a database; not needed as today |

**Need (a), worked out.** "Held out" is a new word on purpose: "set aside" already names a change a settlement dropped.
An entry is held out only if its file reads as a mapping and its address is known; otherwise the base is refused as
today. A newer format mark still refuses everything: the mark is for changes older code must not guess at.

- It is listed by name in every output, with the digest of its bytes. It is never absent: its address is taken, and a link
  to it resolves to "held out", not to "missing".
- **Which writes are refused: all of them, in the first form.** A finer rule ("only writes that touch it") needs ogy to
  name what a save relied on, and it cannot: the check reads the whole base. The reach is also wider than it looks. A
  decision held out hides which fields its answered option holds on other entries, so those entries are in doubt too. So
  step A is: the rest loads and shows, every write says "update ogy" and names the entry. For writers this is one
  enforced version, the critic's other way; for readers it is not.
- **What stops "the rest loads" today** [read]: the history check resolves every version an event cites, and 175 cited
  versions exist only as the live entry [run]. An entry held out has no fingerprint, so those events would dangle and
  refuse the base (`events/history.py:158-166`, `:336-365`). The check also reads the decision behind every answer. Step A
  must make each of these say "cannot tell" for what touches a held-out entry, and that is its real size.
- **An unreadable answer.** A history event this ogy cannot fully read must never be skipped: its card would look open
  and get a second answer. Its plain fields are still read (the entries it names, its card, what it follows); the card is
  shown as answered by an event this ogy cannot read. If even those fields cannot be read, the base is refused.

**Decisions this reopens, if he chooses the line:** `answer-publish-moment` (chose not-now; a new option, at once by
commit and push, no side ref); `unsettled-clash-blocks` (chose "nothing else changes on that branch"; on one line that
stops everyone); `look-before-answer-save`; `gate-reads-committed-tree` (chose reading tracked files only; the base would no
longer be in the code's tree); the rule that ogy never commits (found by search
in `decision/v3-history-layout`, not read through). `who-may-answer-shared-kb` stands and becomes urgent: 3 of 1,069
events carry a person's name [critic].

## 9. Steps

These four can start now, whatever he answers:

| step | what | accepted when | deletes |
|---|---|---|---|
| 1 | Read side with the memo, keyed by content (being built) | reads after checkout, stash, pull and back equal reads with the memo deleted; a damaged memo is rebuilt; a changed word inside the memo is caught, or the risk is written down | YAML parsing at call sites |
| 2 | Repair the history check; a "checked" memo only if needed | same findings on every fixture; the measured 2.8 to 5.3 s falls | repeated ledgers |
| 3 | `save` behind the port over today's journal; memory base; one suite | suite green on both; a kill at every step leaves old or new; a newer mark is refused; `read(at=)` is refused by name on the memory base | `reuse.py` (82), the second load, `stage_candidate`'s copy |
| A | Need (a): hold out what this ogy cannot read | an entry with an unknown field or kind: the rest loads and shows, it is named, every write is refused with "update ogy"; an event with an unknown field: its card shows as answered, never as open | "no trustworthy base" for this case |

**After his answer, if it is the line:** (c), then `sync` with `apart`, a `seen` per document and `Traits` as one step, then
(b). **When a2kay calls:** the case table as shared tests and the grown `merge3`; `history`, Markdown, `Move`, `get`; his
ruling on a half-done save. **On their own events:** the intent journal (its kill test); PostgreSQL (a second person who
does not use Git).

## 10. The critic's 15 tests

| test | stands |
|---|---|
| 1 two answer online | files only as built. On a database the second answer is refused and asked again. Storing it as a challenge needs `refuse_forks` in `save_locked` changed: any fork stops every write today (`check/checks.py:33`) |
| 2 two answer offline | files only |
| 3 both stand | files only as built. On a database ogy refuses a patch when the entry changed since; that must become "read again, save when no field is shared" |
| 4 undo with dependants | partly: ogy's gaps stay |
| 5 kill mid-save | ogy: passes once step 3 is built. a2kay: its own rule until he is asked |
| 6 hand edit | ogy can tell for 55 of 541 entries today [run]; for all only on a line the tool commits to. a2kay: on paper |
| 7, 8 checkout under the memo; delete the memo | pass with step 1 |
| 9 old reader | a newer mark: passes once step 3 is built. An unknown field under the same mark: fails today; with step A the base reads and no write is taken |
| 10 third product | about 100 lines; no help with clashes; a2kay not shown to fit |
| 11 old events | passes: never touched |
| 12 one suite; 14 missing power | pass once step 3 is built, for two calls |
| 13 delete travels | waits on slice 5 of `settling-a-clash.md` |
| 15 move house | ogy on paper (2,479 files spell back byte for byte [run]); a2kay's history stays in Git |

## 11. Rejected

- **A set of changes as the stored shared thing; a rule handed into the store.** Section 5.
- **Committing at each save on the checked-out branch.** Section 8: no gain, and a person's branch in the way.
- **A new clash module inside ogy now.** It has no caller; it would be a fourth copy of the rule.
- **SQLite first with a stream to files.** Section 7: no faster, and it lost saves.
- **A stored "not merged yet" flag.** No ogy runs when a pull request is merged with a button; nobody would flip it.
- **A CRDT library; a PostgreSQL base now; one engine with switches; no port at all.** 68 of 136 modules import
  `ogy.storage`, so the memo needs a seam anyway.

## 12. What would prove it wrong

1. Holding out cannot be made to load: too much of the history check needs the entry. Then sharing needs one enforced
   ogy version for readers too.
2. The two-call suite has to change when `sync`, `apart` and the wider `seen` arrive.
3. `Stale` is frequent with several agents in one worktree, before any sharing.
4. The memory base needs a call the files base lacks; or ogy needs a hook inside `save`.
5. On the line, "waiting for its code" piles up from rejected pull requests faster than anyone withdraws it.
6. a2kay cannot be put on this port, or its sync cannot hand over three versions per file.

## 13. Not checked

- Nothing in sections 4, 5 and 8 beyond step 1 is built. The sizes in section 8 are not from a reading of the code they
  would change. No rival was run as real Git traffic.
- The critic's counts and trials are taken as reported; I did not repeat them.
- a2kay was read at `origin/main`, not run; that its sync code could be shared with ogy is not shown.
- Why 14 entries rebuild from history to something other than their file. Power loss was tried by nobody.
- How many of the 39 mixed merges cite code that the same merge added; whether an unknown field in a history file
  stops the base today as one in an entry does.
