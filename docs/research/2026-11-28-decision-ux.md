# Making decisions easier for the owner: evidence and three designs

2026-11-28. Research only; nothing built. Marks: **[E]** evidence (cited), **[I]** my inference.
Source quality: most search results were abstracts and secondary pages; I say where I did not read the paper.

## 0. What the owner asked

From docs/thoughts/owner-inputs.md, "answers to the check-in": decisions are "really complex to make"; he wants to see in
which product and which area a decision sits; he wonders about "a Tinder or something"; and about showing similar decisions
"not really merge, but side to side or in the same area"; and "apply a lot of science".

## 1. What the science says

### 1.1 Many options: choice overload is real only sometimes
- **[E]** The 2010 meta-analysis (50 experiments, 63 conditions) found a mean effect of about zero, with large variance between
  studies. [Scheibehenne et al.](https://www.econbiz.de/Record/can-there-ever-be-too-many-options-a-meta-analytic-review-of-choice-overload-scheibehenne-benjamin/10008756224)
- **[E]** A later review names four moderators: set complexity, task difficulty, preference uncertainty, decision goal;
  a reanalysis found effects reversing at low moderator levels. Both disputed
  ([overview](https://pmc.ncbi.nlm.nih.gov/articles/PMC11111947/); I did not read Chernev 2015 or McShane 2018 in full).
- **[I]** Our decisions have 2 to 4 options, which is small. Our difficulty is not the option count. It is complexity (many
  consequences) and uncertainty (the owner is asked about things he has no settled preference on). Those are exactly the
  moderators that matter, so "fewer options" is not the lever; "less to hold in the head per option" is.

### 1.2 Seeing options together changes the judgment
- **[E]** People rate the same options differently side by side (joint) than one at a time (separate); an attribute that is
  hard to judge alone gets judged against its peer when they sit together (the "evaluability" account).
  [Hsee et al. 1999](https://www.cmu.edu/dietrich/sds/docs/loewenstein/PrefRevJoint.pdf)
- **[I]** Inside one decision, options must always be shown together, in the same fields, in the same order, so each is
  judged against the others. Showing similar decisions together (the owner's idea) applies the same effect across
  decisions: he sees his own answers to Q1 and Q2 in the same frame and keeps them consistent. Risk: joint view can pull
  answers toward each other when they should differ. So show them side by side, answer them one by one.
- **[E]** Comparison work on category learning: interleaving highlights differences between items, blocking highlights what
  they share; which is better depends on how alike the items are
  ([Carvalho and Goldstone 2013](https://link.springer.com/article/10.3758/s13421-013-0371-0)).
  **[I]** This is learning research, not review research. Treat as a weak hint: group by topic when decisions are alike,
  interleave when they are about different things so each is judged fresh.

### 1.3 Defaults and the AI proposal
- **[E]** Defaults move choices (pooled d = 0.68 over 58 studies), more when seen as the designer's endorsement or the status quo.
  [Jachimowicz et al. 2019](https://collaborate.princeton.edu/en/publications/when-and-why-defaults-influence-decisions-a-meta-analysis-of-defa/)
 .
- **[E]** People over-rely on AI suggestions; a "cognitive forcing function" (make the person think before the suggestion is
  shown, or rule out an alternative) reduced over-reliance more than adding explanations, but people liked it least and it
  helped most those who like to think. [Buçinca et al. 2021](https://arxiv.org/abs/2102.09692)
- **[I]** Our "recommended" option plus a one-click "yes all" is a strong default and can rubber-stamp. The owner is the only
  one who may decide, so the proposal should be visible but second: question and options first, proposal after, or behind
  one click for decisions marked high-stakes. Keep a fast path for low-stakes ones. This is a trade: speed against anchoring.

### 1.4 How much to show at once
- **[E]** Working memory holds about 4 chunks (some say 5 to 7; disputed).
  [Cowan 2001](https://pubmed.ncbi.nlm.nih.gov/11515286/)
- **[E]** Split-attention: when the facts needed together sit apart (text here, diagram there), extra load and worse
  learning; integrating them helps. Effect is larger for complex material; one 2024 study failed to find it.
  [overview with Ginns 2006 and Zhang 2024](https://repository.tudelft.nl/record/uuid:0634ab69-cf74-4498-8f59-b6a53e785618)
- **[E]** Progressive disclosure: defer rare detail to a second screen; hiding only works if users can still find it; base
  what is deferred on observed behaviour. [IxDF summary of Nielsen](https://ixdf.org/encyclopedia/progressive_disclosure.html)
  (I could not fetch the NN/g article itself).
- **[I]** Per card: at most four things in the first view: question, options (each as one line), the proposal, area. Reach
  lists, field diffs and context go one click down. Each option's "what becomes true" sits inside the option, not in a
  separate panel (split-attention).

### 1.5 Consequence preview
- **[E]** People mispredict how they will feel after events (impact bias, focalism); they predict better when shown how
  someone else reacted to the same event.
  [Wilson and Gilbert 2005](https://sites.lifesci.ucla.edu/psych-sanlab/wp-content/uploads/sites/31/2016/03/Wilson-Gilbert-2005-CDPsychSci.pdf),
  [Gilbert et al. 2009 summary](https://pmc.ncbi.nlm.nih.gov/articles/PMC2666705). Later work says the bias may be weaker than
  first reported. I found no direct test of "preview of outcome" as a decision aid.
- **[I]** Owner asked for visual examples of what a decision changes (ChangeSketch exists). The research supports showing
  concrete outcomes over abstract text, but our own evidence is a hunch. Cheap to try, measurable (see 4).
  The nearest "surrogate" in our data: the owner's own earlier answers to similar decisions.

### 1.6 Swipe/Tinder flow
- **[E]** I found no study showing swipe cards improve decision quality. Closest: a binary-labelling study found keyboard
  fastest and a speed-accuracy trade-off by input method ([abstract](https://informahealthcare.com/doi/abs/10.1080/10447318.2022.2128943));
  swipe is used as a measuring tool for how people decide ([swipe-timing study, authors unverified](https://www.arxiv.org/pdf/1602.04506)). Neither tests our case.
- **[I]** Swipe suits many cheap, reversible yes/no calls. Our decisions are multi-option, not cheap, and an answer is
  recorded with a paraphrase. Take what helps (one item at a time, a keyboard path, undo) and drop the swipe gesture.

### 1.7 Fatigue, batching, switching
- **[E]** "Judges decide worse before lunch" (Danziger 2011) is disputed: critics cite confounds and ordering
  ([Weinshall-Margel and Shapard letter](https://pmc.ncbi.nlm.nih.gov/articles/PMC3198355);
  [simulation rebuttal](https://dlab.sauder.ubc.ca/sjdm/journal/16/16823/jdm16823.html)). **[I]** Do not build on it. Still
  allow stopping any time, with no penalty and no state lost.
- **[E]** Switching tasks costs time and the cost grows with task complexity; preparation reduces but does not remove it
  ([Rubinstein, Meyer, Evans 2001](https://typeset.io/pdf/executive-control-of-cognitive-processes-in-task-switching-1k82y0gpz8.pdf),
  [Monsell 2003](https://pubmed.ncbi.nlm.nih.gov/12639695/)). **[I]** Batch by topic so the owner loads a topic once.
- **[E]** Code review: one vendor study (SmartBear/Cisco, 2,500 reviews) says defect finding drops past 200 to 400 lines and
  past 60 to 90 minutes; vendor-reported, per-hour rates were stable
  ([summary](https://smartbear.com/learn/code-review/best-practices-for-peer-code-review/)). Review latency about 24 h at several
  large firms ([Rigby and Bird via secondary source](https://research.google/pubs/modern-code-review-a-case-study-at-google/);
  I did not read the original). **[I]** Cap a session at a batch (say 5 to 7 decisions) and show "n of m".

### 1.8 ADR and review tooling
- **[E]** ADRs: title, status (proposed, accepted, superseded), context, decision, consequences
  ([Fowler](https://www.martinfowler.com/bliki/ArchitectureDecisionRecord.html), [MADR](https://adr.github.io/madr)).
  **[I]** Our decision already is this, plus recorded options and a paraphrase. Tools I know (GitHub PR review, inbox triage)
  are queue plus detail plus keyboard shortcuts; I did not find studies on them, so treat as convention, not evidence.

## 2. What data we actually have (checked)

Per decision (kind `decision`): `question`, `context` (why it comes up), `options` (each with `sets`: the entries it makes
true), `proposal` (`chose`, `why`, `heard`), `answers[]` (`chose`, `said`, `where`, `note`), plus area and layer from the
address (`product/inspection/decision/...`). The owner card (`ui/src/features/waiting/ownerCard.ts`) already adds, per
option: what it makes true, field diffs before/after, and reach (entries touched, up to 50).
Counts today (`just ogy status`): ~290 answered, 9 open: product/inspection 4, software/cli 2, software/viewing 3; Q7 is
"asked again". The test fixture (tool-library) has only 5 decisions, so similarity can be tried on the real KB, not the fixture.

Real similarity seen: the first four open ones (every-band-shows-names, hover-lights-click-dims, quick-look-one-band-deeper,
two-layouts-hats-and-lenses) share one source ("Board rendering research, 2026-11-28 (D8), (D9)") and one area. One owner
mood answers several.

## 3. Detecting "similar decisions" from fields we have

Score each pair; show a group when score passes a threshold. No new fields needed.

| signal | how | strength |
|---|---|---|
| same area | address segment 2 | weak alone (area has up to 30+ decisions) |
| shared entries set | intersect `sets` targets across options | strong: the two decisions edit the same thing |
| shared reach | intersect the reach lists (already computed) | medium: touch the same neighbourhood |
| shared terms | glossary words found in `question` plus option labels (glossary is already loaded by `ogy glossary`) | medium; cheap, noisy for common words, weight rare words more |
| same source note | same tag in `context` (e.g. "D8") | strong when present; only if the AI wrote it consistently |
| same stage and layer | product vs software | filter, not a score |
| asked-again link | Q7 case | exact |

[I] Start with: score = 3 x shared sets + 2 x same source tag + 1 x shared rare terms + 0.5 x same area. Show why they were
grouped ("both set `board/band`; both mention 'zoom'") so the owner can reject the grouping. Never merge: each stays its
own record and own answer (matches his "not merge"). Test it on the 9 open ones and on the 290 answered ones: does the
grouping recover decisions he answered in the same session?

## 4. Three designs

All keep the rules of AGENTS.md: ogy stores no quotes, the answer is a short `said` paraphrase shown back to the owner, no
answer for the owner. Every view shows the product/area as a coloured chip, as he asked.

### Design A: one card at a time (the "deck"; Tinder without the swipe)

```
 inspection * product          2 of 9          [<] [>]  [Later]
+----------------------------------------------------------+
| Every band shows every title?                            |
|                                                          |
|  ( ) A  Every band shows every title; Names band = title |
|         makes true: card.title always shown   [more v]   |
|  ( ) B  A far band may drop titles                       |
|         makes true: far band hides title      [more v]   |
|                                                          |
|  [ show AI proposal ]    (hidden until clicked)          |
|  Say it in your words: [______________________________]  |
|                              [Answer]  [Not now]         |
+----------------------------------------------------------+
 next: hover-lights-click-dims (inspection)
```
Keyboard: 1 to 4 pick, Enter answer, J/K move, U undo, S skip. Proposal behind a click (anti-anchoring, 1.3).
- Pros: lowest load per screen (1.4); easy keyboard path; "n of m" and undo.
- Cons: no cross-decision view; owner cannot compare Q1 to Q2.
- Cost: low. The card exists (OwnerCardView), needs a stepper, a keyboard map and a "reveal proposal" toggle. About 3 to 5 days.

### Design B: topic groups, answered one by one, with the group in view

```
 Board rendering (4 decisions, inspection, product)   1 answered
+---------------------------+--------------------------------------+
| LIST (grouped)            | DETAIL (the selected one)            |
| v Board rendering  [4]    |  Q2 hover-lights-click-dims          |
|   * Q1 names     answered |  A hover lights, click dims   [more] |
|   > Q2 hover     open     |  B both dim                          |
|   * Q3 quick look open    |  C nothing on hover                  |
|   * Q4 layouts   open     |  Related: Q1 (you said: names always|
| v CLI substrate   [2]     |  shown), Q3 shares 'quick look'      |
|   * Q5 ...                |  Say it: [______]       [Answer]     |
+---------------------------+--------------------------------------+
```
Groups come from section 3. The side shows "you said (paraphrased)" for related answered decisions: a surrogate (1.5)
and a consistency check (1.2). Collapsing a group hides it.
- Pros: loads one topic once (1.7); sees neighbours without merging; matches his words.
- Cons: more on screen; wrong groupings add noise; he may rubber-stamp a group.
- Cost: medium. Similarity scorer (pure function in `ui/src/engine`), a group list, related-answers panel. About 1.5 to 2 weeks.

### Design C: side-by-side compare table for a group

```
 Compare 3 similar decisions (board, inspection)            [Answer all as recommended]
+-------------+------------------+------------------+------------------+
|             | Q1 names         | Q2 hover/click   | Q3 quick look    |
| question    | every band shows | hover only lights| one band deeper? |
| option 1    | A  every title   | A  lights        | A  deeper        |
| option 2    | B  may drop      | B  both dim      | B  same band     |
| sets        | card.title       | card.hover       | quick-look.band  |
| proposal    | A                | A                | A                |
| your answer | [ A  B ]         | [ A  B  C ]      | [ A  B ]         |
+-------------+------------------+------------------+------------------+
```
- Pros: strongest joint evaluation (1.2); shows contradictions at once; fastest for true siblings.
- Cons: breaks down when options are not alike (rows do not align; 1.2 alignable differences are my guess, I did not find
  the source); wide; "Answer all" is the strongest default push (1.3); one `said` per decision needed by AGENTS.md.
- Cost: highest. Needs option alignment (hard with free text). 3 weeks or more, and weak on phone widths.

### Recommendation

Build A first, grow into B, keep C as a later option for true siblings only.
Why: A gives the big win (one thing at a time, proposal second, keyboard, undo) cheaply and is safe to ship
now; B adds the "similar, not merged" idea as a side list rather than a table, so misgrouping costs little; C needs
option alignment we do not have and gives the strongest push toward bulk "yes all". **[I]** all of it: no study tested our
exact case.

Make it measurable before trusting it: log per answer (kept local, no content): time from card open to answer, whether
the owner changed from the proposal, answers later reopened or re-asked ("asked again" count). Compare A vs the current
page for a week. This tells us more than the literature, which is mixed (1.1, 1.3, 1.5, 1.6).

## 5. Open questions for the owner

1. Should the AI proposal be hidden until you ask for it, or always shown next to the options?
2. Do you want a "yes all" shortcut in the review, or is it too easy to click through?
3. Is one decision at a time with next and back fine, or do you want a list of all open ones in view too?
4. What is a "topic" for you: same area, same source note, or the same entries touched?
5. Should a group be chosen by the AI and shown with a reason, or should you drag decisions into groups yourself?
6. When a similar decision was already answered, do you want to see your earlier answer next to the open one?
7. How many decisions in one sitting before you want a stop (5, 10, no limit)?
8. Which decisions may be answered fast (low stakes) and which must show full consequences?
9. Is a swipe gesture on a phone worth anything, or are keyboard and buttons enough?
10. Do you read decisions on a phone, a laptop or both?
11. Should the view show product and area as a coloured chip, as a breadcrumb, or as a column of groups?
12. May we log how long each answer took, locally, to test the design?
13. Is a visual example of what changes required on every decision, or only on some kinds?
14. Should "Not now" put the decision back in the queue tomorrow, or only when you ask?
15. Do you want to see the proposal's "because" text before or after your own say line?
