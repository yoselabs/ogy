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
