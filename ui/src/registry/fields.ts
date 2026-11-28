import type { FieldView } from "./types";

// Link fields with a job of their own. Any other link field of the ontology is a labelled reference by default.
export const FIELDS = {
  start: { role: "flow.start", arrow: true },
  // biome-ignore lint/suspicious/noThenProperty: `then` is the ontology's own link field; the table is never awaited.
  then: { role: "flow.next", arrow: true },
  calls: { role: "call", arrow: true },
  covers_ends: { role: "covers", arrow: false, word: "covers" },
  realizes: { role: "realizes", arrow: true },
  on: { role: "effect.target", arrow: true },
  because: { role: "reference", arrow: false },
  satisfies: { role: "reference", arrow: false },
} satisfies Record<string, FieldView>;
