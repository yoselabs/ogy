import * as v from "valibot";
import { absent, orAbsent } from "./common";

// GET /api/inspection (schema 2): the entries, parts, relations and ontology of one snapshot.

const fieldSpec = v.looseObject({
  type: v.string(),
  to: v.array(v.string()),
  of: v.array(v.string()),
  required: v.boolean(),
  because: v.optional(v.array(v.string()), []),
});

const kindSpec = v.looseObject({
  kind: v.string(),
  sentence: v.nullable(v.string()),
  about: v.optional(v.nullable(v.string()), null),
  shape: v.string(),
  layers: v.array(v.string()),
  own_card: v.boolean(),
  parts: v.array(v.string()),
  link_fields: v.array(v.string()),
  fields: v.record(v.string(), fieldSpec),
});

const locator = v.looseObject({ owner: v.string(), field: v.string(), index: v.number() });

const record = {
  kind: v.string(),
  layer: v.string(),
  area: v.string(),
  sentence_field: orAbsent(v.string()),
  sentence: v.unknown(),
  title: v.unknown(),
  fields: v.unknown(),
};

export const inspectionSchema = v.looseObject({
  schema: v.literal(2),
  snapshot: v.looseObject({ version: v.string(), content: v.string(), ontology: v.string() }),
  ontology: v.looseObject({
    declared: v.looseObject({ layers: v.array(v.string()), common: v.record(v.string(), fieldSpec) }),
    kinds: v.record(v.string(), kindSpec),
  }),
  entries: v.array(v.looseObject({ ...record, address: v.string(), key: v.string(), parent: orAbsent(v.string()) })),
  parts: v.array(v.looseObject({ ...record, address: absent, parent: v.string(), locator })),
  relations: v.array(
    v.looseObject({
      owner: v.string(),
      source: v.union([v.string(), locator]),
      target: orAbsent(v.string()),
      field: v.string(),
      path: v.array(v.union([v.string(), v.number()])),
    }),
  ),
  findings: v.array(v.looseObject({ path: v.string(), detail: v.string() })),
});

export type Inspection = v.InferOutput<typeof inspectionSchema>;
export type EntryRecord = Inspection["entries"][number];
export type PartRecord = Inspection["parts"][number];
export type Relation = Inspection["relations"][number];
