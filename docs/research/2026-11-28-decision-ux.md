# Making decisions easier for the owner: evidence and three designs

2026-11-28, second pass (full texts). Research only; nothing built, nothing committed.
Marks on claims: **[E]** says what a source I read says; **[I]** is my inference, not evidence.
Marks on sources: **[full]** full text read; **[2nd]** read a secondary text that summarises it (named);
**[page]** a web page read through a fetch tool, quoted; **[abs]** abstract only. Local copies of the PDFs and text
extracts are in the session scratchpad `papers/` and `txt/` (not in the repo).

## 0. What the owner asked

From docs/thoughts/owner-inputs.md, "answers to the check-in": decisions are "really complex to make"; he wants to see
which product and area a decision is in; he wonders about "a Tinder or something"; and about showing similar decisions
"not really merge, but side to side or in the same area"; and "science from interpretation".

## 1. What the science says

### 1.1 Many options: choice overload is contested
- **[E]** The 2010 meta-analysis (63 conditions, 50 experiments, N=5,036) found a mean effect of about zero, large variance,
  and no sufficient conditions. Scheibehenne, Greifeneder, Todd 2010. **[abs]** only: the unibas and unige PDFs are
  closed (see section 6). Read about via [Zhang and Xu 2021, MIS Quarterly, 28 pages] **[2nd]**.
- **[E]** Zhang and Xu: Chernev et al. 2015 and McShane and Böckenholt 2018 found the effect and four moderators (decision
  goal, preference uncertainty, task difficulty, set complexity); Scheibehenne 2010 and Simonsohn 2014 found weak support.
  They argue the clash comes from moderators that shift the turning point of an inverted-U curve. Chernev 2015 and McShane
  2018 themselves: **[2nd]** via Zhang and Xu and the [2024 Frontiers review](https://pmc.ncbi.nlm.nih.gov/articles/PMC11111947/)
  **[full]** (Misuraca et al. 2024), which lists the same four.
- **[I]** Our decisions have 2 to 4 options. The size is small; the hard parts are task difficulty and preference
  uncertainty (the owner meets a question he has no settled view on). So reduce what must be held per option, do not just
  cut options.

### 1.2 Seeing options together changes the judgment
- **[E]** Hsee, Loewenstein, Blount, Bazerman 1999 **[full]**: people judge and even reverse preferences between joint
  evaluation (options shown together) and separate evaluation (one at a time). Evaluability hypothesis: attributes that are
  hard to judge alone weigh more in joint mode than easy ones.
  [PDF](https://www.cmu.edu/dietrich/sds/docs/loewenstein/PrefRevJoint.pdf)
- **[E]** Medin, Goldstone, Markman 1995 **[full]**: when possible, items are compared on specific shared dimensions; abstract
  overall value only when needed; alignable differences (different values on a shared dimension) versus nonalignable ones
  (a feature only one has). [PDF](https://groups.psych.northwestern.edu/medin/documents/MedinGoldstoneMarkman1995PsychBull_000.pdf).
  Markman and Gentner 1993 **[full]** (similarity task, not choice).
  Markman and Medin 1995 ("Similarity and alignment in choice") itself: **not obtained** (section 6).
- **[I]** Show every option of one decision in the same fields in the same order, so differences are alignable. Showing
  two similar decisions together applies the same effect across decisions and can keep answers consistent; the joint view
  can also bend answers that should differ, so show side by side but answer one by one.
- **[E]** Carvalho and Goldstone 2015 **[full]** review of interleaved vs blocked study: no single factor explains the
  results; effects depend on category type and retention interval. **[I]** This is learning research, not review of decisions.
  I drop my earlier "group when alike, interleave when different" rule; it is not supported.

### 1.3 Defaults and the AI proposal
- **[E]** Jachimowicz et al. 2019 **[full]**: 58 studies, pooled n=73,675, d=0.68 (CI 0.53 to 0.83), large variation; defaults
  work more when read as endorsement (what the designer thinks you should do) or as the status quo; weaker in
  environmental domains. [Paper](https://doi.org/10.1017/bpp.2018.43). I earlier said "ease of decision had no effect";
  that is not in this paper, dropped.
- **[E]** Buçinca, Malaya, Gajos 2021 **[full]**: three "cognitive forcing" designs (decide first then see the AI; see the AI
  only on request; a 30-second wait) cut over-reliance on wrong AI advice more than plain explanations. People rated the
  designs that worked best the lowest, and the benefit was larger for people high in Need for Cognition. Not eliminated.
  [arXiv](https://arxiv.org/abs/2102.09692). Study task: judging images with an AI; not expert review of requirements.
- **[I]** Our "recommended" mark plus "yes all" is a strong default. Show question and options first and the proposal on
  request (the "on request" form), or after the owner picks (the "decide first" form), at least on high-stakes decisions.
  Cost: slower, and the owner may like it less. Fast path for low-stakes ones.

### 1.4 How much to show at once
- **[E]** Cowan 2001 **[full]**: about four chunks on average; Miller's 7 plus or minus 2 is challenged, with opposing views
  listed in the paper. [PDF](https://memory.psych.missouri.edu/assets/doc/articles/2001/cowan-bbs-2001.pdf)
- **[E]** Split attention: Zhang, de Koning, Paas 2024 **[full]** (n=146) found no effect of integrated vs split format
  or size; their intro **[2nd]** says Ginns 2006 and Schroeder and Cenkci 2018 meta-analyses confirmed the effect and
  several recent studies failed to replicate it. Chandler and Sweller 1991 and Ginns 2006 themselves: not obtained.
  [Zhang 2024](https://repository.tudelft.nl/record/uuid:0634ab69-cf74-4498-8f59-b6a53e785618)
- **[E]** Nielsen, "Progressive Disclosure", 2006 **[page]**: show a few important options first, defer rare ones; "improves
  3 of usability's 5 components"; "you must get the right split"; more than 2 levels "typically have low usability"; label
  the way to the next level. It is a guideline with an anecdote (a hotel booking test), no stated numbers.
  [NN/g](https://www.nngroup.com/articles/progressive-disclosure/)
- **[I]** First view: question, options as one line each with "what it makes true" inside the option, area chip. Everything
  else one click down, one level only (reach, diffs, context). Source quality is guideline-level, not experiment-level.

### 1.5 Consequence preview, and others' outcomes
- **[E]** Wilson and Gilbert 2005 **[full]**: people overestimate how strongly and how long they will feel (impact bias);
  focalism is one cause. [PDF](https://sites.lifesci.ucla.edu/psych-sanlab/wp-content/uploads/sites/31/2016/03/Wilson-Gilbert-2005-CDPsychSci.pdf)
- **[E]** Gilbert et al. 2009 **[full]** (Science, 2 experiments, speed dating and peer evaluation): people predict their own
  reaction better from how a neighbour reacted ("surrogation") than from a description of the event, and do not believe
  this. [DASH copy](https://dash.harvard.edu/server/api/core/bitstreams/7312037c-63f2-6bd4-e053-0100007fdf3b/content)
- **[I]** These are about feelings, not requirement choices. By analogy the owner's own earlier answers to similar decisions
  are the "neighbour". It is a hypothesis; I found no test of outcome preview as a decision aid for experts.
- **[E]** Cochrane review of patient decision aids (Stacey et al. 2017, 105 studies, N=31,043) **[2nd]** read the abstract
  and main results in the PMC page: aids raised knowledge, risk accuracy and value-choice match and cut decisional
  conflict versus usual care. [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC6478132/). **[I]** Patients, health choices;
  transfer to a product owner is a guess.

### 1.6 Swipe / Tinder flow
- **[E]** I found no study that tests swipe cards for decision quality. I earlier cited "Kramer et al." for swipe timing;
  that link (arXiv 1602.04506) is actually Krishna et al. 2016 **[full]**, "Embracing Error to Enable Rapid
  Crowdsourcing": very fast yes/no streams where errors are accepted and fixed by aggregating many workers. It is not about
  swipe and not about one expert. The 2022 binary-labelling input study (keyboard fastest, speed-accuracy trade-off)
  is **[abs]** only. [Krishna](https://arxiv.org/pdf/1602.04506)
- **[I]** Rapid binary judging relies on aggregation; we have one owner and recorded answers. Keep the useful parts (one
  item at a time, keys, undo), drop the swipe gesture.

### 1.7 Fatigue, batching, switching, repeated prompts
- **[E]** Danziger et al. 2011 **[full]**: 1,112 parole rulings; favourable rulings fell from about 65% to near zero inside
  a session and reset after a break. [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC3084045/) The critique, Weinshall-Margel
  and Shapard 2011 **[full]** (short letter): case order is not random; the board finishes one prison before a break and
  unrepresented prisoners (about a third of cases) go last and are granted less. [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC3198355/)
  Shroff and Vamvourellis 2022 **[full]**: release rates fall modestly before lunch and dinner, no change after a meal, no
  evidence otherwise within sessions. [JDM](https://dlab.sauder.ubc.ca/sjdm/journal/22/220228a/jdm220228a.html) (read as `par.nsf.gov/servlets/purl/10392253`). **[I]** Do not build on a fatigue claim.
  Let the owner stop any time with nothing lost.
- **[E]** Rubinstein, Meyer, Evans 2001 **[full]** (a copy hosted on leaddev.com, provenance unverified): switching time cost
  grew with rule complexity and fell when a cue said which task came next. Monsell 2003: **[abs]** only (cost reduced, not
  removed, by preparation). **[I]** Group by topic and show a "next: topic" cue (we show this in Design A).
- **[E]** Ancker et al. 2017 **[full]**, 112 clinicians, EHR alerts: acceptance fell about 30% per extra reminder per
  encounter and with more repeated alerts; no effect of workload alone; no desensitisation over time for new reminders.
  [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC5387195/). **[I]** Many near-identical cards in a row may be waved through;
  keep batches short and show what differs. Clinical alerts, not decisions of this kind.
- **[E]** Code review. Sadowski et al. 2018 **[full]**: 9 million reviews at Google; median latency under 4 h (Rigby and Bird
  report 15 to 20 h elsewhere); median change 24 lines; most changes small. [PDF](https://research.google/pubs/modern-code-review-a-case-study-at-google/)
  Rigby and Bird 2013 **[full]** (course-site copy, provenance unconfirmed, [link](https://users.ece.utexas.edu/~miryung/teaching/EE379K-Spring2014/Papers/Paper%204.pdf)):
  review characteristics (interval, number of reviewers) converged across Google, Microsoft and AMD projects, and review spread knowledge of files by 66% to 150%; Sadowski cites it for time-to-approval and change size. Bacchelli and Bird 2013: not obtained.
  SmartBear/Cisco **[page]**: "no more than 200 to 400 lines at a time", "60 minutes" sessions; the page gives no method,
  sample or dates and is by a tool vendor, so treat as opinion. [page](https://smartbear.com/learn/code-review/best-practices-for-peer-code-review/)
  **[I]** One decision per card is the analogue of a small change. A cap of about 5 to 7 per sitting is my guess; nothing
  here tests it.

### 1.8 ADR and review tooling
- **[E]** Nygard/Fowler form (title, status, context, decision, consequences) and MADR **[page]**: [Fowler](https://www.martinfowler.com/bliki/ArchitectureDecisionRecord.html),
  [MADR](https://adr.github.io/madr). These are formats, not studies.
- **[E]** Ahmeti, Linder, Groner, Wohlrab 2024 **[full]** (ECSA, one company, 7 interviews, 3 months): ADRs helped culture,
  knowledge transfer and prioritisation; cooperation between teams improved; where the records are stored strongly
  affects usefulness. [PDF](https://rebekkaa.github.io/files/2024_ECSA.pdf). Gebreweld et al. 2023 survey
  (arXiv 2309.11572) **[full]**, read only for ADR mentions, no findings used.
- **[I]** Our decision already is an ADR with recorded options and paraphrased answers. I found no study of ADR or PR review
  UIs (inbox triage, GitHub review) that tests decision quality; those are conventions.

## 2. What data we have (checked in the KB and fixture)

Per decision: `question`, `context` (why it comes up), options (each with `sets`: entries it makes true), `proposal`
(`chose`, `why`, `heard`), `answers[]` (`chose`, `said`, `where`, `note`); area and layer come from the address. The owner card
(`ui/src/features/waiting/ownerCard.ts`) already gives per option: what it makes true, field diffs, reach (up to 50).
`just ogy status`: 9 open (product/inspection 4, software/cli 2, software/viewing 3; Q7 asked again), about 290 answered.
The fixture has only 5 decisions, so a similarity scorer must be tried on the real KB.
Seen: the 4 open inspection ones share one source note ("Board rendering research, D8, D9") and one area.

## 3. Detecting "similar decisions"

| signal | how | strength |
|---|---|---|
| shared entries set | intersect `sets` targets over options | strong: they edit the same thing |
| same source tag | same note in `context` (e.g. "D8") | strong when the AI wrote it consistently |
| shared reach | intersect reach lists (already computed) | medium |
| shared rare terms | glossary words in `question` and option labels | medium, noisy for common words |
| same area | address segment | weak alone (up to 30+ per area) |
| asked-again | Q7 case | exact |

[I] Score = 3 x shared sets + 2 x same tag + 1 x shared rare terms + 0.5 x same area. Show why they were grouped. Never
merge: each keeps its own record and answer. Check it on the 290 answered ones: does it recover decisions he answered
in one sitting?

## 4. Three designs

Every view shows product and area as a chip. Rules of AGENTS.md hold: no quotes stored, a `said` paraphrase shown back,
nothing answered for the owner.

### Design A: one card at a time (the deck, without the swipe)
```
 inspection * product          2 of 9          [<] [>]  [Later]   next: hover (inspection)
+----------------------------------------------------------+
| Every band shows every title?                            |
|  ( ) A  Every band shows every title                     |
|         makes true: card.title always shown   [more v]   |
|  ( ) B  A far band may drop titles                       |
|         makes true: far band hides title      [more v]   |
|  [ show AI proposal ]   (hidden until clicked)           |
|  Say it in your words: [______________________]          |
|                               [Answer]  [Not now]        |
+----------------------------------------------------------+
```
Keys: 1..4 pick, Enter answer, J/K move, U undo. Same fields for every option (1.2); proposal on request (1.3); one
disclosure level (1.4); "next" cue (1.7).
Cost: low, about 3 to 5 days: stepper, key map, proposal toggle on the existing OwnerCardView. No cross-decision view.

### Design B: topic groups, answered one by one
```
 Board rendering (4, inspection, product)   1 answered
+---------------------------+--------------------------------------+
| v Board rendering  [4]    |  Q2 hover-lights-click-dims          |
|   * Q1 names     answered |  A hover lights, click dims   [more] |
|   > Q2 hover     open     |  B both dim                          |
|   * Q3 quick look open    |  Related: Q1 (you said, paraphrased: |
| v CLI substrate   [2]     |   names always shown)                |
|   * Q5 ...                |  Say it: [______]       [Answer]     |
+---------------------------+--------------------------------------+
```
Groups from section 3. The side panel shows earlier answers on related decisions (1.5 hypothesis, 1.2 consistency).
Cost: medium, about 1.5 to 2 weeks: pure scorer in `ui/src/engine`, group list, related-answers panel.
Risk: wrong groups add noise; a group invites rubber-stamping (1.7 Ancker).

### Design C: side-by-side table for a group
```
 Compare 3 similar decisions                        [Answer all as recommended]
+-------------+------------------+------------------+------------------+
|             | Q1 names         | Q2 hover/click   | Q3 quick look    |
| option 1    | A  every title   | A  lights        | A  deeper        |
| option 2    | B  may drop      | B  both dim      | B  same band     |
| sets        | card.title       | card.hover       | quick-look.band  |
| your answer | [ A  B ]         | [ A  B  C ]      | [ A  B ]         |
+-------------+------------------+------------------+------------------+
```
Strong for joint evaluation when options share dimensions (1.2), weak when they do not (rows do not align; free-text
labels). Needs option alignment; "answer all" is the strongest default push (1.3). Still one `said` per decision.
Cost: high, 3 weeks or more; poor on phone widths.

### Recommendation (unchanged by the new evidence)
Build A, then B; keep C for true siblings. Why: the best-supported moves are small ones (same fields per option, proposal not
first, one disclosure level, a "next" cue); the grouping idea has only indirect support (1.2, 1.5), so make it a side list
whose cost of a wrong group is low. C needs alignment we lack. **[I]** The evidence is mostly from other settings
(consumers, patients, images, alerts); nothing tests our exact case.
Measure before trusting it: log locally per answer the time from open to answer, whether it differs from the proposal,
and whether it is later reopened or asked again; compare A against today's page for a week.

## 5. Open questions for the owner (not answered here)

1. Should the AI proposal be hidden until you ask, or shown next to the options?
2. Do you want a "yes all" shortcut, or is it too easy to click through?
3. One decision at a time with next and back, or also a list of all open ones in view?
4. What is a "topic" for you: same area, same source note, or the same entries touched?
5. Should groups be made by the AI with a reason shown, or by you?
6. Do you want your earlier answer to a similar decision shown beside an open one?
7. How many decisions in one sitting before a stop (5, 10, no limit)?
8. Which decisions may be answered fast (low stakes), which must show full consequences?
9. Is a swipe gesture on a phone worth anything, or are keys and buttons enough?
10. Do you read decisions on a phone, a laptop or both?
11. Product and area as a coloured chip, a breadcrumb, or a column of groups?
12. May we log how long each answer took, locally, to test the design?
13. Is a visual example of what changes required on every decision, or only on some kinds?
14. Should "Not now" return the decision tomorrow, or only when you ask?
15. Proposal's "because" before or after your own say line?

## 6. Please fetch for me

Each of these I could not reach in full. Where I wrote [2nd] above I used the named secondary source.
All attempts were plain downloads and web searches in this session; "closed" is OpenAlex's access status.

| source | URLs tried | why it failed |
|---|---|---|
| Scheibehenne, Greifeneder, Todd 2010, J. Consumer Research 37, "Can there ever be too many options?" doi 10.1086/651235 | edoc.unibas.ch/20586/1/PUBL_scheibehenne_greifeneder_JCR37_2010_409-425.pdf; edoc.unibas.ch/48789/1/20130423160206_5176945e2bba6.pdf; archive-ouverte.unige.ch/unige:76440; abcwest.cogs.indiana.edu/pmwiki/pdf/scheibehenne.options.2010.pdf | unibas gives the record page ("Request a copy"); unige needs JavaScript; Indiana returns a 548-byte stub |
| Chernev, Böckenholt, Goodman 2015, J. Consumer Psychology 25, "Choice overload: a conceptual review and meta-analysis" doi 10.1016/j.jcps.2014.08.002 | par.nsf.gov/servlets/purl/10481276 (turned out to be Zhang and Xu 2021); Kellogg research page and econbiz record via search | no open copy found; OpenAlex: closed |
| McShane and Böckenholt 2018, Psychometrika, "Multilevel multivariate meta-analysis with application to choice overload" doi 10.1007/s11336-017-9571-z | OpenAlex lookup only | closed; no copy found |
| Monsell 2003, Trends in Cognitive Sciences 7(3), "Task switching" doi 10.1016/S1364-6613(03)00028-7 | pubmed.ncbi.nlm.nih.gov/12639695; ore.exeter.ac.uk/rest/bitstreams/199828/retrieve | PubMed abstract only; the Exeter link returned 0 bytes; Scribd copy (scribd.com/document/467027720/m3) not fetched, unofficial |
| Kiesel et al. 2010, Psychological Bulletin, "Control and interference in task switching" (task-switching review) | psychologie.uni-freiburg.de/Members/kiesel/Publications/Kieseletal2010PsychologicalBulletin.pdf/at_download/file | returned an HTML page, not a PDF |
| Markman and Medin 1995, Org. Behavior and Human Decision Processes 63(2) 117-130, "Similarity and alignment in choice" | search only (ideas.repec.org/a/eee/jobhdp/v63y1995i2p117-130.html has no abstract) | no copy found; I read Medin et al. 1995 and Markman and Gentner 1993 instead |
| Hsee 1996, OBHDP 67, "The evaluability hypothesis" doi 10.1006/obhd.1996.0077 | papers.ssrn.com/sol3/Delivery.cfm/SSRN_ID930092_code666755.pdf; is.muni.cz/el/phil/jaro2017/PSX_512/um/BE_1996_Hsee.pdf | SSRN delivery returned an HTML page; muni copy returned HTML; not needed since Hsee 1999 was read in full |
| Bacchelli and Bird 2013, ICSE, "Expectations, outcomes, and challenges of modern code review" doi 10.1109/ICSE.2013.6606617 | zenodo.org/record/1401198/files/paper.pdf; zenodo.org/api/records/1401198/files/paper.pdf/content; zora.uzh.ch/id/eprint/78530/1/Bacchelli_2013_ICSE.pdf | zenodo answered 403 "unusual traffic"; zora returned HTML |
| Rigby and Bird 2013, FSE, doi 10.1145/2491411.2491444 (official copy) | dl.acm.org/doi/pdf/10.1145/2491411.2491444; microsoft.com/en-us/research/publication/convergent-software-peer-review-practices/ | ACM returned a block page; Microsoft says "available on request"; I read a course-site copy whose provenance I could not confirm |
| Carvalho and Goldstone 2013, Memory and Cognition, doi 10.3758/s13421-013-0371-0 | link.springer.com/content/pdf/10.3758/s13421-013-0371-0.pdf (also via archive.org) | HTML page (paywall); I read their 2015 review instead |
| Chandler and Sweller 1991 doi 10.1207/s1532690xci0804_2; Ginns 2006 doi 10.1016/j.learninstruc.2006.10.001 | OpenAlex lookup | closed; known only through Zhang 2024 |
| SmartBear/Cisco case study behind the "200 to 400 lines" figures | the best-practices page only | the page links a case study I could not verify |
| 2022 binary-labelling input-method study (Int. J. Human-Computer Interaction, doi 10.1080/10447318.2022.2128943) | informahealthcare.com/doi/abs/10.1080/10447318.2022.2128943 | abstract page only |

The Rubinstein 2001 PDF I read is a third-party host (leaddev.com), as is the Rigby and Bird copy; the owner may want
the publisher versions (APA doi 10.1037/0096-1523.27.4.763) before citing them in anything public.
