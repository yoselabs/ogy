# E15's key gate, explained (2026-12-11)

A plain read of why E15 is waiting and what option (a) changes. The full record is in
`evals/E15-chain/README.md`, "Key gate, part 1".

## What E15 tests

A self-storage business (units, rent, late fees, an overlock on a unit when rent is unpaid) gets six changes, one
after another. Codex builds each change. The question: does a later change break a decision made earlier? Arm C builds
with an ogy knowledge base; the other arms build without one.

To score a build you need an **answer key**: the list of what the correct product does.

## Who is who

| Thing | What it is | Is it ogy? |
|---|---|---|
| The scenario | The storage business written in plain words: what the builders read | No |
| The pretend owner | A script holding fixed answers; a builder who asks a question gets one | No |
| The answer key | What a correct build does; used only to score, never shown to builders | No |
| Arm C's knowledge base | The storage business written in ogy: what arm C builds from | **Yes, the thing under test** |

The key gate checks the **answer key**, not ogy. It asks whether our scoring is fair before we spend the builds.

## What went wrong

Every fact in the key is filed in one of two piles:
- **Written down:** the scenario says it, so a builder should get it right from reading alone.
- **Ask the owner:** the scenario leaves it open; a good builder notices the gap and asks.

Opus wrote key 1. Codex wrote key 2 blind, to check it. On 23 "written down" facts they agreed on 8. They never gave
different values. On 15 facts, Codex said "the scenario does not say this".

Example: the scenario says an unpaid unit is overlocked **on day 7**. Key 1 says "at local midnight on day 7" and files
that as written down. Codex says the time of day is not written: midnight or 9am is the owner's call. Codex is right.

About 10 of the 15 are like that: the exact moment of the invoice, reminder, fee and overlock; how the rent-raise cap
rounds; that front-desk staff cannot raise rent; that the cap applies per invoice; that "thirty days behind" means 30
days after the due date. On about 4, key 1 is right, because the scenario's words do fix them (for example, Denver and
Phoenix fix the time zones).

## Option (a), and what it touches

Move those ~10 facts from "written down" to "ask the owner", and give the pretend owner an answer for each. Then compare
the keys again with a fresh matcher.

| What | Effect |
|---|---|
| ogy, the tool | **None.** No code, kind, check or rule changes. |
| ogy's own knowledge base (docs/kb) | **None.** |
| Arm C's storage knowledge base | **None.** |
| The answer key and the pretend owner | ~10 rows move pile; the pretend owner gains ~10 answers. |
| Claude's usage | **None.** Codex does the edit and the re-check. |
| You | Nothing to do, unless you choose (b). |
| E15 | Unblocked if the re-check passes. |

## Is this "a decision that was never made, and we fill the gap"?

Yes, but in the test's pretend business, not in ogy. "What time does the overlock happen?" is a decision the pretend
owner never made. Key 1 quietly filled it with a guess; option (a) makes it an owner question.

That is also exactly what E15 measures. A builder without ogy meets the same gap and guesses, as key 1 did. A builder
with ogy should find the decision recorded, or see that it is open and ask. Getting the key's piles right is what lets
E15 tell those two apart. With the piles wrong, every arm is marked wrong for not knowing what nobody wrote, and the
difference ogy makes disappears into noise.

One lesson for the ogy rework: even a careful writer (Opus) files its own guesses as facts. That is the fault ogy's
holes and decisions exist to catch, so it is worth noting as evidence for that part of ogy, not against it.

## Options

- **(a) Move the ~10 facts to "ask the owner", then re-check.** Cheap and runs on Codex. Fixing the key after seeing the
  miss is allowed only because it is written down openly, here and in README.md. Recommended.
- **(b) You read the storage key (about 25 minutes)** and say which pile each fact belongs in. The strongest evidence; it
  costs your time.
- **(c) Start E15 anyway, with the reason written down.** Fastest; the weakest evidence.

Part 2 of the gate (which changes put which earlier decisions at risk) already passed, 4 of 4.
