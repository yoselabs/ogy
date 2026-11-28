import * as v from "valibot";
import type { EntryRecord, Inspection } from "./schema";
import { isAbsent } from "./schema";

// The authored fields of an entry, checked against the shape the ontology of the same document declares for its kind.
// This is derived at run time from `inspection.ontology`, so a new kind or field needs no schema edit here.
type Spec = Inspection["ontology"]["kinds"][string]["fields"][string];

function ofType(spec: Spec): v.GenericSchema {
  switch (spec.type) {
    case "text":
    case "uri":
    case "time":
    case "link":
      return v.string();
    case "texts":
    case "links":
      return v.array(v.string());
    case "flag":
      return v.boolean();
    case "number":
      return v.number();
    case "enum":
      return v.picklist(spec.of);
    default:
      return v.unknown();
  }
}

function fieldsSchema(fields: Record<string, Spec>): v.GenericSchema {
  const shape = Object.fromEntries(Object.entries(fields).map(([name, spec]) => [name, v.optional(ofType(spec))]));
  return v.looseObject(shape);
}

/** One line per entry whose authored fields break their kind's declared types. Never throws: a diagnostic, not a gate. */
export function fieldIssues(document: Inspection): string[] {
  const schemas = new Map<string, v.GenericSchema>();
  const common = document.ontology.declared.common;
  const issues: string[] = [];
  for (const entry of document.entries) {
    const kind = document.ontology.kinds[entry.kind];
    if (!kind || isAbsent(entry.fields)) continue;
    const schema = schemas.get(entry.kind) ?? fieldsSchema({ ...common, ...kind.fields });
    schemas.set(entry.kind, schema);
    const result = v.safeParse(schema, entry.fields);
    if (!result.success) issues.push(`${entry.address}: ${v.getDotPath(result.issues[0] as v.BaseIssue<unknown>)}`);
  }
  return issues;
}

export type { EntryRecord };
