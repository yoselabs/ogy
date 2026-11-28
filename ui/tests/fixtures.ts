import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as v from "valibot";
import { type Inspection, inspectionSchema } from "../src/contracts/inspection";
import { type Standing, standingSchema } from "../src/contracts/standing";

// The documents the server sent for tests/fixtures/tool-library (kept equal by tests/test_ui_fixtures.py).
const read = (name: string): unknown =>
  JSON.parse(readFileSync(join(dirname(fileURLToPath(import.meta.url)), "fixtures", name), "utf8"));

export const rawInspection = (): unknown => read("tool-library.inspection.json");
export const rawStanding = (): unknown => read("tool-library.standing.json");
export const inspection = (): Inspection => v.parse(inspectionSchema, rawInspection());
export const standing = (): Standing => v.parse(standingSchema, rawStanding());
