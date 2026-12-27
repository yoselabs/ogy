# How people work with ogy

Proposed to the owner on 2026-12-27; not agreed yet. Written from three studies and a simulated team, attacked in three rounds, then
checked against ogy itself and against how people decide. No real team has worked this way yet.

Anyone, person or agent, can ask why the product works the way it does, get the answer and the name behind it in a minute, and change it
without fear of breaking something they did not know about.

## The loop

People settle things by talking, and often know what they want only after they see it. So there is no fixed order, only a loop:

**say it, the agent writes it as a proposal, build a small first try, look at it, then say yes or change it.** A test then proves it.

Two points are fixed: nothing is decided without a yes with a name on it, and nothing goes live without that yes. ogy enforces the first.
It cannot see what is live, so the second is a habit of the team.

When something was settled in a call or at a whiteboard, one person tells the agent. The agent writes it down, and that person checks it.

## Where things are

| place | its job | example |
|---|---|---|
| notes (a2kay) | what we heard and learned | "The client said refunds take too long", with who and when |
| decisions (ogy) | what we decided, and why | "Refunds within 14 days" |
| code and tests | what is built | the refund check, naming the decision it follows |
| task tracker | who does what, by when | "Eli builds the 14 days this week", linking the decision |

Each fact has one home; the other places link to it.

## Four rules

1. **Anyone may propose. Only a yes makes it a decision.** It counts at once in the copy where it was given, and for everyone else
   once that copy is merged. Decided is not yet built: until the code is live, the product still does the old thing.
2. **Say yes to what is yours. For anything else, ask the person whose it is.** Not sure? Ask the name on the present decision. Every yes
   carries a name. An agent says yes only where a person allowed it, and that person can see the list.
3. **Build before the yes if you like. Nothing goes live before it.** Live means it reaches users, money or anyone outside the team.
4. **When something is wrong, ask what is wrong.** The code does not do what was decided: repair the code. The decision itself is wrong:
   propose a better one; the present one stays in force until the new yes.

**What to write down:** a choice that people could sensibly have made otherwise, and that someone will need to know. All else stays in the
code. The code review asks two things: does the code do what was decided, and is a choice like that missing?

## Each role

| role | with ogy |
|---|---|
| business analyst | turns what they heard into a question with a proposed answer, sees what it would change, and gets the yes. Works through an agent, which does the Git part |
| product owner | answers a short list of business questions, seeing what each answer changes; names a stand-in when away |
| architect | sets the few principles that others decide by, and answers the technical questions that are costly to undo |
| engineer | reads the decisions behind a task, builds, names them in the code; says yes to their own technical choices; proposes when a business rule is wrong |
| tester | tests against the decisions, and asks when they do not say what should happen; a gap that users would notice needs a yes before release |
| team lead | sees what waits for a yes, and which decisions have no test yet, and gives the work a name and a date in the tracker |

An agent does the work of any of these, under the same rules. With nobody awake it proposes, builds on, and leaves going live to a person.

## How work goes

- **New feature.** Analyst, engineer and tester shape a first small piece together. The product owner says yes, and the task is made at the
  same moment. Learn from that piece, then decide the next.
- **Bug.** Rule 4.
- **Technical decision.** The engineer who makes it says yes. If it is costly to undo or touches other teams, it is the architect's. If that
  only shows later, ask then; the first yes stands until the answer.
- **Someone else's business rule.** An engineer proposes it and may build it. It goes live after the yes of the person whose rule it is, or
  of their stand-in.
- **Idea.** A note, until someone wants an answer. Then it is a question. A no is kept with its reason.
- **Change of direction.** Change the pain, principle or decision behind it; ogy lists what rests on it directly, and those are
  looked at again.
- **A changed answer.** Whoever changes it tells the person building it, until ogy does that by itself.
- **Urgent problem.** The one exception to rule 2: the person on call fixes it and says yes in their own name, in the same change. The
  person whose rule it is looks at it the next day.
- **Two people disagree.** They talk, and one of them records the outcome and why. If they cannot agree, the person whose it is decides.
  If neither knew of the other, ogy shows both answers to whoever merges second.

## Approval and early warning

Approval works today: nothing counts without a yes. Early warning works only against what is already merged. ogy does not yet look at work
that is still open elsewhere, so a decision that others wait for is best merged by itself, before its code.

## What ogy does not do today

- It knows an owner, an agent and a name. The roles above are people's habits, not something ogy checks, and it cannot tell an agent
  that claims to be the owner from the owner.
- It has no list of what is decided but not built. It only hints that a decision names no test.
- It checks that a decision's links to code and tests exist. It does not read the decision names written in the code.
- It has no "yes for now": a trial is stored like a firm yes (`decision/yes-for-now`).

## What has to be built

| when | what |
|---|---|
| now | nothing has to move: decisions stay beside the code in `docs/kb` |
| when a second person joins, or two open pieces of work first touch one decision | open proposals are visible to everyone before the merge; a different proposal can stand beside a decision in force (today it goes in as another option of the same question); whoever works on a decision is told once when it changes |
| when people join who use neither Git nor an agent | a page in the browser for reading and answering |

Start with the next change; write an old rule down only when you touch it. Dates, estimates, accepting a release and legal signatures stay
where they are today.
