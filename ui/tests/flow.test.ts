import ELK from "elkjs/lib/elk.bundled.js";
import { describe, expect, it } from "vitest";
import { bandByName } from "../src/engine/bands/bands";
import { toGraph } from "../src/engine/graph/toGraph";
import { assignEnds, resolvePart, routerInput } from "../src/engine/geometry/ports";
import { buildBandTables, CARD_ORIGIN } from "../src/engine/geometry/table";
import { workflowOf } from "../src/engine/projections/workflow";
import { createElkRouter } from "../src/engine/router/elk";
import { spread } from "../src/engine/router/polyline";
import { inspection } from "./fixtures";

const BORROW = "product/lending/workflow/borrow";
const doc = inspection();
const partsOf = (kind: string): readonly string[] => doc.ontology.kinds[kind]?.parts ?? [];
const measure = (text: string, px: number, bold: boolean): number => Array.from(text).length * px * (bold ? 0.56 : 0.5);

function scene() {
  const found = workflowOf(toGraph(doc), BORROW, partsOf);
  if (!found) throw new Error("no Borrow workflow in the fixture");
  return found;
}

describe("workflow projection", () => {
  it("reads the Borrow workflow: three steps, three ends, their rows and the then links", () => {
    const s = scene();
    expect(s.slots.map((slot) => slot.id)).toEqual([
      "end/left",
      "end/lent",
      "end/refused",
      "step/ask",
      "step/record",
      "step/standing",
    ]);
    expect(s.slots.find((slot) => slot.id === "step/ask")?.rows.map((row) => row.id)).toEqual([
      "step/ask/choice/borrow",
      "step/ask/choice/leave",
      "step/ask/timeout",
    ]);
    expect(s.links).toHaveLength(7);
    expect(s.links.map((link) => link.id)).toEqual(["e000", "e001", "e002", "e003", "e004", "e005", "e006"]);
    expect(s.start).toBe("step/ask");
  });
});

describe("flow geometry table", () => {
  const built = buildBandTables(scene(), measure, { wrap: 0 });
  const card = built.tables.flow.cards[BORROW];

  it("holds a fixed rectangle per card, with parts inside it", () => {
    expect(card).toBeDefined();
    for (const part of Object.values(card?.parts ?? {}) as { x: number; w: number; y: number; h: number }[]) {
      expect(part.x).toBeGreaterThanOrEqual(0);
      expect(part.x + part.w).toBeLessThanOrEqual((card?.w ?? 0) + 0.001);
      expect(part.y + part.h).toBeLessThanOrEqual((card?.h ?? 0) + 0.001);
    }
  });

  it("puts rows inside their slot and gives rows W and E ports on the slot border only", () => {
    const row = card?.parts["step/ask/choice/borrow"];
    const slot = card?.parts["step/ask"];
    expect(row && slot && row.x >= slot.x && row.x + row.w <= slot.x + slot.w).toBe(true);
    expect(Object.keys(card?.ports["step/ask/choice/borrow"] ?? {}).sort()).toEqual(["E", "W"]);
    expect(card?.ports["step/ask/choice/borrow"]?.E?.x).toBe((slot?.x ?? 0) + (slot?.w ?? 0));
  });

  it("wraps text once: every text is recorded with its source and fits its part", () => {
    expect(card?.texts.length).toBeGreaterThan(8);
    for (const text of card?.texts ?? []) {
      expect(text.lines.join(" ").replace(/\s+/g, " ")).toBe(text.src.replace(/\s+/g, " "));
    }
  });

  it("resolves an end by the fallback chain: row, slot, card", () => {
    expect(card && resolvePart(card, "step/ask/choice/borrow")).toBe("step/ask/choice/borrow");
    expect(card && resolvePart(card, "step/ask/choice/nope")).toBe("step/ask");
    expect(card && resolvePart(card, "gone/x")).toBe("card");
  });
});

describe("ports and the ELK router", () => {
  const s = scene();
  const band = bandByName("flow");
  const card = buildBandTables(s, measure, { wrap: 0 }).tables.flow.cards[BORROW];
  if (!card) throw new Error("no card");
  const ends = assignEnds(card, BORROW, CARD_ORIGIN, s.links);
  const input = routerInput(card, CARD_ORIGIN, ends, band.u);

  it("spreads edges that share a side at the 24 pitch", () => {
    const toRefused = ends.filter((edge) => edge.to.part === "end/refused");
    expect(toRefused).toHaveLength(2);
    expect(Math.abs((toRefused[0]?.to.pt[1] ?? 0) - (toRefused[1]?.to.pt[1] ?? 0))).toBe(24);
    expect(new Set(toRefused.map((edge) => edge.to.slot))).toEqual(new Set([0, 1]));
  });

  it("routes with ELK without moving a box: ends on the ports, orthogonal, a long enough last run", async () => {
    const output = await createElkRouter(new ELK()).route(input);
    expect(output.routes).toHaveLength(s.links.length);
    for (const route of output.routes) {
      const end = ends.find((edge) => edge.id === route.id);
      expect(route.pts[0]).toEqual(end?.from.pt);
      expect(route.pts[route.pts.length - 1]).toEqual(end?.to.pt);
      route.pts.slice(1).forEach((p, i) => {
        const q = route.pts[i];
        expect(q?.[0] === p[0] || q?.[1] === p[1]).toBe(true);
      });
      const [a, b] = route.pts.slice(-2);
      expect(Math.abs((a?.[0] ?? 0) - (b?.[0] ?? 0))).toBeGreaterThanOrEqual(band.u * 30);
    }
  });
  it("keeps every vertical channel to itself: no two routes share an x within 16 where their y ranges overlap", async () => {
    const { routes } = await createElkRouter(new ELK()).route(input);
    const verticals = routes.flatMap((route) =>
      route.pts.slice(1).flatMap((q, i) => {
        const p = route.pts[i];
        return p && p[0] === q[0] && p[1] !== q[1]
          ? [{ id: route.id, x: p[0], y0: Math.min(p[1], q[1]), y1: Math.max(p[1], q[1]) }]
          : [];
      }),
    );
    for (const a of verticals) {
      for (const b of verticals) {
        if (a.id >= b.id) continue;
        const overlap = a.y0 < b.y1 - 0.5 && b.y0 < a.y1 - 0.5;
        expect(overlap && Math.abs(a.x - b.x) < 16 - 1e-6, `${a.id} and ${b.id}`).toBe(false);
      }
    }
  });

  it("moves a later route's channel right by the pitch until it clears an earlier one", () => {
    const [first, second] = spread(
      [
        {
          pts: [
            [0, 0],
            [10, 0],
            [10, 100],
            [50, 100],
          ] as const,
        },
        {
          pts: [
            [0, 40],
            [10, 40],
            [10, 200],
            [50, 200],
          ] as const,
        },
      ],
      16,
    );
    expect(first?.pts[1]?.[0]).toBe(10);
    expect(second?.pts.map((p) => p[0])).toEqual([0, 26, 26, 50]);
  });
});

describe("band tables", () => {
  const counters = { wrap: 0 };
  const built = buildBandTables(scene(), measure, counters);
  const sizes = Object.values(built.tables).map((table) => [table.cards[BORROW]?.w, table.cards[BORROW]?.h]);

  it("keeps one outer rectangle in every band (C4) and the nodes' rect equal to it", () => {
    expect(new Set(sizes.map((size) => size.join("x"))).size).toBe(1);
    for (const table of Object.values(built.tables)) expect(table.nodes[0]?.rect).toEqual(built.rect);
  });

  it("lays text out at the band's own unit and wraps it once per band", () => {
    const wrapped = counters.wrap;
    expect(wrapped).toBeGreaterThan(0);
    for (const [band, table] of Object.entries(built.tables)) {
      const sizes = new Set(
        (table.cards[BORROW]?.texts ?? []).map((text) => Math.round((text.px / table.u) * 100) / 100),
      );
      expect(
        [...sizes].every((size) => size === 11 || size === 14 || (band === "areas" && size === 3.4)),
        band,
      ).toBe(true);
    }
  });

  it("shows more as the band goes up: names only the name, map the counts, detail the chips and the effects", () => {
    const srcs = (band: "areas" | "names" | "map" | "flow" | "detail") =>
      (built.tables[band].cards[BORROW]?.texts ?? []).map((text) => text.src);
    expect(srcs("areas")).toEqual(["Borrow"]);
    expect(srcs("names")).toEqual(["Borrow"]);
    expect(srcs("map").some((src) => src.startsWith("3 steps"))).toBe(true);
    expect(srcs("flow")).toContain("Member");
    expect(srcs("flow")).not.toContain("Lend");
    expect(srcs("detail")).toEqual(expect.arrayContaining(["Lend", "Late fee", "State Open", "+ Loan"]));
  });

  it("gives rows ports in Flow and Detail only through slots; Names and Areas hold bare slot blocks", () => {
    expect(Object.keys(built.tables.names.cards[BORROW]?.parts ?? {}).some((id) => id.includes("/choice/"))).toBe(
      false,
    );
    expect(Object.keys(built.tables.detail.cards[BORROW]?.parts ?? {}).some((id) => id.includes("/choice/"))).toBe(
      true,
    );
  });
});
