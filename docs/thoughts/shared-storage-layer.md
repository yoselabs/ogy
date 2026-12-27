# The storage layer: one port, and what sits behind it

2026-12-27. Design only; nothing here is built except where a step says so. Two architects and a critic designed and attacked
this apart and came to the same shape; the coordinator settled the rest on the side of less code. Their papers are not in the
repository. Marks: **[run]** measured on this repository's `docs/kb`; **[read]** read in code; **[paper]** argued, not run.

## 1. The picture

There is a **shared place** and a **working database**.

- The shared place is where people's work meets. Today it is the Git repository: text files, one per entry and one per
  history event. What is sent to others is exactly these files.
- The working database is where a command works fast. Today that is a local SQLite file outside the base. It holds what was
  read from the files, under the hash of each file's bytes. It may be deleted at any time; nothing exists only there.
- A product (ogy now, a2kay later) sees neither. It sees one **port** with two calls: read the base, and save a set of changes
  against what was read.

```
        ogy: entries, events, clashes, settling, checks          a2kay (later): notes, graph, search
                         |                                                |
                         +------------- the port: read, save -------------+
                                             |
        files base (now)                                        database base (later, not built)
        text files in Git  +  local SQLite beside them          one shared PostgreSQL
        shared late, at a merge                                 shared at once, at a save
```

With Git the shared place and the working database are two places, and data flows one way: files first, SQLite follows.
With a shared PostgreSQL they are one place. That is the whole difference between the two set-ups at this level, and it is
why PostgreSQL would replace SQLite and Git together, as the owner said.

## 2. What each set-up gives and lacks

| | Git + text files + local SQLite | one shared PostgreSQL |
|---|---|---|
| when others see a change | after commit, push and merge | at the save |
| when two changes meet | at a merge, later | at the second save, at once |
| branches: a base that differs per code branch | yes, free | no; it would have to be built inside the database |
| offline work | yes, free | no; a local copy with a sync is the first column again |
| old states (`--rev HEAD`, a gate reading one commit) | yes, any commit | none, unless built |
| review before it counts | the pull request, beside the code | none, unless built |
| sign-in, rights, backup | the Git host and every clone | must be run by someone |
| a person reads the stored form | yes | no |
| whole batch or nothing | built: ogy's journal, 465 lines [read] | free |
| fast reads | needs the SQLite beside it | free |

Branches are in use: since the one-file-per-entry layout, 111 of 190 merged branches changed the base and 23 changed base and
code together (the adviser's count). ogy entries name code and tests of the checkout they sit in (`check/src_inspection.py`),
so one shared "now" cannot serve them. The right-hand column is therefore a different way of working, not a faster disk.
The port lets a product run on either; it does not make them behave the same, and section 9 says where they differ.

## 3. The port

```python
Plain = None | bool | int | float | str | list["Plain"] | dict[str, "Plain"]

@dataclass(frozen=True)
class Document:   fields: Mapping[str, Plain]; body: str | None = None
@dataclass(frozen=True)
class Unreadable: reason: str; data: bytes          # the stored form did not decode; a files base only
@dataclass(frozen=True)
class Stored:     digest: str; content: Document | Unreadable     # digest: hash of the stored content
@dataclass(frozen=True)
class Put:        name: str; document: Document
@dataclass(frozen=True)
class Delete:     name: str
@dataclass(frozen=True)
class View:       id: str; documents: Mapping[str, Stored]        # same id, same content

class Stale(Exception): ...                         # the base is not the view you read; nothing was saved

class Base(Protocol):
    def read(self, at: str | None = None) -> View: ...
        # the base now, or at a named old state; a base with no such state refuses by name, never answers "now"
    def save(self, changes: Sequence[Put | Delete], *, seen: str) -> View: ...
        # all of it or none of it, and only if the base still is the view `seen`; else Stale
```

Two calls, eight names. Rules that belong to it:

- `View.id` is the hash of every name and digest. It is the one storage version. It is not an eighth way to refuse a stale
  write: it replaces the byte comparison in `storage/reuse.py`, and ogy's fingerprint of an entry's meaning stays above the
  port, because that is what a person is shown and hands back (`--seen`).
- No lock is held between `read` and `save`. The product reads, prepares, saves; on `Stale` it reads again. The files base
  takes its lock inside `save` only.
- The base checks its own spelling: what it wrote must read back as the same document, or the save is refused. [run] All
  2,479 YAML files of the base decode and encode to the same bytes.
- Settings given where a base is built, not in the port: names that may only be created (`history/`), and the format mark.
  A base with a newer mark is refused before any read or write.

## 4. What is inside, and what is above

| inside the files base | lines today [read] |
|---|---|
| reading the working copy and reading a commit (`storage/git_reader.py`) | 350 |
| staging what a save wrote while a merge is stopped (`write/staging.py`) | 97 |
| the undo journal and its recovery (`publication_journal.py`, `publication_recovery.py`) | 465 |
| the write itself (`write/publication.py`, most of it) | 203 |
| the lock (`storage/storage_lock.py`) | 285 |
| the YAML spelling (through shelf's `any-yaml`) and the SQLite memo | new, about 250 |

`git_reader.py` and `staging.py` import nothing of ogy's meaning, which is why they can go inside.

Above the port, in ogy, as it is: events, what follows what, clashes by field, settling, the checks. Events and kept versions
are ordinary documents under create-only names; no base learns what an event means.

**What still reaches Git around the port** [read]. Two calls do not carry these, and ogy keeps them, with their Git reads:

- `storage/unmerged.py` (167) and `storage/leftovers.py` (60): reading an entry Git left unmerged needs to know which
  operation stopped and which side removed or created the file. `Unreadable.data` carries the conflict text, not that.
- `write/look_at_main.py` (144): before an answer is saved it reads the files of the remote main. It could become
  `read(at=<remote main>)`; finding that name is still a Git question.
- `check/src_inspection.py`: reads the code of the checkout, which is not the base at all.

So ogy on a files base still knows it is in Git in three modules, about 370 lines. On a base without Git they have nothing
to do. This is a leak, stated, not hidden.

Why events stay above [run]: of 1,069 events 833 name nothing they follow, 656 change no record, and they use 20 field names.
For 469 of 541 entries the present version has no kept copy besides the entry file, and ogy's own rebuild, with the entry file
taken away, returns the present entry for 41. The
shared thing cannot be "a set of changes" today, and the events cannot be reshaped, since history is create-only.

## 5. What each product writes

By the critic's count, the stricter of the three:

| | lines |
|---|---|
| port: the eight names and two calls | about 60, new |
| memory base, for tests | about 80, new |
| memo | about 250, new |
| files base | about 1,300 to 1,400, moved from ogy with its tests, not rewritten |
| net new code | under 500 |

- **ogy writes**: where the base is built (create-only names, the mark `ogy-v3`); the mapping between an entry and a
  `Document`; the read-again loop on `Stale`. About 100 lines. It keeps everything in section 4's "above", and the
  370 lines that still reach Git.
- **a2kay writes** (later): the same 100 lines and a Markdown spelling. Its 16-method `EntityStore` is not shown to shrink to
  this port; attachments, overlays and its watcher are not covered. That is unproven until a2kay is put on it.
- A third product with no clash settling writes its kinds, its rules and the 100 lines. One that must settle two people's
  changes gets no help until that code is taken out of ogy (section 8).

## 6. Which way a save goes

While work meets in Git: **the files are written first, and SQLite follows by content.** With a shared database the database
is written and there are no files to follow.

Why not SQLite first and a stream out to files, while Git is the shared place:

| | files first | SQLite first |
|---|---|---|
| Git changes files with no command running (checkout, pull, merge, stash, an editor) | a changed file has new bytes and is read again | the way in from files is still needed, so there are two directions and a repair for when they disagree |
| a crash between the two writes | the file is there, the copy is old and its hash shows it | SQLite holds a decision Git lacks; a commit goes out without it |
| an old commit | read its files | no database exists for it |
| many worktrees (139 today) | one memo serves all, keyed by content | one database per worktree, or branches bleed |

Measured, all on this base (2,478 files, 14.6 MB):

| | figure |
|---|---|
| hash every file, to know what changed | 0.02 to 0.05 s warm; 0.67 s the first time [run, three readers] |
| read every parsed document back from SQLite | 0.06 to 0.15 s [run, two readers] |
| parse every YAML file, the cost the memo removes | about 11 s [told by the coordinator's trial] |
| `show` plain, then with the memo | 24 to 29 s, then 7 to 8 s [run, two readers] |
| `check` plain, then with the memo | 26.5 s, then 12.6 s [run, the second architect]; 19.6 to 22.4 s with the memo in my runs |
| the history check inside what remains | 2.8 to 5.3 s [run] |

So following by content costs a few hundredths of a second per command. The speed of the write itself was not measured in
either direction; the trial `save-direction.md` had not appeared when this was written. If its figures say otherwise, this
section is the one to reopen.

## 7. Steps

| step | what | accepted when | deletes |
|---|---|---|---|
| 1 | **Read side with the memo.** Being built on `lane/document-store`. Every read of a base file goes through one store; parsed values are kept in SQLite outside the base under the hash of the bytes | after checkout, stash, pull and switching back, each read equals a read with the memo deleted; a deleted, damaged or older memo is rebuilt with no loss; `show` near 7 s | direct YAML parsing at the call sites in `storage/` |
| 2 | **Repair the history check.** Profile first. Known repeats [run]: 15,406 fingerprints for 3,201 events; 228 calls of `head`, each building a new ledger. A memo of "this exact view was checked by this code" only if repair is not enough, keyed by `View.id` and a hash of ogy's source, never stored for a base with errors | same findings on every fixture base; the measured 2.8 to 5.3 s falls, the target set after the profile | the repeated work; no file |
| 3 | **`save` behind the port, over today's journal, moved with its tests.** `git_reader.py` and `staging.py` move inside. A memory base, and one suite run against both. Paths leave `Snapshot` | the suite is green on both bases; a save killed at every step leaves all old or all new; a newer format mark is refused; `read(at=)` on the memory base is refused by name; Git is imported only by the files base and the three modules named in section 4 | `storage/reuse.py` (82); the second full load under the lock (`write/writer.py`, `save_locked`); the temporary copy of `stage_candidate` |

Step 3 changes one behaviour: today ogy loads once to look and again under the lock to save. After it, ogy loads once, and
again only when `Stale` says something moved.

## 8. Later, each on its event

| what | the event that brings it |
|---|---|
| a `seen` per document | the first base where many people write at once; one view id for a whole base would then refuse too much |
| `Move`, `get`, the Markdown spelling | a2kay is put on the port |
| `Traits` | the first base that differs, and a product that asks |
| sending and fetching | the owner decides that ogy publishes by itself |
| shared lineage (what followed what, as shared code) | a second product must show two people's changes side by side |
| dropping the journal | every entry has a history, and a save writes one note: today a `put` writes one event per changed entry (`write/mutations.py:109-151`), so several files must land together. Judged by a kill test, not by argument |
| PostgreSQL base | a second person who does not use Git, and the answer to "what do they connect to". If the answer is a running service, the port and the database sit inside the service, and no person's ogy opens the database |
| a shelf package | a2kay calls it |

Owed by the owner before a2kay or a database is put on the port: may an a2kay save undo what it wrote when it fails halfway;
may a person still edit a2kay notes by hand; should a2kay show two people's changes for a person to settle; on a shared
database, is it right that a second answer is refused and asked again.

## 9. The critic's 15 tests

| test | stands | why |
|---|---|---|
| 1 two answer online | on paper | Git: look at main first, as today. Database: `Stale`, ogy reads again, its receipt check refuses. The second answer is asked again, not stored as a challenge |
| 2 two answer offline | files only | a shared database alone has no offline. No design passes this |
| 3 both stand | files only | with Git both stand. On a database ogy's rule "refused when the entry changed since" must become "read again, save when no field is shared". Not designed |
| 4 undo with dependants | partly | storage keeps every version; ogy's known gaps stay (an option that withdraws an entry) |
| 5 kill mid-save | passes once step 3 is built | today's journal, moved. A model of it killed at each of 10 steps never left a mixture [run] |
| 6 hand edit | partly | ogy can compare a file with what its history adds up to for 55 of 541 entries today [run]. Waits on a history for every entry |
| 7 checkout under the memo | passes with step 1 | content key |
| 8 delete the memo | passes with step 1 | nothing lives only there |
| 9 old reader | passes once step 3 is built | format mark refused before read or write |
| 10 third product | on the count | about 100 lines; no help with clashes; a2kay's 16 methods not shown to shrink; ogy itself keeps 370 lines that read Git |
| 11 old events | passes | never touched |
| 12 one suite | passes once step 3 is built | memory base, about 80 lines |
| 13 delete travels | waits | a removal against an edit made apart is slice 5 of `settling-a-clash.md`; the port itself carries no removals |
| 14 missing power | passes once step 3 is built | `read(at=)` refused by name |
| 15 move house | on paper for ogy, fails for a2kay | read all, save all; same bytes rests on the 2,479-file run. a2kay's history is Git's and does not move |

Seven pass or pass once a named step is built. Two are on paper, two work with files only, two are partly met, one waits, and
one fails for a2kay.

## 10. Rejected

- **A set of changes as the shared thing, under the port** (the second architect's design). ogy's events do not fit one shape, its own rebuild returns 41 of 541 entries without their files, its clash rule reads other entries, and a2kay refuses a change log
  (ADR 0040). Its author withdrew it. The idea stays as the name for what ogy holds above the port.
- **SQLite first, files as an export.** Section 6.
- **A lock held from read to save** (my `writing()`). ogy's check takes seconds; on a shared base every writer would wait
  behind every other. `seen=view.id` gives the same safety with no lock held.
- **`preview`, `confirm`, `after`, a second port for sending** (my design). Each had one use that moved inside the base or
  into the caller's next line.
- **A PostgreSQL base designed now.** Sign-in and who sees drafts shape it more than SQL does, and neither is known.
- **One engine with switches for both products.** ogy and a2kay hold opposite rules on a failed save and on history.
- **No port; rewrite when a database comes.** 68 of 136 modules import `ogy.storage` and `Snapshot` carries paths; the memo
  cannot go in cleanly without a seam.

## 11. What would prove it wrong

1. The memory base needs a call the files base lacks, or the reverse.
2. A check on a prepared view misses something only the written files show, so ogy needs a hook inside `save`.
3. `Stale` fires often with several agents in one worktree, and the read-again loop costs more than the lock did.
4. After repair and a memo the history check still dominates. Then the cost is in ogy's rules, not in storage.
5. The base grows a hundredfold and hashing every file per command reaches seconds (about 4 s by the measured rate).
6. a2kay cannot be put on two calls without its 16 methods coming through, or the three Git-reading modules of section 4
   grow instead of shrinking.
7. `save-direction.md` shows files first is slower or less safe than measured here.

## 12. Not checked

- Nothing in sections 3, 5 and 7 (steps 2 and 3) is built or run. Line counts are estimates.
- No SQL was run. No a2kay code was run; a2kay and the shelf were read at `origin/main` only.
- Write speed in either direction; power loss during a save (the kill test was on a model, not the real journal).
- Why 14 entries rebuild from history to something other than their file, and why 395 entries that events name have no chain.
- Whether `decision/every-entry-keeps-history` is answered: the entry file was read, not its answer event.
- The adviser's branch counts and the 11 s parse figure are taken as told.
