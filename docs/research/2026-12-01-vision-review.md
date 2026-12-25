# Vision review of the ogy UI: are we building the right thing?

Prototype code, screenshots and check scripts under `docs/design/board/{labs,qa,shots}` were removed on 2026-12-25. Paths to them below are read at [commit 69a00dab8420](https://github.com/yoselabs/ogy/tree/69a00dab8420/docs/design/board).

2026-12-01. A consult for the owner. Research only: nothing in the knowledge base or the code was changed, no answer was
recorded. Every ruling below is a **recommendation**; the owner decides, and each one is to be put to him as a decision
through `ogy review`, not acted on from this page.

Branch read: `claude/ontology-graph-visualization-87d2a9` at `12b9f776`.

## The short version

1. **The product is a place where the owner sees what the agent wrote about his product and answers what it waits for.**
   Two jobs: understand, decide. Deciding is the one that blocks work.
2. **The effort went the other way.** The drawing engine is 8,447 lines; everything about decisions (review, waiting, answer)
   is 1,762. Of 157 commits on the UI since 14 November, 7 touched the decision screens (counted by folder; those screens
   are only three days old, first added on 28 and 30 November).
3. **The board works on a product-shaped knowledge base and fails on ogy's own.** The pet shop example fits on one screen and
   its flows read well. ogy's own "inspection" area cannot be fitted on a screen at all: Fit stops at the 5% floor with the
   top cut off and text about 3 pixels high.
4. **The review flow is the right direction but is fed nothing.** On all 8 waiting decisions every option reads "then nothing
   else changes; the answer is only recorded". The pain this whole area was built for is that the owner "could not see what
   each choice would change". The screen for it exists; the data does not.
5. **7 of the 8 questions waiting for the owner are about how the board draws itself** (zoom levels, hover, card sizes, where
   an arrow ends). The tool is asking its user to design it, in the renderer's own vocabulary.
6. **No answer has ever been recorded from the UI.** All 345 answers in the knowledge base came through a chat with the agent.
   The answer screens are three days old and the working rules make chat the normal path, so this proves nothing yet; it
   means the riskiest assumption, that the owner will decide in a UI at all, is untested. It can be tested in 15 minutes.

Recommended next step, before any more building: make the agent say what each option changes (a rule and a check, not UI
work), take the board-drawing questions off the owner's desk, then run the 15-minute test in section 4.5.

## How this was checked

Read in full: `docs/thoughts/owner-inputs.md` (all 324 lines), `docs/research/2026-11-28-decision-ux.md`,
`docs/research/2026-11-28-harness-rerun.md`, `ui/ARCHITECTURE.md`, `ui/README.md`, the harness contract rows C1 to C15
(`docs/design/board/labs/lab30/CONTRACT.md`), the epic `ogy-uvd`, the glossary and constitution (`just ogy glossary`), the
ontology map (`just ogy kinds --map`), the 8 waiting decisions, `product/inspection/decision/product-map` with its three
answers, the inspection area's goals, pains and capabilities.

Run: `ogy serve` on this repository's knowledge base and on `examples/pet-shop`, driven with Chromium through
`docs/design/board/qa/cdp.ts` at 1440x900 (one shot at 390x844). The screenshots cited below are in
`docs/research/2026-12-01-vision-review/`. Numbers come from `/api/inspection` of the running server (1,823 entries).

**Not checked, said plainly:**

- Touch input. Nothing was sent by touch. I only saw that the review page lays out at phone width.
- The lab30 harness was not rerun. What I say about C6, C7 and C15 rests on the rerun report of 28 November and the contract.
- `docs/design/board/design-views.md`, `view-architecture.md`, `spotlight-design.md`,
  `docs/research/2026-11-28-board-rendering-strategy.md` and most of `docs/board-data.md`: headings and first lines only.
- `docs/design/board/critique.md` was read for its verdict; it judges lab31, from before the React rewrite.
  `docs/design/board/action-plan.md`: headings only.
- The per-option change sketch was not seen working on the real base (no waiting decision feeds it). I saw it only in the
  existing fixture shot `docs/design/board/shots/react/review-card.png`.
- Owner quotes are copied from `docs/thoughts/owner-inputs.md`; "..." marks words left out. Check any quote there before
  reusing it.
- No answer was recorded during this review, so the "recorded" and "undo" states were seen only in the existing shots
  (`docs/design/board/shots/react/review-recorded.png`).
- The `task-loop` example was not opened in the browser, only counted.
- I did not interview anyone. "The owner" below is his written words, not a new conversation.

Words used once and explained here: a **band** is one of the board's five zoom levels (Areas, Names, Map, Flow, Detail), each
showing more. A **hat** is a switch for who is looking (Business, Design, Build, Operate, All). A **lens** recolours the board
to show one thing (coverage, waiting, one workflow). **C1 to C15** are the automatic checks of the QA harness.

## 1. What this product is

**In one paragraph.** An AI agent writes down what your product must do: its areas, who uses it, what happens step by step,
and every question it could not settle alone. The ogy UI is where you, the person who owns the product, look at that record
as pictures and plain sentences instead of files, and answer the questions that wait for you. You read and decide; you never
write an entry. When you leave, the agent knows what to build next and you know what your product is.

**Who the user is.** Today one person: Denis, who owns the product and also does everything else. He names business analysts
and product owners as the first audience and says "initially it is for me" (owner inputs, 23 November, "who is this board
for"). He is not a developer when he sits here. The solution architect and the engineer are later audiences; nobody in those
roles has looked at the UI (the waiting decision `two-layouts-hats-and-lenses` says so itself: "no analyst or architect has
seen them").

**The job he hires it for.** Two jobs, in this order of urgency:

1. *Decide.* "Decisions are really complex to make" (28 November). The recorded pain is `decisions-go-back-and-forth`:
   "Looking at a decision, the owner could not see what each choice would change." The numbers agree: 47 of 285 decisions
   (16%) were answered more than once.
2. *Understand.* The recorded goal is `understand-recorded-product`: owner and agent "understand the recorded product, its
   reasons and the consequences of a proposed change before changing it". His own test for it: "I really like canvas,
   especially workflows. It was clear to me like how did it work... it was also familiar to me" (23 November).

**What must be true after 10 minutes.**

| After 10 minutes the owner... | Today on the real knowledge base |
|---|---|
| can say what each area of his product is for and name its main flows | No. Home lists areas with counts of kinds ("option 28, proposal 9"), no flow names (`11-overview.png`) |
| has answered at least three waiting questions, knowing what each option changes | No. Every option says "nothing else changes" (`02-waiting.png`) |
| knows how much still waits and that nothing was decided for him | Yes. "Waiting (8)" in the header; nothing is pre-selected |
| has found one thing by name in under 10 seconds | Yes, search exists (not re-tested here; `search-check` passed on 28 November) |
| has followed one flow from start to end | Yes on a product-shaped base (`32-pet-hold-flow.png`, `33-pet-walk.png`); thin on ogy's own (10 of 19 workflows have one step) |

## 2. Are we moving in the right direction?

### 2.1 The facts that carry the verdict

| Fact | Number | Source |
|---|---|---|
| Entries in ogy's own knowledge base | 1,823 | `/api/inspection` |
| ...of which decisions, their options and proposals | 1,369 (75%) | same |
| Workflows / steps in all of them | 19 / 32 | same |
| Workflows with exactly one step | 10 of 19 (the largest has 4) | same |
| Decisions in the software layer / product layer | 214 / 71 | same |
| Decisions whose options say what they change (`sets`) | 97 of 285 | same |
| Waiting decisions whose options say what they change | 0 of 8 | same |
| Things that two different decisions both change | 0 of 129 | same |
| Cards per area (entries that are not parts of another) | largest: software/ontology 169, of which 148 decisions; inspection 63, of which 29 | same |
| Cards in all areas / of which decisions | about 502 / 285 | same |
| Largest area once decisions are left out | inspection, 34 cards | same |
| Answers recorded from the UI / from chat | 0 / 345 (the answer screens date from 28 and 30 November) | `where` of every answer |
| Lines: drawing engine / review + waiting + answer | 8,447 / 1,762 | `ui/src` |
| UI and board commits since 14 Nov / touching decision screens | 157 / 7, counted by folder | `git log` |
| QA harness and scripts | 2,469 lines, judging one invented area (lending) | `docs/design/board/qa`, lab30 |

### 2.2 The board

**Verdict: the idea is right, the proportions are wrong, and it has been tested on the wrong data.**

Where it serves the job:

- **One flow drawn with its branches.** `32-pet-hold-flow.png` is the best screen in the product: steps, the buttons a person
  has, where each leads, good and bad endings in green and red. This is what the owner called clear and familiar.
- **A small area on one screen.** `31-pet-reservations.png`: nine cards, every name readable, arrows that say something.
- **The walk** (`33-pet-walk.png`): the flow as buttons to press. Cheap, 425 lines, and the closest thing to "what I see is
  what I get".
- **The entry page's "Why it exists"** (`08-entry.png`): pain, goal, capability, this. It answers "why is this here" in
  sentences. The lower half of the same page ("Fields and what they mean", `src`, "not set") is for an engineer.

Where it does not:

- **It cannot show ogy's own product.** `20a-inspection-fit-button.png` is the inspection area after pressing Fit: 5%, the
  floor, top cut off, a single column of 29 decision cards with text about 3 pixels high. `21-all-fit.png` is "every area"
  after Fit: the same, a column of unreadable cards. `13-board-all-fit.png` is that board with the zoom set by hand to 12%:
  the frame is named by layer ("* · product"), not by area. The promise "overview first" is not kept on the one knowledge
  base the owner actually has.
- **Decisions are drawn as cards, and they are most of the cards** (285 of about 502; 29 of 63 in inspection; 148 of 169 in
  software/ontology, which I did not open). They link to almost nothing, so they stack in a column and push everything else
  off the screen. The owner noticed: "floating decisions... not connected to anything" (28 November).
- **The same board on a product-shaped base is fine.** `30-pet-all.png`: the whole pet shop at 12%, readable. So the engine
  is not broken; it is fed a decision log and asked to draw it as a map.
- **Zoomed in, ogy's own flows are drawn well and say little.** `12d-inspection-05.png` and `12e-inspection-10.png`: "Inspect
  kb" is one step and one ending inside a large empty frame. The drawing is correct; there is not much to draw.
- **Machinery nobody has yet used.** Five hats, of which four (Design, Build, Operate, All) share a second layout. The owner
  did ask for a view per stage of work (24 November) and `stage-views` is a recorded capability, so the idea is his; but the
  waiting decision says no analyst or architect has seen these, and they were built before the Business view worked on the
  real base. Five bands. A quick look that shows the card "one band deeper", which in practice is a thumbnail of the same
  card too small to read (right side of `32-pet-hold-flow.png`). A pool of routing workers and scale work for 300 cards:
  the real base needs that only because decisions are cards; without them no area has more than 34. Hop arcs, channel
  packing, defect hooks, repaint counters.
- **The epic's own success test is about drawing, not about the owner.** `ogy-uvd`: "every arrow end touches its port at
  every zoom (checked); names visible in every band; hats and lenses switch without losing selection." All three can be green
  while the owner still cannot use it. The owner said this himself on 23 November: "we didn't think about like why we're
  doing that, outcomes and stuff."

Blunt summary: about two weeks went into making arrows correct at five zoom levels on an invented lending library. That work
is real and mostly reusable for the one thing the board is good at (one area, one flow). The rest is polish on a view of the
whole product that the real product cannot fill.

### 2.3 The review flow

**Verdict: the right direction, the nearest thing to the job, and starved.**

Where it serves the job:

- One question at a time, keys 1 to 9, back, later, undo; nothing chosen for him; the area shown as a badge
  (`03-review-first.png`). It also lays out on a phone (`10-review-phone.png`).
- It follows the research note where the evidence is strongest: same fields for every option, one level of "Details".

Where it does not:

- **It cannot show what an option changes, because the questions do not say.** 0 of the 8 waiting decisions carry `sets`. The
  owner's last recorded request was "We need to show examples. Visually. What leads to what" (28 November). The sketch
  component exists (`ui/src/features/waiting/ChangeSketch.tsx`); it has nothing to draw. This is first a gap in how the
  agent writes questions. Where the data is there (the fixture, `docs/design/board/shots/react/review-card.png`) the sketch
  does show "is 1 -> 3" per option; but it is a line of text with an address in it, not yet the picture of a flow he asked
  for.
- **The questions are written for the person who built the renderer.** First card: "does every card and frame show its title,
  with the Names band showing the title only (kind by colour, status by a dot), or may a far level drop names". The context
  under it cites "D8" and "11 pixels". The 8 waiting questions run 31 to 57 words; 6 of them use band, hat, lens or layout.
- **Three screens do one job and disagree.** `/waiting` lists every card in full with the AI's pick shown
  (`02-waiting.png`). `/decision/...` shows the options twice, once as boxes and again as radio buttons, also with the pick
  shown (`07-decision.png`). `/review` hides the pick behind a button. So "hide the proposal" is only true if he enters by one
  door.
- **"Similar decisions" is a guess that looks like a finding.** On the real base it fires only on "same note; same area",
  which means "the agent wrote these in one sitting" (`03-review-first.png`, right column). See 3 (f).
- **Nobody has used it.** 0 answers from the UI. Every design choice in it is untested with its one user.

## 3. The unsettled list: recommended rulings

Each ruling names the decision it belongs to. "New" means no decision exists yet and one must be written before anyone acts.

### (a) Names at every zoom, against harness rules C6, C7, C15

- **What the rules say.** C7: every card shows its title and the title is at least 11 pixels on screen. C6: no line of text
  wider than its box. C15: a zoom step inside one band redraws nothing.
- **What happened.** The owner said, of a view where three workflows were bare icons: "I need to see names of workflows. It is
  crucial." The build then drew every name at every zoom. At the far level they come out 3.4 pixels high and wider than
  their cards (rerun report, Group 2).
- **Ruling.** Neither side wins as written. A 3-pixel name is not a name he can see, so the build does not give him what he
  asked for; and the old rule let a far level show marks with no names, which he rejected. Recommended rule: **a name on
  screen is never under 11 pixels; when a card is too small to carry its name, the board shows fewer, bigger things (an area
  tile listing its workflows by name), not smaller text.** Keep C6 and C7's size floor. C15 is not a real conflict: zoom was
  made faster at his request and the check's 20 steps now cross into the next band; shorten the check.
- **Belongs to.** `product/inspection/decision/every-band-shows-names` (waiting): this is a third option beside its two.
- **What would change my mind.** The owner looks at `20a-inspection-fit-button.png` and says he can work with it.

### (b) Titles at the Areas band are tiny and cut off

- **Ruling.** Same cause as (a), same cure. The far level should be the home page's area tiles drawn in place: area name at
  16 pixels or more, its one sentence, its workflows by name, its waiting count. Today the home page and the far band are two
  different pictures of the same thing, and "every area on one board" frames layers, not areas (`13-board-all-fit.png`,
  `30-pet-all.png` both say "* · product"). Retire "every area on one board" as an owner screen; it is a stress test.
- **Belongs to.** `software/viewing/decision/zoom-bands` (waiting) and (a).
- **What would change my mind.** A real knowledge base where areas are few and small enough that all cards fit readable at
  once. The pet shop (31 cards) nearly is; ogy (490) is not.

### (c) Arrows start at the decision card, not at the option that causes the change

- **Ruling.** Take decisions off the canvas, and the question goes away. A decision is not a part of the product; it is a
  question about a part. Show it as a mark on the thing it would change (the waiting lens already does this) and show the
  change itself on the decision's own page, per option. If the owner wants decisions kept as cards, then yes, the arrow
  should leave the option row, by the same rule the board already uses for workflow rows.
- **Why.** Decisions are 285 of about 502 cards (29 of 63 in inspection, 148 of 169 in software/ontology) and are what
  breaks Fit. None of the 8 waiting ones names a target, so today such an arrow would start nowhere anyway.
- **Belongs to.** New. Related: `software/viewing/decision/arrows-attach-to-parts` (waiting).
- **What would change my mind.** The owner says he finds decisions by where they sit on the map.

### (d) Labels crowd when a step has many branches

- **Ruling.** Do not build label placement. Remove the duplicate instead: when an arrow leaves a row that already carries the
  words ("Hold this pet"), the pill on the arrow repeats them and is what collides (`32-pet-hold-flow.png`: "Back" hidden
  under "Hold this pet"). Label an arrow only when its row has no text of its own.
- **Why.** In ogy's own base one step has six ways out and every other step has three or fewer; the pet shop's widest has
  two. The collision already shows at two, so the cause is the repeated words, not the number of branches.
- **Belongs to.** New, small; an engine fix that needs no owner decision unless he wants the pills.
- **What would change my mind.** The six-way step still colliding after the duplicate pills are gone. I did not look at that
  step on screen.

### (e) Review: the open questions of the research note, section 5

The owner delegates readily ("ok I rely on you", "Fable picks", several times on 26 and 27 November) and also said decisions
should not block work ("accepted by AI or proposed by AI... not blocking us"). The research says a visible recommendation
pulls answers toward it and that forcing people to think first works but is liked less. Those two fit together if questions
are sorted by whose they are.

| # | Research question | Recommended ruling |
|---|---|---|
| 1 | Hide the AI's pick until asked? | Hide it for business questions (product layer, 71 of 285). Show it for technical ones (software layer, 214), where he mostly relies on the agent anyway. Apply the same rule on all decision screens |
| 2 | A "yes all" shortcut? | No. Offer the honest form instead: "let the agent decide these", recorded as a named delegation, which ogy already supports and lists back to him at session end |
| 3 | One at a time, or also a list? | Both, as one screen: the list is the way in, the card is where he answers. Merge `/waiting`, `/decision` and `/review` |
| 4 | What is a "topic"? | The area. It is the only grouping he asked for ("in which product it is, in which area") |
| 5 | Groups made by AI or by him? | Neither for now; see (f) |
| 6 | Earlier answers beside an open one? | Yes, but first the history of *this* decision (47 were answered more than once, and he asked for this on 27 November: when a decision is changed back, the reason for the earlier choice must be at hand) |
| 7 | How many per sitting? | No limit; he can stop any time and nothing is lost. The fatigue evidence is weak (research 1.7) |
| 8 | Which may be fast, which need full consequences? | Fast: an option that changes nothing. Full: anything that adds, changes or removes an entry |
| 9 | Swipe on a phone? | No. No evidence, and one owner cannot average out mis-swipes |
| 10 | Phone, laptop or both? | Only he knows; question 9 in section 5 |
| 11 | Area as chip, breadcrumb or column? | Chip, as built. Fix its wording; see (g) |
| 12 | Log answer times locally? | Yes, but today "nothing reads it" (`ui/ARCHITECTURE.md`). Either show it in the experiment or delete it |
| 13 | A picture of the change on every decision? | On every decision that changes a flow or a screen; a sentence is enough for the rest |
| 14 | "Not now" comes back when? | Only when he opens review again; it stays in the waiting count. As built. Add a third exit: "not mine, agent decides" |
| 15 | The AI's reason before or after his own line? | After, as built |

- **Belongs to.** New decisions in `product/review`; today they are constants in `ui/src/features/review/config.ts`.
- **What would change my mind.** The 15-minute test: if he asks for the AI's pick on every business question, show it.

### (f) "Similar decisions" never fires on shared targets

- **Ruling.** Stop tuning it. In the real base no two decisions change the same thing: 0 of 129. The strongest signal of the
  scorer cannot fire, and none of the waiting decisions names a target at all. What does fire is "same note, same area".
  Rename the strip to what it is, "Asked together", or remove it. Do not build grouping or a side-by-side table on it.
- **Also.** Finding overlap is the engine's job, not the page's: the knowledge base already records it as a capability
  (`product/inspection/capability/overlap-read`), and the first principle of the constitution is that what a program can
  compute is computed by the program. A second scorer in the browser (`ui/src/features/review/similar.ts`) will drift from
  it. (I found no code for `overlap-read` under `src/ogy` by searching for the word; I did not look further.)
- **Belongs to.** New, in `product/review`.
- **What would change my mind.** A knowledge base where decisions do share targets, or the owner answering two "asked
  together" questions differently and regretting it.

### (g) Is product above area, or area above product?

- **What the ontology says today.** Neither. One repository is one product. "product" and "software" are the two **layers**:
  the business half and the build half of the same product (glossary: "layer: top folder of areas: product, what the
  business agrees...; software, how built"). An **area** is a topic inside a layer. There is no kind for "a product" and none
  for a product made of products; the examples are separate repositories.
- **Why it confused him.** The UI writes the layer first as if it were a name: the badge "product / inspection", the frame
  "* · product", the home tile "product/capture". Read cold, that is a product called "product" with parts. His question on
  28 November ("Is it like we're splitting product in multiple sub-products?") is that reading.
- **Ruling for the UI.** Area first, layer as a side of it: "Inspection · business side", "Inspection · software side". Never
  show the bare word "product" as a container. The frame and the badge also disagree today ("Lending · product" against
  "product / lending"); pick the first.
- **Ruling for the ontology.** Do not add products-of-products now; the constitution's `earned-on-a-real-case` asks for a
  real case first. Whether the layer should stop being called "product" is a separate question for the ontology designer.
- **Belongs to.** New, in `product/language` (wording) and, if he wants it, a new ontology decision.
- **What would change my mind.** The task-loop or the healthcare system turning out to be several products with their own
  areas in one repository.

### (h) Touch input is untested

- **Ruling.** Leave the board untested on touch for now and say so in the UI's README. Make the decision screens the phone
  product: they already lay out at 390 pixels. The board is a laptop screen for the next three months.
- **Belongs to.** New, small.
- **What would change my mind.** His answer to question 9 in section 5.

### (i) The board, against a simple list or outline

- **History that matters.** `product/inspection/decision/product-map` has three answers: a sitemap with mock screens (21
  November), a canvas (the same day, hedged "Yes, I guess"), pages (22 November, "follow Fable on all"). Then, after using
  the pages build on 23 November: "the canvas mode was much more, I don't know, interesting" and "I'm not seeing the
  current view to be useful." A proposal to combine them (`canvas-again`: one canvas with pages as its zoom levels) has waited since. He also
  said he cannot judge usefulness until he builds a real product with it.
- **Ruling.** Do not flip a fourth time. Split by what each is good at:
  - *Lists* for what is a list: areas (home tiles), decisions, work left, glossary.
  - *The canvas* for one area at a time and for one flow, where it is clearly good.
  - *One cheap outline page per area* (headings and sentences, the same data as `ogy view` prints) as the reading view for
    people who think in documents and as the control in the experiment.
  That is the waiting `canvas-again` option in substance.
- **Belongs to.** `product/inspection/decision/product-map` (the proposal is already there).
- **What would change my mind.** The experiment in 4.5, part two.

## 4. A vision for three months

### 4.1 Seven journeys

Each is something the owner does, start to end, and what must be true when he is done.

1. **Catch up.** He opens the UI after two days. Home says, in sentences: what the agent added, what changed after he agreed
   to it, how many questions wait, per area. He knows where to look in under a minute. (The facts exist today as counts:
   changed 5, unagreed 59, waiting 8.)
2. **Answer what waits.** He opens the waiting list, takes the first question. It is one plain sentence. Each option shows
   what it would change: a before and after of the flow or screen it touches, or "changes nothing". He answers three in five
   minutes and none comes back because he misread it.
3. **Hand off what is not his.** A pile of technical questions waits. He reads the agent's picks, presses "agent decides
   these", and sees them listed as decided for him, each still open to a veto.
4. **"Show me how holding a pet works."** He types "hold", lands on the flow drawing, then walks it by pressing the buttons a
   customer would. He sees which step no screen serves yet.
5. **"Why is this here?"** On any card he asks why and reads the chain in sentences: the pain, the goal, the capability, the
   decisions that shaped it with his own paraphrased words.
6. **The agent points.** In chat the agent says "look at this" with a link. The UI opens on that entry with the agent's
   one-line note and everything else dimmed. (Recorded already: `software/viewing/decision/board-follows-agent-calls`.)
7. **Try an idea before it exists.** He tells the agent an idea. The board shows it as ghost cards on the area it would land
   in, lights what it touches, and nothing is written until he says so. (Recorded as capability
   `preview-a-new-requirement`.) This is the one journey that is truly "Figma for product people"; it should be last, after
   1 to 6 work.

### 4.2 What to cut (each is a proposal for the owner)

| Cut | Why |
|---|---|
| Hats Design, Build, Operate and the second "Joined" layout: hide, do not delete | The owner asked for a view per stage (24 November; capability `stage-views`), so this is a pause, not a no: bring each back when a person in that role uses it. Until then one switch, "with software" on or off |
| Two of the five bands | Three questions are enough: where am I, what is here, how does it work (`zoom-bands` already has a "three bands" option) |
| Decisions as cards on the canvas | See 3 (c) |
| "Every area on one board" as an owner screen | Cannot be read on the real base; keep as a stress test |
| Quick look "one band deeper" | A thumbnail of the same card; replace with the entry's sentences and links |
| The browser-side similar scorer and its weights | See 3 (f) |
| The home table of kind counts ("option 28, proposal 9") | Ontology bookkeeping, not what the product is |
| Further scale work, until decisions are off the canvas | With decisions as cards the largest area has 169; without them, 34. Decide (c) first, then see what scale is needed |
| The lab folders (30 MB under `docs/design/board/labs`) | Archive; lab30's contract stays as the engine's reference |

### 4.3 What to build next, in order

1. **Make questions carry their consequences.** A question may not reach the owner unless each option says what it sets, or
   says it changes nothing. This is a rule for the capture skill plus a check, not UI work. It is first because without it
   journey 2 is impossible whatever the screen looks like.
2. **Clear his desk of renderer questions.** Ask him once whether the agent may decide how the board draws (question 1 in
   section 5). Five of the eight waiting questions go away; the two that touch what he asked for himself (names at every
   zoom, the views per role) stay his.
3. **One decision screen.** Merge waiting, decision and review: list in, card to answer, one rule for the AI's pick, the
   decision's own history beside it.
4. **Before and after per option.** Reuse the flow drawing to show the touched flow with the change marked.
5. **Home as area tiles** with workflow names and "since you last looked".
6. **Board repairs that follow from section 3:** decisions off the canvas, Fit always fits, the 11-pixel floor, the duplicate
   pill removed, area-first wording.
7. **The agent's link** (journey 6).
8. **A second real product.** His own condition for judging any of this: "I need to use application to build some app, and
   then I will tell." The task-loop is the candidate. Everything after this point should be chosen from what that use shows.

Journey 7 (ideas as ghosts) is not on this list on purpose. It is the most attractive and the most expensive, and it rests
on 1 to 6.

### 4.4 What the QA harness should judge instead

Today it judges geometry on one invented area. Its checks can all pass while the owner cannot use the screen, and C6 and C7
are red for a good reason (the text really is too small). Keep the geometry checks as engine tests; let the harness judge
outcomes, on three knowledge bases (ogy's own, pet shop, task loop):

| New check | Passes when | Today |
|---|---|---|
| Fit shows everything | After Fit the whole board is inside the window and every area name is 11 pixels or more | Fails on ogy/inspection (5%, cut off) |
| No unreadable text | No drawn text is under 11 pixels on screen at any zoom: readable or absent | Fails (3.4 pixels) |
| Every option says what it changes | For each waiting decision, each option shows a change or an explicit "changes nothing" | 0 of 8 |
| Questions are plain | Question of 25 words or fewer, no renderer words (band, hat, lens, port, layout) | Fails on 8 of 8 (31 to 57 words; 6 use such a word) |
| One number | Waiting count is the same in the header, on the list and in `ogy status` | Passes (8, 8, 8) |
| Three steps to a flow | From home to a named workflow's drawing in three actions or fewer | Not measured |
| An answer lands | An answer given in the UI appears in `ogy review` with its paraphrase | Passes on a copy (waiting-check, 28 November) |
| Same rule at every door | The AI's pick is shown or hidden the same way on every decision screen | Fails |

Kept from the old set as harness checks: arrows touch what they point at (C1, C2), no line through a card (C9), no link lost
(C14). Moved down to engine unit tests: C3, C4, C5, C8, C10 to C13, C15. The rerun report also found the harness blind
because a class was renamed (`outline` to `card-edge`); I did not check whether that has since been fixed.

### 4.5 The riskiest assumption and the cheapest test

**The assumption:** that the owner will decide in a UI rather than in a chat with the agent. Everything in the review flow,
and half the vision above, stands on it. It is untested, not disproved: all 345 answers came from chat, but the answer
screens are three days old and the working rules (`AGENTS.md`, live capture) make chat the normal path. What does weigh
against it is how he answers: his inputs are full of "I don't get it", "give me an example", "ask Fable", and no screen here
can answer that.

A second assumption hides behind it: that ogy's own knowledge base is a fair place to test the UI. It is three quarters
decisions about ogy and has almost no flows.

**The test (half a day to prepare, 15 minutes of the owner, no new code):**

1. Take a product-shaped base: the task loop, or the next small product he wants to start.
2. Have the agent prepare five to eight real questions about it, each with `sets` written, in plain words.
3. Part one, 10 minutes: he answers them in `/review`, alone, speaking his thoughts aloud, no chat open.
4. Part two, 5 minutes: he is asked "what does the reservations area do?" once from the canvas and once from a plain outline
   of the same area, and says which he would open tomorrow.
5. Record: how many he answered; how many times he wanted to ask the agent something; how many answers he changes within a
   week; and his one-line verdict, "UI or chat next time?" and "canvas or outline?".

If he answers most of them without wanting the agent, build 4.3 in order. If he reaches for the chat on most, the review
screen should become a companion to the chat (the agent's link, journey 6, moves to the top) and not a place of its own.

## 5. Questions only the owner can answer

Ranked. Each can be answered in one line. None is recorded; each must go to him as a decision through `ogy review`.

| # | Question | Recommended answer | Where it belongs |
|---|---|---|---|
| 1 | May the agent decide by itself how the board draws (zoom levels, hover, card sizes, where arrows end), so that only questions about your product reach you? | Yes | New delegation; it would cover 5 waiting decisions: `hover-lights-click-dims`, `quick-look-one-band-deeper`, `arrows-attach-to-parts`, `card-keeps-one-rectangle`, `zoom-bands`. Not `every-band-shows-names` (his own ask, question 4) and not `two-layouts-hats-and-lenses` (the views per role he asked for, question 11) |
| 2 | Will you spend 15 minutes answering five questions in the UI only, no chat, on the task loop, and say which you prefer? | Yes | No decision; it is the test in 4.5 |
| 3 | Must every question the agent asks you say what each option changes, or else not be asked? | Yes | New, `product/review` |
| 4 | When a card is too small for a readable name, should the board show fewer, bigger things with names instead of tiny text? | Yes | `product/inspection/decision/every-band-shows-names`, as a third option |
| 5 | Should decisions leave the canvas and live in their own list, showing on the board only as a mark on what they would change? | Yes | New, `product/inspection` |
| 6 | Home as area tiles, the canvas for one area and one flow at a time, plus a plain outline per area? | Yes | `product/inspection/decision/product-map`, option `canvas-again` |
| 7 | In review, hide the AI's pick on business questions and show it on technical ones? | Yes | New, `product/review` |
| 8 | Instead of "yes all": a button "agent decides these", recorded and listed back to you? | Yes | New, `product/review` |
| 9 | Where do you answer questions: laptop only, or phone as well? | Laptop for the board, phone for answering | New, small |
| 10 | In the UI, show an area first and call its two halves "business side" and "software side", never "product / area"? | Yes | New, `product/language` |
| 11 | Hide the Design, Build and Operate views until a person in that role actually uses the board? | Yes; keep one "with software" switch meanwhile | `product/inspection/decision/two-layouts-hats-and-lenses` |
| 12 | Three zoom levels instead of five? | Yes | `software/viewing/decision/zoom-bands`, option `fewer-bands` |
| 13 | Do you need one repository to hold several products, each with its own areas? | Not until a real case needs it | New ontology decision, only if yes |

If question 1 is answered yes, question 12 falls under it; it is listed so he can see what the agent would then decide.
Questions 4 and 11 stay his whatever he answers to 1.
