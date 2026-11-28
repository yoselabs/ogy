import * as v from "valibot";

// The transport envelope of /api/inspection (schema 2) and /api/standing, checked at the edge. Objects are loose:
// a field the server adds later passes through, a field the viewer reads must be there with its type.

/** The server marks a value it cannot give with a tagged object, never with a missing key. */
export const ABSENT_TAG = "\u0000ogy";
export const absent = v.object({ [ABSENT_TAG]: v.looseObject({ type: v.literal("absent"), value: v.string() }) });
const orAbsent = <T extends v.GenericSchema>(schema: T) => v.union([schema, absent]);

const fieldSpec = v.looseObject({
  type: v.string(),
  to: v.array(v.string()),
  of: v.array(v.string()),
  required: v.boolean(),
});

const kindSpec = v.looseObject({
  kind: v.string(),
  sentence: v.nullable(v.string()),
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
  decisions: v.record(v.string(), v.looseObject({ status: v.picklist(["waiting", "answered"]) })),
  entries: v.record(v.string(), v.looseObject({ source: v.string(), changed: v.boolean() })),
  work: v.array(v.looseObject({ address: v.string(), cause: v.string() })),
  dropped: v.array(v.looseObject({ address: v.string(), text: v.string() })),
});

export const versionEventSchema = v.object({ version: v.string() });

export type Inspection = v.InferOutput<typeof inspectionSchema>;
export type Standing = v.InferOutput<typeof standingSchema>;
export type KindSpec = v.InferOutput<typeof kindSpec>;
export type EntryRecord = Inspection["entries"][number];
export type PartRecord = Inspection["parts"][number];
export type Relation = Inspection["relations"][number];

export function isAbsent(value: unknown): value is v.InferOutput<typeof absent> {
  return typeof value === "object" && value !== null && ABSENT_TAG in value;
}

/** A readable path and message for the first mismatch, so a broken export names the field that broke. */
export function describe(issues: readonly v.BaseIssue<unknown>[]): string {
  const first = issues[0];
  if (!first) return "invalid document";
  const path = v.getDotPath(first) ?? "(root)";
  return `${path}: ${first.message}`;
}
