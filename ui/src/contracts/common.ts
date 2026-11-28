import * as v from "valibot";

// Shared parts of the API documents. Objects in every contract are loose: a field the server adds later passes
// through, a field the viewer reads must be there with its type.

/** The server marks a value it cannot give with a tagged object, never with a missing key. */
export const ABSENT_TAG = "\u0000ogy";
export const absent = v.object({ [ABSENT_TAG]: v.looseObject({ type: v.literal("absent"), value: v.string() }) });
export const orAbsent = <T extends v.GenericSchema>(schema: T) => v.union([schema, absent]);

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
