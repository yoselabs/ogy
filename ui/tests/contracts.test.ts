import * as v from "valibot";
import { describe, expect, it } from "vitest";
import { fieldIssues } from "../src/contracts/derive";
import { inspectionSchema } from "../src/contracts/inspection";
import { standingSchema } from "../src/contracts/standing";
import { DataError, inspectionLoader, standingLoader } from "../src/api/client";
import { inspection, rawInspection, rawStanding } from "./fixtures";

const json = (body: unknown, headers: Record<string, string> = {}, status = 200) =>
  new Response(JSON.stringify(body), { status, headers });

describe("schemas", () => {
  it("accept the real inspection and standing documents of the tool library", () => {
    expect(v.safeParse(inspectionSchema, rawInspection()).success).toBe(true);
    expect(v.safeParse(standingSchema, rawStanding()).success).toBe(true);
  });

  it("reject a broken shape and name the path", async () => {
    const broken = structuredClone(rawInspection()) as { entries: { address?: unknown }[] };
    broken.entries[3] = { ...broken.entries[3], address: 7 };
    const parsed = v.safeParse(inspectionSchema, broken);
    expect(parsed.success).toBe(false);
    const load = inspectionLoader(async () => json(broken));
    await expect(load()).rejects.toThrow(/entries\.3\.address/);
    await expect(inspectionLoader(async () => json({ ...(rawInspection() as object), schema: 3 }))()).rejects.toThrow(
      DataError,
    );
    await expect(standingLoader(async () => json({ totals: {} }))()).rejects.toThrow(/\/api\/standing/);
  });

  it("derive per-kind field checks from the document's own ontology", () => {
    expect(fieldIssues(inspection())).toEqual([]);
    const broken = structuredClone(inspection());
    const actor = broken.entries.find((entry) => entry.kind === "actor");
    if (!actor) throw new Error("fixture has no actor");
    (actor.fields as Record<string, unknown>).nature = "robot";
    expect(fieldIssues(broken)).toEqual([`${actor.address}: nature`]);
  });
});
