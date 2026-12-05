import { beforeAll, describe, expect, it, vi } from "vitest";
import { toGraph } from "../src/engine/graph/toGraph";
import type { RouterBox, RouterInput } from "../src/engine/model/types";
import { overview } from "../src/engine/projections/overview";
import { lensFacts } from "../src/engine/projections/lenses";
import { EVERY_AREA, boardOf } from "../src/engine/projections/cards";
import { RECIPES } from "../src/engine/registry/recipes";
import { registry } from "../src/engine/registry/resolve";
import { createGridRouter } from "../src/engine/router/grid";
import { createGridPool, type GridWorkerLike } from "../src/engine/router/gridPool";
import type { GridReply, GridRequest } from "../src/engine/router/gridWorker";
import { findHops } from "../src/engine/router/hops";
import { Heap } from "../src/engine/router/heap";
import { assembleArea } from "../src/engine/views/area/assemble";
import { inspection, standing } from "./fixtures";

const doc = inspection();
const graph = toGraph(doc);
const measure = (text: string, px: number, bold: boolean): number => Array.from(text).length * px * (bold ? 0.56 : 0.5);
const partsOf = (kind: string) => doc.ontology.kinds[kind]?.parts ?? [];
const counters = () => ({ wrap: 0, geom: 0, layout: 0, route: 0, label: 0, paint: 0 });

describe("the heap", () => {
  it("pops in order of priority and grows past its first size", () => {
    const heap = new Heap();
    const values = Array.from({ length: 3000 }, (_, i) => ((i * 7919) % 3001) + 0.5);
    for (const [i, value] of values.entries()) heap.push(value, i);
    const out: number[] = [];
    while (heap.size > 0) {
      heap.pop();
      out.push(heap.top);
    }
    expect(out).toEqual([...values].sort((a, b) => a - b));
  });
});

/** A worker that answers every request with a one-point route per edge and counts what it was asked. */
function fakeWorker(fail = false): GridWorkerLike & { asked: number } {
  const worker: GridWorkerLike & { asked: number } = {
    asked: 0,
    onmessage: null,
    onerror: null,
    postMessage(message: GridRequest) {
      worker.asked += 1;
      queueMicrotask(() => {
        const reply: GridReply = fail
          ? { id: message.id, error: "no" }
          : {
              id: message.id,
              output: { routes: message.input.edges.map((e) => ({ id: e.id, pts: [], hops: [] })) },
              stats: { routes: message.input.edges.length, fallbacks: 1, failed: [`e${message.id}`] },
            };
        worker.onmessage?.({ data: reply } as MessageEvent<GridReply>);
      });
    },
  };
  return worker;
}

const request = (edges: number): RouterInput => ({
  boxes: [],
  edges: Array.from({ length: edges }, (_, i) => ({ id: `e${i}`, from: "a", to: "b" })),
  bounds: { x: 0, y: 0, w: 10, h: 10 },
  stub: 10,
  lane: { first: 0, pitch: 0 },
});

describe("the grid worker pool", () => {
  it("spreads requests over the workers, matches answers by id and adds the counters to the stats", async () => {
    const workers = [fakeWorker(), fakeWorker(), fakeWorker()];
    let at = 0;
    const pool = createGridPool(() => workers[at++] as GridWorkerLike, 3);
    const stats = { routes: 0, fallbacks: 0, failed: [] as string[] };
    const router = pool.router(stats);
    const outs = await Promise.all([router.route(request(2)), router.route(request(3)), router.route(request(1))]);
    expect(outs.map((o) => o.routes.length)).toEqual([2, 3, 1]);
    expect(workers.map((w) => w.asked)).toEqual([1, 1, 1]);
    expect(stats.routes).toBe(6);
    expect(stats.fallbacks).toBe(3);
    expect(stats.failed).toHaveLength(3);
  });

  it("rejects a request the worker answers with an error, and the ones a worker error leaves open", async () => {
    const bad = fakeWorker(true);
    const pool = createGridPool(() => bad, 1);
    await expect(pool.router().route(request(1))).rejects.toThrow("no");
    const silent: GridWorkerLike = { onmessage: null, onerror: null, postMessage: () => undefined };
    const lost = createGridPool(() => silent, 1);
    const open = lost.router().route(request(1));
    silent.onerror?.({ message: "boom" } as ErrorEvent);
    await expect(open).rejects.toThrow("boom");
  });
});

describe("the grid router on a board too large to search whole", () => {
  /** A row of boxes with one port each, so the grid has many lines: the search runs in windows, long routes greedily. */
  function wide(count: number): RouterInput {
    const boxes: RouterBox[] = Array.from({ length: count }, (_, i) => ({
      id: `b${i}`,
      x: i * 90,
      y: (i % 40) * 60,
      w: 50,
      h: 30,
      ports: [
        { id: `p${i}`, x: i * 90 + 50, y: (i % 40) * 60 + 15, side: "E" },
        { id: `q${i}`, x: i * 90, y: (i % 40) * 60 + 15, side: "W" },
      ],
    }));
    const edges = Array.from({ length: count - 1 }, (_, i) => ({ id: `e${i}`, from: `p${i}`, to: `q${i + 1}` }));
    edges.push({ id: "long", from: "p0", to: `q${count - 1}` });
    return {
      boxes,
      edges,
      bounds: { x: -50, y: -50, w: count * 90 + 100, h: 2600 },
      stub: 22,
      lane: { first: 10, pitch: 8 },
    };
  }

  const stats = { routes: 0, fallbacks: 0, failed: [] as string[] };
  let out: Awaited<ReturnType<ReturnType<typeof createGridRouter>["route"]>>;
  // The expensive route runs here, not in a timed test body: no clock races the assertions.
  beforeAll(async () => {
    out = await createGridRouter(stats).route(wide(420));
  }, 0);

  it("routes every edge, the long one included", () => {
    expect(out.routes).toHaveLength(420);
    expect(stats.routes).toBe(420);
    expect(stats.fallbacks).toBeLessThanOrEqual(2);
  });

  it("sends the routes still open when its work is spent to the fallback, and says so", async () => {
    const stats = { routes: 0, fallbacks: 0, failed: [] as string[] };
    const out = await createGridRouter(stats, -1).route(wide(60));
    expect(out.routes).toHaveLength(60);
    expect(stats.fallbacks).toBe(60);
    expect(stats.failed).toHaveLength(60);
  });

  it("routes the same with a clock that crawls, one that leaps, and the real one", async () => {
    const run = async () => {
      const stats = { routes: 0, fallbacks: 0, failed: [] as string[] };
      const out = await createGridRouter(stats).route(wide(60));
      return { out, stats };
    };
    const real = await run();
    let t = 0;
    const clock = vi.spyOn(performance, "now");
    clock.mockImplementation(() => (t += 1e9));
    const leaping = await run();
    clock.mockImplementation(() => 0);
    const frozen = await run();
    clock.mockRestore();
    expect(real.stats.fallbacks).toBe(0);
    expect(leaping).toEqual(real);
    expect(frozen).toEqual(real);
  });
});

describe("the hops found by bisection", () => {
  const cross = (x: number, y: number, edge: string, vertical: boolean) => ({
    edge,
    pts: vertical
      ? ([
          [x, y - 100],
          [x, y + 100],
        ] as [number, number][])
      : ([
          [x - 100, y],
          [x + 100, y],
        ] as [number, number][]),
  });

  it("finds every crossing of two different edges, once, and none for one edge", () => {
    const { hops, missed } = findHops([cross(0, 0, "a", false), cross(0, 0, "b", true), cross(500, 0, "c", true)], 1);
    expect(missed).toEqual([]);
    expect(hops.flat()).toHaveLength(1);
    expect(findHops([cross(0, 0, "a", false), cross(0, 0, "a", true)], 1).hops.flat()).toEqual([]);
  });
});

describe("the whole-world board", () => {
  it("holds the cards of every area but the constitution", () => {
    const all = boardOf(graph, registry, doc.ontology.kinds, RECIPES, EVERY_AREA, () => null);
    const some = boardOf(graph, registry, doc.ontology.kinds, RECIPES, "lending", () => null);
    expect(all.cards.length).toBeGreaterThan(some.cards.length);
    expect(all.cards.every((c) => !c.address.startsWith("constitution/"))).toBe(true);
  });
});

describe("a board opened on one band", () => {
  const seen: Record<string, boolean> = {};
  let stats: { routes: number } = { routes: 0 };
  // Every step that routes runs here, not in a timed test body; the test only reads what was seen.
  beforeAll(async () => {
    const deps = {
      graph,
      partsOf,
      measure,
      registry,
      kinds: doc.ontology.kinds,
      statusOf: () => null,
      notice: null,
      router: { route: async () => ({ routes: [] }) },
    };
    const board = await assembleArea("lending", deps, counters(), () => "map");
    seen.mapFirst = board.has("map");
    seen.flowBefore = board.has("flow");
    await board.band("flow");
    seen.flowAfter = board.has("flow");
    await board.warm();
    seen.all = ["areas", "names", "map", "flow", "detail"].every((b) => board.has(b as "map"));
    stats = board.stats;
  }, 0);

  it("routes that band first, the others on ask, and says which it has", () => {
    expect(seen).toEqual({ mapFirst: true, flowBefore: false, flowAfter: true, all: true });
    expect(stats.routes).toBeGreaterThan(0);
  });
});

describe("the overview standing", () => {
  it("counts waiting decisions and work rows per area and links only areas that have cards", () => {
    const summary = overview(
      { version: "v", inspection: doc, standing: standing(), standingNote: null },
      graph,
      registry,
    );
    const lending = summary.areas.find((a) => a.key === "product/lending");
    expect(lending?.cards).toBeGreaterThan(0);
    expect(lending?.waiting).toBe(1);
    expect(lending?.owed).toBeGreaterThan(0);
    const none = overview({ version: "v", inspection: doc, standing: null, standingNote: "x" }, graph, registry);
    expect(none.areas.every((a) => a.waiting === null && a.owed === null)).toBe(true);
  });
});

describe("the waiting lens", () => {
  /** A small graph by hand: decision -> option -> (sets) rule <- (reads) step one; step one -> (then) step two in another card;
   *  step three (a third card) reads step two, which no closure from the rule reaches. */
  const node = (id: string, kind: string, parent: string | null) => ({ id, kind, parent, part: false, area: "a" });
  const nodes = new Map(
    [
      node("d", "decision", null),
      node("d/option/x", "option", "d"),
      node("r", "rule", null),
      node("w1", "workflow", null),
      node("w1/step/one", "step", "w1"),
      node("w2", "workflow", null),
      node("w2/step/two", "step", "w2"),
      node("w2/step/far", "step", "w2"),
    ].map((n) => [n.id, n]),
  );
  const edges = [
    { from: "d/option/x", to: "r", field: "sets" },
    { from: "w1/step/one", to: "r", field: "reads" },
    { from: "w1/step/one", to: "w2/step/two", field: "then" },
  ];
  const fake = {
    nodes,
    edges,
    node: (id: string) => nodes.get(id),
    out: (id: string) => edges.filter((e) => e.from === id),
    in: (id: string) => edges.filter((e) => e.to === id),
  } as unknown as typeof graph;

  it("finds a step through every link that reaches it from what a waiting decision sets, not only a direct reader", () => {
    const facts = lensFacts(fake, [], partsOf, (a) => (a === "d" ? "waiting" : null));
    // step one reads what the option sets (backward); step two is only what step one goes on to (neither closure holds it)
    expect(facts.waiting.steps.map((s) => s.address)).toEqual(["w1/step/one"]);
    expect(facts.waiting.steps.every((s) => s.decision === "d")).toBe(true);
    expect([...facts.waiting.cards].sort()).toEqual(["d", "r", "w1"]);
  });

  it("names no step when nothing waits", () => {
    expect(lensFacts(fake, [], partsOf, () => null).waiting.steps).toEqual([]);
  });
});
