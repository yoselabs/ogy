import type { FieldView } from "./types";

// Link fields with a job of their own. Any other link field of the ontology is a labelled reference by default.
// `arrow` says the board draws it between cards; `tone` colours it (a class `l-<tone>`, mapped to a board token in app.css).
export const FIELDS = {
  start: { role: "flow.start", arrow: true },
  // biome-ignore lint/suspicious/noThenProperty: `then` is the ontology's own link field; the table is never awaited.
  then: { role: "flow.next", arrow: true, tone: "behaviour" },
  calls: { role: "call", arrow: true, tone: "behaviour" },
  covers_ends: { role: "covers", arrow: false, word: "covers" },
  realizes: { role: "realizes", arrow: true, tone: "intent" },
  on: { role: "effect.target", arrow: true, tone: "data" },
  because: { role: "reference", arrow: false, arrowFrom: ["decision"], tone: "decision" },
  // an option's `sets` (from the inspection's `settles`): the decision reaches the entry it would change
  sets: { role: "reference", arrow: true, tone: "decision" },
  satisfies: { role: "reference", arrow: true, tone: "rule" },
  constrains: { role: "reference", arrow: true, tone: "rule" },
  serves: { role: "reference", arrow: true, tone: "behaviour" },
  performs: { role: "reference", arrow: true, tone: "behaviour" },
  uses: { role: "reference", arrow: true, tone: "risk" },
  for: { role: "reference", arrow: true, tone: "intent" },
  actor: { role: "reference", arrow: true, tone: "intent" },
  shows: { role: "reference", arrow: true, tone: "data" },
  accepts: { role: "reference", arrow: true, tone: "data" },
  offers: { role: "reference", arrow: true, tone: "behaviour" },
  allows: { role: "reference", arrow: true, tone: "intent" },
  includes: { role: "reference", arrow: true, tone: "behaviour" },
  chose: { role: "reference", arrow: false },
  delegated: { role: "reference", arrow: false },
} satisfies Record<string, FieldView>;
