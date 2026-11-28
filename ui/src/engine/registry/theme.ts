import type { Tone } from "./types";

// The tones a kind may name. Colours stay in CSS (the repository keeps every colour in a stylesheet): src/app.css maps
// each `.tone-<name>` to a token of the board's own board.css. A test fails when a tone here has no rule there.
export const TONES = [
  "neutral",
  "intent",
  "behaviour",
  "data",
  "decision",
  "risk",
  "rule",
] as const satisfies readonly Tone[];
