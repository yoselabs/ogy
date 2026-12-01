// The review deck's defaults, one named constant each. The research (docs/research/2026-11-28-decision-ux.md, section 5) lists
// open questions the owner has not answered; every constant below is the research's recommendation for one of them, so flipping
// an answer is flipping one line here. Nothing else in the slice holds a number or a choice of this kind.

/** Q1: the AI proposal stays hidden until the owner asks for it (research 1.3: showing it first raises over-reliance). */
export const PROPOSAL_HIDDEN_UNTIL_ASKED = true;

/** Q15: the proposal, when shown, comes after the owner's own say line, not before it. */
export const PROPOSAL_AFTER_SAID_LINE = true;

/** Q3 and 1.7: after an answer the deck moves on to the next waiting decision at once (the recorded line stays on screen). */
export const ADVANCE_AFTER_ANSWER = true;

/** Q7: how many answers in one sitting before the deck suggests a stop; null is no limit. */
export const BREAK_AFTER_ANSWERS: number | null = null;

/** Q12: log, locally and only in this browser, the time each answer took and whether it differs from the proposal. */
export const LOG_TIMING = true;

/** Q14: "Later" moves the decision to the end of this sitting's deck; it comes back only in this sitting or when asked. */
export const LATER_MOVES_TO_END = true;

/** The key the timing log is kept under in localStorage. */
export const TIMING_KEY = "ogy.review.timing";

/** How many timing rows are kept (the oldest drop off). */
export const TIMING_KEEP = 500;

/** Each option's detail (change sketch, what it makes true in words, reach) is open when a card appears; false keeps the card short. */
export const DETAILS_OPEN_BY_DEFAULT = false;

/** Show the "Similar decisions" strip beside the open card (research 3, Design B's side panel). False hides it. */
export const SIMILAR_STRIP = true;

/** A decision joins the strip only when its score is above this (a shared `settles` target passes; a source tag passes only with the same area or a rare word). */
export const SIMILAR_THRESHOLD = 2;

/** At most this many similar decisions are shown. */
export const SIMILAR_MAX = 3;

/** A source tag (a bead id or a doc path in the context) counts only when this many decisions or fewer carry it. */
export const SIMILAR_TAG_MAX_GROUP = 8;

/** A glossary term is "rare" when no more than this share of the decisions use it. */
export const SIMILAR_RARE_SHARE = 0.05;

/** The signal weights of research section 3: shared `settles` targets, same source tag, rare shared terms, same area. */
export const SIMILAR_WEIGHTS = { sets: 3, tag: 2, term: 1, area: 0.5 } as const;

/** Shared targets and shared terms count up to this many each (one big overlap must not drown the other signals). */
export const SIMILAR_COUNT_CAP = 3;
