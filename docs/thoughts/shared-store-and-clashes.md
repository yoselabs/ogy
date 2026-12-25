# Clashing decisions, and what ogy and A2K share

State: notes from a brainstorm with the owner on 2026-12-25. Nothing here is decided. A thought becomes binding only as an
answered decision in `docs/kb/`. Paraphrases, not quotes.

## 1. The owner's thoughts

| # | thought | where it stands |
|---|---|---|
| T1 | What we are building may really be a database, and our conflicts are structured-data conflicts | Half right: see section 3, Dolt |
| T2 | A chain of decisions looks like a blockchain, which may make the system single-threaded | The chain is per entry, so only writes to the same entry meet |
| T3 | Analysts, product owners and engineers will each decide, and their decisions will collide | Not modelled: ogy knows only `owner` and `agent` |
| T4 | Finding a clash of meaning should be deterministic; making it visible is the ontology's duty | Agreed; works only for what is a field or a link |
| T5 | The same question asked twice is already a clash | Card drafted: where the duplicate check looks |
| T6 | Show the two decisions side by side, settle on one answer, remove the duplicate | Design only |
| T7 | Duplicates will always appear, so removing them is continuing work | Design only |
| T8 | A Git repository may not be enough; perhaps an always-online server | Open. Hosted Git already picks one winner of two pushes |
| T9 | Locks alone are not the answer; we need a well-thought model of concurrent work | This document |
| T10 | Learn from content systems: Confluence, Asana, Linear | Partly checked: Confluence, Figma, CODEOWNERS read; the rest from snippets |
| T11 | Neither side knowing of the other is the harm, not two people having it open | Agreed: drafts are harmless, answers clash |
| T12 | Perhaps a clash must stop you: go and talk to Bob | Card drafted: two answers that never saw each other |
| T13 | Synchronise almost at once on a decision and settle in place | Works online only. Card drafted: when an answer is published |
| T14 | Deciding offline is rare; staging or allowing it are both acceptable | Fable: allow it as an ordinary local commit |
| T15 | Tools find the clash deterministically; the person settles it | Agreed |
| T16 | The harder part is the impact of a decision, and reverting it properly (refund limit, then automatic refunds, then back) | Card drafted. Only structured effects are tracked, and only one hop is shown |
| T17 | ogy may be doing too many things in one repository; perhaps several engines | Open: section 4 |
| T18 | ogy and A2K have a lot in common; the similarities confirm it | Open: section 4 |
| T19 | Perhaps extract a storage engine from both into a common library, and build conflict resolution as a component on top | Open: section 4 |
| T20 | Reuse the abstraction A2K uses for storage and locking | Open: section 4. A2K's strategy is itself a design, not built |
| T21 | Work with Fable a lot, on testing too | Standing instruction |
| T22 | Not merging code: the two projects started from different points, but they come to need the same things from Git | Section 4, shared needs from Git |
| T23 | We may assume we own the repository to a degree; it is the same kind of system with a different configuration | Holds for syncing, see section 4 |
| T24 | Which copy is the truth may not matter: the first decision published is in force, and whoever writes on top of it challenges it | Leading model in the sync design; not recorded as an answer |
| T25 | The hardest part is that an overridden decision is respected in every entry that rested on it. Test: change one decision forward and back several times; is its impact found, and undone? Exact undo is ideal, not required | Tested on today's ogy, section 6 |
| T26 | When a decision changes, everything resting on it should be challenged; show and ask rather than undo. In a graph, unlike a tree, the depth is unclear | Answered: `revert-reach`, step by step, going further only where an answer changes |
| T27 | Removing or rewriting because of a decision is fine. What was removed must be recoverable, perhaps by commit or pull request, then decided with an AI; A2K may need the same | Answered: `answer-change-returns-removed`, show the kept copy. ogy keeps the full text and reason of a removal, but not where it happened, and cannot show it |
| T28 | Only the main branch matters for now: each time we decide, check whether main changed and ask to fetch it | Answered: `look-before-answer-save`, main only |
| T29 | Anyone may answer; later a RACI matrix (who is responsible, accountable, consulted, informed) bound to key roles | Answered: `who-may-answer-shared-kb`, anyone |
| T30 | Show the likely impact at a high level the moment a decision is made, then go one by one, sometimes in batches, the way the grilling skill asks: each round holds every question that can be asked now | Answered: `revert-reach`, ask in steps |
| T31 | In a clash, see everything the other answer held, because parts of it may be useful; decide on each change | Answered: `resolve-discarded-line-touches-other-entry` |
| T32 | Whoever merges second sees both answers and sorts it out in their branch; then it is reviewed | Answered: `answers-that-never-met` |
| T33 | When a question changes, check again that its answer stands; the same when duplicates are merged | Answered: `resolve-discard-only-answer` |
| T34 | An unsettled clash must be fixed before moving on, but perhaps only what depends on it should be blocked. Postponing a decision is itself a decision | Answered: `unsettled-clash-blocks`, strict for now; blocking only what depends on it may come later |
| T35 | A postponed decision names a date or time; at worst it is asked again after a couple of days, and may be postponed again | Answered: `postponed-comes-back` |
| T36 | Two different decisions that change one entry do not clash, but if the meaning may change, whoever merges second should confirm that everything still stands | Answered: `writer-retains-live-after-images` |

## 2. What was measured

- Real concurrent forks that reached main: none found. At least 6 fork-shaped incidents were ogy bugs. ogy's own detector was
  not run on each merge, so this is not a proof of zero.
- Text conflicts in `docs/kb`: 4 of 52 merges, all in the old file layout.
- Duplicate decisions: about 5 groups, made one after another by sessions that did not search first.
- One field set by two decisions: none found.
- The knowledge base had one human owner through all of this, so the counts say little about several people.

## 3. What was already assessed

- Dolt: not as storage. It merges edits to different fields, but it does not know that an answer may never be picked for a
  person, and the knowledge base would stop being readable in a pull request.
- A2K's conflict strategy: the version check and the merge by field fit ogy. Newest-wins does not fit answers.
- Several people deciding: identity first, visibility second, sync and a server last.

## 4. What to split, and why

Two Fable reviews read the code of both projects without seeing each other: one designed the split, one tried to break it.
Both were asked about storage only. Nothing was run except ogy's own read commands.

### Storage: share the parts, not an engine (both reviews agree)

| point | ogy | A2K |
|---|---|---|
| A failed save | rolls everything back | keeps what reached disk and commits it |
| History | event files that say who answered what | the Git commits themselves; ADR 0040 rejects a separate log |
| Who commits | nobody: ogy has no commit, fetch, merge or push | the server, after every write |
| The repository | a folder inside someone else's repository | the whole repository belongs to the server |
| A clash | stops writes to the base's forked entry; the owner picks | locks the whole vault, reads included |

- Shared already, through the shelf: Git access, safe file writes, hashing, the exclusive process lock.
- Ready to share now, small: the file lock. Each project wrote its own beside `process-lock`. ogy needs many readers at once;
  A2K needs waiting and one thread at a time. A2K's note that `process-lock` never waits is out of date: it has a timeout.
- Settling a clash stays in each project, because it needs to know what a record means.

Where the reviews differ:

- A2K's sync loop (fetch, merge, push). The designer would promote it once ogy publishes by itself; the skeptic says it
  assumes it owns the repository, and ogy does not. Open until the owner rules when an answer is published.
- ogy's all-or-nothing save. The skeptic sees A2K's delete and move as a possible second user; that changes ADR 0040 rule 1.

### Meaning: similar words, different engines (one review, against the coordinator's lead)

The lead was that both projects share an ontology engine: kinds, fields, links and rules. A paper test did not support it.

- ogy's kinds in A2K's format: area, pain and actor fit, parameter nearly. Term, decision and flow do not, and they are the
  reason ogy exists. A2K's format has no named maps, no links to a part of an entry, and no option that changes other entries.
- A2K's kinds in ogy's table lose their text body, dates, status rules and links to people.
- ogy's 58 check rules: about 24 are plain field rules, 18 are graph rules, 16 are ogy's own (grouping is within 3 or so).
- A decision means different things. In ogy it is the question, before the choice. In A2K it is the choice, after it was made.

| way | verdict |
|---|---|
| Leave the engines apart, share the words for asking a person | recommended by the review |
| A shared library of kinds and rules | weeks of work; A2K needs none of what ogy would add |
| ogy as a pack on A2K | no: ogy must run as a command in any repository, without a server |
| A2K uses ogy for its decisions | no: A2K's decisions link to people and conversations in its vault |

It would be wrong if A2K came to need nested items with their own rules, or if ogy entries routinely had to link to people and
conversations. Neither was counted.

### The shape this gives

| part | home |
|---|---|
| File lock, safe writes, Git access | shelf; the lock grows, the rest exists |
| Claims at the shared remote ("someone is on this") | shelf, only when a project needs it across machines |
| Finding and settling clashes of decisions, who may answer, revert | ogy |
| Vault, jobs, sync, attachments | A2K |
| One set of words: question, option, answer, said, by, replaces | both, as a convention |

### Shared needs from Git (the owner's correction)

The reviews asked whether code could be merged. The owner's point is different: both projects come to expect the same from Git,
as the place where separate copies meet.

| need | ogy | A2K |
|---|---|---|
| Send my change out soon after I make it | not built; card `answer-publish-moment` | built: pushes about 30 s after a commit |
| Learn what others changed | not built; card `duplicate-check-reach` | built: fetch and merge |
| Two send at once, one wins, the other is told | not built | built: a rejected push leads to a merge |
| Say "I am on this one" across machines | an idea | designed in its strategy, not built |
| A clash touches one record, not everything | partly: a fork is on one entry, but some merges stop the whole base from loading (section 6) | parked in ADR 0040: today the vault locks |
| Work offline, meet later | built, by being local only | built: queues, warns after 24 h |

What stays different is what happens after a clash is found: ogy asks the person who decides; A2K may settle some by rule.

### Same system, different configuration (T23)

Holds for the syncing part. A2K already has a mode for it: `storage: repo`, a vault that is a folder in a project's repository
(ADR 0046). In that mode it leaves history to Git.

Tried on 2026-12-25 in throwaway clones with plain files, not with ogy itself: only the knowledge folder was sent, to a Git ref
of its own, while both people had unpushed commits and unsaved code beside it.

| case | result |
|---|---|
| Two people change different decisions | the second is refused, merges, sends. The first version of this trial hid a fault: sending the whole folder later erases the other person's change |
| Two people change the same decision | the second is refused; exactly that one file is named |
| Their branch, commits and unsaved code, and the shared main branch | unchanged |
| Two send at the same moment, 20 times | exactly one winner each time |

Not tried: a hosted Git service, a real network, ogy's own event files (these merge without a text conflict, so ogy's fork check
must run on the merged result), and bringing the ref back together with the pull request.

| setting | ogy | A2K vault |
|---|---|---|
| What is synced | one folder | the whole repository |
| Where it is sent | a ref of its own | the branch |
| When | on an answer | after every write |
| Who settles a clash | the person who decides | by rule or a person |

What is not a setting: how a failed save is handled, and what a record means. Both sit outside the syncing part.

Open: the pull request stays the place where code and decisions are reviewed together, so the ref must not become a second truth.

### A gap found in A2K

The strategy's first step, a switch that lets a machine run no jobs, was not found in A2K's code. The record of paid attempts is
kept per machine, so two machines can each pay for the same job (inferred from the code, not reproduced).

## 5. Waiting on the owner

`ogy review` lists the open cards; this file does not repeat them.

## 6. What the tests showed (2026-12-25)

Three tests on throwaway bases: syncing with real ogy files, changing one decision back and forth, and an attack on the sync design.
Reports and scripts were kept outside the repository.

### Changing one decision back and forth (T25)

| question | result |
|---|---|
| Is the decision's own change undone? | Yes, exactly, over 9 changes, when its options set plain fields |
| An option that withdraws an entry | cannot be changed back; ogy refuses, because a retired id is never reused |
| An option that creates an entry or adds a state | changes back once, then never forward again |
| Decisions that name the changed entry | reopened, and closed again on the way back |
| Decisions that cite the decision as their reason | stayed in force and nobody was told; repaired since, the citing decision comes back as work |
| Answers given under a permission the decision granted | stay in force, nobody is told |
| Decisions that mention it only in prose | not found, except by a word search |
| `ogy check` after a change | called a card settled that `ogy review` shows reopened; repaired since |

### Two people, one base

- A clean Git merge proves nothing. Two different decisions that set different fields of one entry can merge
  into a base that does not load. Keeping a copy of every version makes it load, but leaves a needless fork (prototype).
- If one person answered a decision twice before the other's answer was merged, ogy reported no fork at all and showed the decision
  settled twice. Repaired since; the repaired check finds no such case in `docs/kb`.
- A reported fork can be stuck: when the dropped answer also changed something else, ogy refuses to keep either side.
- Redoing the later answer on top of the earlier one was refused whenever something had changed underneath it.

### Where this leads

1. Repaired on 2026-12-25: the missed fork, and the reason rule that was decided but never built.
2. Before an answer is saved, look at main and say who already answered. No new place in Git is needed.
3. The shared sync piece waits until a second person answers, or one person answers from two machines. The reviewer found ways the
   design loses or publishes the wrong thing without a word; the simpler candidate is knowledge on its own ordinary branch.
