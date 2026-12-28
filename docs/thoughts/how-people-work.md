# How people work with ogy and code

The owner agreed on 2026-12-27 and 28 to four parts: knowledge stays in the same folder on the code branch
(`decision/where-knowledge-is-shared`), undecided ideas are merged into main early (`decision/where-ideas-wait`), such a change needs
only ogy's own check (`decision/ideas-merge-without-review`; not built yet), and ogy lists everything by stage, where built means the test
passed (`decision/stages-in-one-list`; not built yet). The rest is proposed.

Tried by script with three copies of one small repository: propose, answer, merge,
clash, and undo. The rest was walked through on paper. No real team has worked this way yet.

Anyone, person or agent, can ask why the product works the way it does, get the answer and the name behind it, and change it without
fear of breaking something they did not know about.

## One change, one pull request

ogy keeps decisions as files beside the code (`docs/kb`), so a change travels as one parcel: the decision with a yes and a name, the code,
and the test. For example: "Refunds within 14 days, yes from Pat", the refund check that uses 14, and a test that refuses day 15.

People talk to an agent. The agent writes all three and does the Git part.

Most changes need no decision, only code and a test. Write a decision when people could sensibly have chosen otherwise and someone will
need to know.

## The loop

1. **Say it.** "Customers wait too long, make it 14 days." The agent finds the question this belongs to, or writes a new one.
2. **Try it.** The agent builds a small first version on a branch and opens a draft pull request. It says what is proposed and who must
   say yes.
3. **Look at it.** That person sees the result and what it changes.
4. **Say yes, or change it.** The agent records the yes and the name on the same branch.
5. **Merge.** Just before, the agent takes in main and reads the decisions that came in. If one pulls against yours, the two people talk.

Two rules hold in every case: **nothing is decided without a yes with a name, and nothing goes live without that yes.** ogy asks for a name
but cannot tell who typed it, so the named person also approves the pull request.

**Long work, or others wait for the answer:** a short try, the yes, then merge the decision alone and make the task at once. Build in pieces
that stay switched off until the whole works. Until then ogy says 14 while the product does 30; ogy does not report that.

## Everything thought of is in main

Main holds more than what is built. Each thing is in one of four stages, so a new idea meets the old ones early:

| stage | in ogy | what ogy does with it today |
|---|---|---|
| idea | a question with a proposed answer | lists it as waiting; it counts for nothing |
| on hold | the answer "not now", with the reason | found by search; no list of its own |
| decided, not built | a yes, no passed test | only hints that no test is named |
| built | a yes, and its test passes | does not record that the test passed |

When someone writes a new question, ogy names the ones in main that change the same number, decided or not, even if that person has not
taken in main yet. It does not see ideas on unmerged branches, and it does not notice two ideas that clash only in meaning: the agent
reads the related questions for that. (`decision/where-ideas-wait`, `decision/stages-in-one-list`)

### What early merging leads to

| what may happen | what we do |
|---|---|
| an idea waits days for review and tests, so people stop writing ideas down | a change with only undecided questions needs ogy's own check and nothing else (`decision/ideas-merge-without-review`); not built yet, so today it takes the normal road |
| someone takes an idea for a rule | a new number stays empty until the yes. An agent may build on an idea, but nothing goes live on it |
| two people reword the same open question | today ogy stops and a file must be mended by hand; to be fixed (bead ogy-1kb49) |
| a yes given to wording that changed meanwhile | nothing to do: ogy asks again |
| old ideas pile up | the team lead goes through the waiting list every two weeks: yes, no, or not now |
| something confidential is written down | keep it out: everyone with the repository sees it, and Git remembers it |
| several code repositories need the same rule | ogy's folder gets a repository of its own; the decision is merged first, the code follows |

## Designing a new part of the system

Too big for one parcel, so it goes into main in small steps. No branch stays open for the whole design. A question may be in main before
anyone answered it: ogy lists it as waiting, and its proposed answer counts for nothing until the yes. Example: customers ask for a refund
themselves.

1. **Why and what.** The analyst's agent writes the pain and the business questions with proposed answers ("above 100 euros a person
   approves"). Own branch, merged into main the same day, undecided.
2. **How.** The architect takes in main, reads those questions, and adds the few technical ones that are costly to undo ("inside the shop,
   or a service of its own?"). Own branch, merged the same day, undecided. Small technical choices are left to whoever builds.
3. **First try.** The team lead picks the smallest piece that would prove the design. An engineer builds it on a short branch, switched
   off. The analyst shows it to the client, the architect checks the risky part, the team lead chases missing answers (`ogy check` lists
   them). The product owner and the architect say yes to what is theirs on that branch; it is merged with the code. An answer others wait
   for is merged by itself, at once.
4. **Build.** The team lead splits the rest into tasks with a name and a date. Each piece is its own short branch, merged switched off.
   The last one switches it on, once every question it rests on has its yes. A gap found on the way is a new question.

Write the steps of the new part inside a question, as what its answer would add. Written as an entry of their own they count at once.
If the design is dropped, answer the questions with a no and its reason.

Where each thing goes, when code and `docs/kb` share one repository (several code repositories are not worked out yet):

| what | where |
|---|---|
| the pain | `docs/kb/entries/pain/` |
| rules, steps and costly technical choices, as questions | `docs/kb/entries/decision/` |
| each yes | `docs/kb/entries/history/` |
| code and tests | the code folders |
| who does what, by when | the task tracker, outside the repository |

Merging undecided questions from two people into main, and the answers later, was tried by script; the first try and the build were not.

## Who says yes

Say yes to what is yours; for anything else, ask the person whose it is. Not sure? Ask the name on the present answer. Going away? Name
someone who says yes for you, in their own name. An agent says yes only where a person allowed it.

| person | mostly does |
|---|---|
| business analyst | brings in what they heard, and gets it confirmed |
| product owner | says yes to business rules |
| architect | says yes to technical choices that are costly to undo or touch others |
| engineer | says yes to their own technical choices; tries out changes to anyone's rule |
| tester | asks when nothing says what should happen |
| team lead | keeps the waiting questions moving and gives the work a name and a date |

These are habits of the team; ogy knows names, not roles.

## When things go differently

| case | what to do |
|---|---|
| not confirmed yet ("finance must check") | leave it as a draft and send them the question in plain words. Their reply is the yes, in their name |
| nobody can say yes now | the try waits on its branch; take other work |
| the code is wrong, the rule is right | repair the code and add the test that would have caught it |
| the rule is wrong | the loop, with a new answer to the same question. If others build on the old one, tell them and merge the new answer the same day |
| a gap found just before release | ask whose it is. No answer in time: leave that piece out, or release it only if it is no worse than today. Make a task |
| urgent, at night | the person on call fixes it and says yes in their own name, and tells the person whose rule it is, who looks the next day |
| two people answered differently | ogy shows both with names. They talk, one records the choice |
| undo all of it | revert the pull request: the decision and the code go back together |
| undo part, or keep the reason | a new answer with its reason, and the matching code, in a new pull request |
| a no | record it with its reason |

## What ogy has to fix or learn

1. A clash cannot be settled when one side also added the option it chose (bead ogy-8ap13). Until then: cancel the merge, start again from
   main, add the option again and ask for one yes.
2. An answer cannot be proposed on a settled question (`decision/propose-against-an-answer`), and a second question about the same number
   cannot be answered (bead ogy-sa08m). Until then the pull request text says what is proposed.
3. "Let's try it" is stored like a firm yes (`decision/yes-for-now`).
4. No list by stage: on hold, decided but not built, built. Nor of what was fixed at night and waits for a look.
5. Reading and answering needs Git or an agent; there is no page in the browser.
