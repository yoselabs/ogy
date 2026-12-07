import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import ELK from "elkjs/lib/elk.bundled.js";
import { beforeAll, describe, expect, it, vi } from "vitest";
import { toGraph } from "../src/engine/graph/toGraph";
import { createElkRouter } from "../src/engine/router/elk";
import { registry } from "../src/engine/registry/resolve";
import { assembleArea } from "../src/engine/views/area/assemble";
import { inspection } from "./fixtures";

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

describe("a whole area board is the same under any clock", () => {
  const doc = inspection();
  const graph = toGraph(doc);
  const measure = (text: string, px: number, bold: boolean): number =>
    Array.from(text).length * px * (bold ? 0.56 : 0.5);
  const build = async () => {
    const board = await assembleArea(
      "lending",
      {
        graph,
        partsOf: (kind: string) => doc.ontology.kinds[kind]?.parts ?? [],
        measure,
        router: createElkRouter(new ELK()),
        notice: null,
        registry,
        kinds: doc.ontology.kinds,
        statusOf: () => null,
      },
      { wrap: 0, geom: 0, layout: 0, route: 0, label: 0, paint: 0 },
    );
    await board.warm();
    const { routeMs: _timing, ...stats } = board.stats;
    return { stats, tables: board.tables, cards: board.scene.cards };
  };
  let runs: Awaited<ReturnType<typeof build>>[] = [];
  beforeAll(async () => {
    const real = await build();
    let t = 0;
    const perf = vi.spyOn(performance, "now").mockImplementation(() => (t += 1e9));
    const date = vi.spyOn(Date, "now").mockImplementation(() => (t += 1e12));
    let leaping: Awaited<ReturnType<typeof build>>;
    let frozen: Awaited<ReturnType<typeof build>>;
    try {
      leaping = await build();
      perf.mockImplementation(() => 0);
      date.mockImplementation(() => 0);
      frozen = await build();
    } finally {
      perf.mockRestore();
      date.mockRestore();
    }
    runs = [real, leaping, frozen];
  }, 0);

  it("routes the lending board alike with the real clock, one that leaps and one that is frozen", () => {
    const [real, leaping, frozen] = runs as [(typeof runs)[0], (typeof runs)[0], (typeof runs)[0]];
    expect(real.stats.fallbacks).toBe(0);
    expect(leaping).toEqual(real);
    expect(frozen).toEqual(real);
  });
});
