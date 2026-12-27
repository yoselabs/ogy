# How people work with ogy and code

Proposed to the owner on 2026-12-27; not agreed yet. Tried by script with three copies of one small repository: propose, answer, merge,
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

## Designing a new part of the system

Too big for one parcel, so the design is a draft pull request of its own, holding questions with proposed answers. Example: customers ask
for a refund themselves.

1. **Why.** The analyst tells the agent the pain and the rules they heard. No answers are needed yet.
2. **Shape.** On the same draft the analyst adds the steps and the business rules ("above 100 euros a person approves"), and the architect
   adds the parts and the few choices that are costly to undo ("inside the shop, or a service of its own?"). Small technical choices are
   left to whoever builds. The team lead picks the smallest piece that would prove the design.
3. **First try.** An engineer builds that piece on the draft. The analyst shows it to the client, the architect checks the risky part, and
   the team lead chases the answers still missing: `ogy check` lists them. The product owner says yes to the business rules, the architect
   to the technical ones. Then the draft is merged; a question nobody has to answer yet may stay open as a proposal.
4. **Build.** The team lead splits the rest into tasks with a name and a date, in the tracker. Each piece is one pull request, switched off
   until the whole works. A gap found on the way is a new question to the analyst or the architect.

Where each thing goes, when code and `docs/kb` share one repository (several code repositories are not worked out yet):

| what | where |
|---|---|
| the pain | design branch, `docs/kb/entries/pain/` |
| the steps | design branch, `docs/kb/entries/flow/` |
| business rules and costly technical choices | design branch, `docs/kb/entries/decision/` |
| the parts | design branch, `docs/kb/entries/area/` |
| the first small piece, switched off | design branch, in the code folders |
| each yes | design branch, `docs/kb/entries/history/` |
| what the client says about the try | a changed or new question on the design branch |
| which piece is first, who does what, by when | the task tracker, outside the repository |
| every later piece: code, test, and a decision if a gap turned up | its own short branch from main |

Two people adding questions to one draft, the owner reading it from main, and the list of missing answers were tried by script.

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
4. Nothing lists what is decided but not built, or what was fixed at night and waits for a look.
5. Reading and answering needs Git or an agent; there is no page in the browser.
