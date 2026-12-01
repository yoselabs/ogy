import * as v from "valibot";

// GET /api/standing: what waits, what is owed, per area and per entry, of one version.

const counts = v.record(v.string(), v.number());

/** What one option reaches: the entries it sets (that exist) and, at most 50, the ones they touch (`count` is all of them). */
const optionReach = v.looseObject({
  sets: v.array(v.string()),
  reach: v.array(v.string()),
  count: v.number(),
  truncated: v.boolean(),
  /** Each entry the option sets to null that exists -> the entries that link to it and stay (removal-cost-on-card). */
  removes: v.optional(v.record(v.string(), v.array(v.string())), {}),
});

const decisionRow = v.looseObject({
  status: v.picklist(["waiting", "answered"]),
  chose: v.optional(v.nullable(v.string())),
  at: v.optional(v.nullable(v.string())),
  options: v.optional(v.record(v.string(), optionReach)),
});

/** A knowledge base that holds only the person's first sentence as starter cards (decision board-at-zero): how many cards
 * heard a sentence, how many questions wait, the card the board opens on and the line it shows. Null otherwise. */
const start = v.looseObject({ heard: v.number(), questions: v.number(), open: v.string(), line: v.string() });

export const standingSchema = v.looseObject({
  start: v.optional(v.nullable(start), null),
  version: v.string(),
  computed: v.literal(true),
  repository: v.string(),
  totals: v.looseObject({
    waiting: v.number(),
    owed: v.number(),
    unagreed: v.number(),
    changed: v.number(),
    dropped: v.number(),
    findings: v.number(),
  }),
  areas: v.record(v.string(), counts),
  decisions: v.record(v.string(), decisionRow),
  entries: v.record(v.string(), v.looseObject({ source: v.string(), changed: v.boolean() })),
  work: v.array(v.looseObject({ address: v.string(), cause: v.string(), text: v.optional(v.string(), "") })),
  dropped: v.array(v.looseObject({ address: v.string(), text: v.string() })),
});

export type Standing = v.InferOutput<typeof standingSchema>;
