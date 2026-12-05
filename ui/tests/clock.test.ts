import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";

/**
 * What the engine lays out must not depend on how fast the machine is: a decision (a budget, a timeout, a retry) read off the
 * clock makes the same board route differently under load or coverage. A clock may only be read to MEASURE, and each such
 * place is listed here with its reason.
 */
const ENGINE = join(__dirname, "..", "src", "engine");
const CLOCK = /\b(performance\.now|Date\.now|new Date)\s*\(/;

const MEASUREMENT_ONLY: Record<string, { count: number; reason: string }> = {
  "views/area/assemble.ts": { count: 2, reason: "stats.routeMs: how long the build took, reported, never read back" },
  "views/area/board.ts": { count: 2, reason: "data-boot-ms attribute: how long the boot took, for the page to show" },
};

const files = (dir: string): string[] =>
  readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? files(path) : /\.tsx?$/.test(name) ? [path] : [];
  });

describe("the engine reads no clock to decide anything", () => {
  const found = new Map<string, number>();
  for (const path of files(ENGINE)) {
    const n = readFileSync(path, "utf8")
      .split("\n")
      .filter((line) => !line.trim().startsWith("//") && !line.trim().startsWith("*") && CLOCK.test(line)).length;
    if (n > 0) found.set(relative(ENGINE, path), n);
  }

  it("uses performance.now / Date.now only where listed as measurement", () => {
    const actual = Object.fromEntries(found);
    const allowed = Object.fromEntries(Object.entries(MEASUREMENT_ONLY).map(([k, v]) => [k, v.count]));
    expect(actual).toEqual(allowed);
  });

  it("keeps the router (the layout's decisions) clock-free", () => {
    expect([...found.keys()].filter((f) => f.startsWith("router/"))).toEqual([]);
  });
});
