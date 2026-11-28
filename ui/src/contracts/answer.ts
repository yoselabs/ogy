import * as v from "valibot";

// POST /api/answer: the owner's click recorded as an answer. The request carries the version the page read, so the
// server refuses (409) an answer given on a page that is no longer current; a refusal is `{"error": [lines]}`.

export const answerRequestSchema = v.object({
  decision: v.string(),
  option: v.string(),
  /** A short paraphrase of what the person said (required; the server stores no messages and no quotes). */
  said: v.pipe(v.string(), v.trim(), v.nonEmpty("say in a line what you chose")),
  version: v.string(),
  note: v.optional(v.string()),
});

export const answerResponseSchema = v.looseObject({
  version: v.string(),
  recorded: v.looseObject({
    decision: v.string(),
    option: v.string(),
    said: v.string(),
    note: v.nullable(v.string()),
  }),
  changed: v.array(v.string()),
  removed: v.array(v.string()),
});

export type AnswerRequest = v.InferInput<typeof answerRequestSchema>;
export type AnswerResponse = v.InferOutput<typeof answerResponseSchema>;
