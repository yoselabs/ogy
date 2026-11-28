import * as v from "valibot";

// GET /api/standing: what waits, what is owed, per area and per entry, of one version.

const counts = v.record(v.string(), v.number());

export const standingSchema = v.looseObject({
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
  decisions: v.record(
    v.string(),
    v.looseObject({
      status: v.picklist(["waiting", "answered"]),
      chose: v.optional(v.nullable(v.string())),
      at: v.optional(v.nullable(v.string())),
      options: v.optional(v.record(v.string(), v.looseObject({ sets: v.array(v.string()) })), {}),
    }),
  ),
  entries: v.record(v.string(), v.looseObject({ source: v.string(), changed: v.boolean() })),
  work: v.array(v.looseObject({ address: v.string(), cause: v.string(), text: v.optional(v.string(), "") })),
  dropped: v.array(v.looseObject({ address: v.string(), text: v.string() })),
});

export type Standing = v.InferOutput<typeof standingSchema>;
