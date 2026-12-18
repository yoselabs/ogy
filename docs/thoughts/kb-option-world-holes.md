# Option-world C1 holes, 2026-12-18

Beads ogy-5soj8 and ogy-286t5. Written through `ogy put` (two batches). Eval: untested (a KB data repair, no ontology, skill or checker change).

| class | before | after |
|---|---|---|
| C1 entry-link, all | 172 | 166 |
| of it `actor-layers#options/by-field` | 6 | 0 |
| `check docs/kb` exit | 0 | 0 |
| C4a known-reason | 304 | 305 (the new decision below has no `because`) |

## actor-layers `by-field` (conversion artifact, repaired)

v1 `by-field` set the rule `actors-split-by-layer` to "Actors live in one layer and a field on the actor marks it business or technical". That rule has no live v3 entry (it is withdrawn, `decision/actors-split-by-layer`, removed by the answer of actor-layers itself), and the loss page (`evals/convert/own-kb/loss-detail.md`, rows for `options.*.sets.software/ontology/rule/actors-split-by-layer`) says an effect on a merged rule's sentence has no v3 form. The converter retargeted it to the principle `layers-split-business-from-technical`, which v1 never touched, and wrote null (the four siblings got that principle's own text, a no-op). Now `by-field` sets nothing. The four sibling options keep their no-op retarget; they hold no hole.

## The other 166 (intended nulls, one question for the owner)

Each is an alternative option whose null is in v1 itself (checked in `git show 971cc26c^:docs/kb`): `guided-agent` sharpen and not-now null the goal and the pain, `judged-as-new` principle, skill-only and no null `earned-on-a-real-case`, `decision-entity` remove nulls `term/decision`, and likewise `change-scatter`, `zoom-bands`, `language-agnostic`, `one-check-workflow`. The nulled entry exists only in the world where the option is not chosen, so the null is meant; the citing entries are the hole. Counts: guided-agent 52, judged-as-new 48, change-scatter 35, decision-entity 25, one-check-workflow 2, zoom-bands 3, language-agnostic 1.

Where the citing entries go is a tool question, not a per-entry one, so it is the proposal `decision/option-world-holes` (skip the worlds of unanswered decisions / put refuses a null that leaves citers / keep the holes). Nothing is answered. The 166 clear when the owner answers it and the check follows, or per decision when each is answered.

`judged-as-new` and `language-agnostic` cite principles (`earned-on-a-real-case`, `technology-agnostic`) another lane rules on; nothing there was touched.

## Found on the way

`just ogy show decision/<id> docs/kb` does not finish (over 8 minutes at 100% CPU) on this base; the fingerprint was read through the library. Not fixed here.
