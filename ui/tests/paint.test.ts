import { describe, expect, it } from "vitest";
import { bandByName, bandOf } from "../src/engine/bands/bands";
import { assignEnds, routerInput } from "../src/engine/geometry/ports";
import { buildBandTables, CARD_ORIGIN } from "../src/engine/geometry/table";
import type { Pt, RouterInput, RouterOutput } from "../src/engine/model/types";
import { shapeOf } from "../src/engine/paint/path";
import { paintScene } from "../src/engine/paint/scene";
import { workflowOf } from "../src/engine/projections/workflow";
import { toGraph } from "../src/engine/graph/toGraph";
import { withHops } from "../src/engine/router/polyline";
import type { Router } from "../src/engine/router/types";
import { createWorkerRouter, type WorkerLike } from "../src/engine/router/workerRouter";
import { inspection } from "./fixtures";

const BORROW = "product/lending/workflow/borrow";
const doc = inspection();
const measure = (text: string, px: number, bold: boolean): number => Array.from(text).length * px * (bold ? 0.56 : 0.5);

/** A router that only draws an elbow between the two ports: it proves paint depends on the interface, not on ELK. */
const elbow: Router = {
  async route(input: RouterInput): Promise<RouterOutput> {
    const port = new Map(input.boxes.flatMap((box) => box.ports.map((p) => [p.id, p] as const)));
    return {
      routes: withHops(
        input.edges.map((edge) => {
          const a = port.get(edge.from);
          const b = port.get(edge.to);
          if (!a || !b) throw new Error("fake router: unknown port");
          const mid = (a.x + b.x) / 2;
          const pts: Pt[] = [
            [a.x, a.y],
            [mid, a.y],
            [mid, b.y],
            [b.x, b.y],
          ];
          return { id: edge.id, pts };
        }),
      ),
    };
  },
};

/** Lit templates keep their strings and values apart: put them back together to read what paint emits. */
function flatten(value: unknown): string {
  if (Array.isArray(value)) return value.map(flatten).join("");
  if (value && typeof value === "object" && "strings" in value && "values" in value) {
    const { strings, values } = value as { strings: readonly string[]; values: readonly unknown[] };
    return strings.map((chunk, i) => chunk + (i < values.length ? flatten(values[i]) : "")).join("");
  }
  return typeof value === "symbol" || value === undefined || value === null ? "" : String(value);
}

async function painted() {
  const scene = workflowOf(toGraph(doc), BORROW, (kind) => doc.ontology.kinds[kind]?.parts ?? []);
  if (!scene) throw new Error("no Borrow workflow");
  const table = buildBandTables(scene, measure, { wrap: 0 }).tables.flow;
  const band = bandByName("flow");
  const card = table.cards[BORROW];
  if (!card) throw new Error("no card");
  const ends = assignEnds(card, BORROW, CARD_ORIGIN, scene.links);
  const output = await elbow.route(routerInput(card, CARD_ORIGIN, ends, band.u));
  return { markup: flatten(paintScene({ table, ends, routes: output.routes })), ends, table, output };
}

describe("paint reads the tables", () => {
  it("draws every card part, text and arrow of the tables, with the contract's data attributes", async () => {
    const { markup, ends, table } = await painted();
    const card = table.cards[BORROW];
    expect(markup).toContain(`class="card frame tone-behaviour" data-node=${BORROW} data-kind=workflow`);
    for (const id of Object.keys(card?.parts ?? {})) {
      if (id !== "card") expect(markup).toContain(`data-part=${id} `);
    }
    expect(markup.match(/class="txt /g)?.length).toBe(card?.texts.length);
    for (const edge of ends) {
      expect(markup).toContain(`data-edge=${edge.id} data-from=${edge.fromAddress} data-to=${edge.toAddress}`);
    }
    expect(markup.match(/class="port"/g)).toHaveLength(ends.length * 2);
  });

  it("emits no style attribute and no inline colour (the CSP forbids both)", async () => {
    const { markup } = await painted();
    expect(markup).not.toMatch(/\sstyle=/);
    expect(markup).not.toMatch(/fill="#|stroke="#|rgb\(/);
  });

  it("draws the head as a closed triangle whose first point is the tip, 10u long", async () => {
    const { ends, output, table } = await painted();
    const route = output.routes[0];
    const shape = shapeOf(route?.pts ?? [], route?.hops ?? [], table.u);
    expect(shape.head).toMatch(/^M [\d. ]+ L [\d. -]+ L [\d. -]+ Z$/);
    expect(shape.tip).toEqual(ends[0]?.to.pt);
    expect(Math.hypot(shape.tip[0] - shape.base[0], shape.tip[1] - shape.base[1])).toBeCloseTo(10 * table.u, 1);
  });

  it("puts a hop arc on the horizontal segment that crosses another edge", () => {
    const [first, second] = withHops([
      {
        id: "a",
        pts: [
          [0, 50],
          [100, 50],
        ],
      },
      {
        id: "b",
        pts: [
          [50, 0],
          [50, 100],
        ],
      },
    ]);
    expect(first?.hops).toEqual([{ seg: 0, at: [50, 50], over: "b" }]);
    expect(second?.hops).toEqual([]);
    const shape = shapeOf(
      [
        [0, 50],
        [100, 50],
      ],
      first?.hops ?? [],
      1,
    );
    expect(shape.shaft).toContain(" A 6 6 0 0 1 ");
  });
});

describe("the router interface", () => {
  it("answers a request through a worker proxy, matched by id, and rejects on a worker error", async () => {
    let post: ((message: { id: number; input: RouterInput }) => void) | null = null;
    const worker: WorkerLike = {
      onmessage: null,
      onerror: null,
      postMessage(message) {
        post?.(message);
      },
    };
    const router = createWorkerRouter(worker);
    const input: RouterInput = {
      boxes: [],
      edges: [],
      stub: 0,
      bounds: { x: 0, y: 0, w: 1, h: 1 },
      lane: { first: 1, pitch: 1 },
    };
    post = (message) => worker.onmessage?.({ data: { id: message.id, output: { routes: [] } } } as MessageEvent);
    await expect(router.route(input)).resolves.toEqual({ routes: [] });
    post = (message) => worker.onmessage?.({ data: { id: message.id, error: "boom" } } as MessageEvent);
    await expect(router.route(input)).rejects.toThrow("boom");
    post = () => worker.onerror?.({ message: "dead" } as ErrorEvent);
    await expect(router.route(input)).rejects.toThrow("dead");
  });
});

describe("bands", () => {
  it("holds a band until the scale is 5 percent past its edge, in both directions", () => {
    expect(bandOf(0.74).name).toBe("map");
    expect(bandOf(0.75).name).toBe("flow");
    expect(bandOf(0.78, "map").name).toBe("map");
    expect(bandOf(0.79, "map").name).toBe("flow");
    expect(bandOf(0.72, "flow").name).toBe("flow");
    expect(bandOf(0.71, "flow").name).toBe("map");
  });
});
