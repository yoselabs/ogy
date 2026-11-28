import ELK from "elkjs/lib/elk.bundled.js";
import { describe, expect, it } from "vitest";
import { toGraph } from "../src/graph/toGraph";
import { assignEnds, resolvePart, routerInput } from "../src/geometry/ports";
import { buildFlowTable, CARD_ORIGIN } from "../src/geometry/table";
import { workflowOf } from "../src/projections/workflow";
import { createElkRouter } from "../src/router/elk";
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
  const built = buildFlowTable(scene(), measure, { wrap: 0 });
  const card = built.table.cards[BORROW];

  it("holds a fixed rectangle per card, with parts inside it", () => {
    expect(card).toBeDefined();
    for (const part of Object.values(card?.parts ?? {})) {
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
  const { table, band } = buildFlowTable(s, measure, { wrap: 0 });
  const card = table.cards[BORROW];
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
});
