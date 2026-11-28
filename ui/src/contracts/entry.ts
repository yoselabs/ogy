import * as v from "valibot";

// GET /api/entry/<address>: one entry of the inspection, as the server sends it (a 404 carries `{error}` instead).

export const entrySchema = v.looseObject({
  address: v.string(),
  kind: v.string(),
  layer: v.string(),
  area: v.string(),
  key: v.string(),
  sentence: v.unknown(),
  title: v.unknown(),
  fields: v.record(v.string(), v.unknown()),
  absent_fields: v.record(v.string(), v.unknown()),
  source: v.looseObject({ path: v.string() }),
});

export type Entry = v.InferOutput<typeof entrySchema>;
