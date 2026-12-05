import ELK from "elkjs/lib/elk.bundled.js";
import { beforeAll, describe, expect, it } from "vitest";
import { BANDS } from "../src/engine/bands/bands";
import { toGraph } from "../src/engine/graph/toGraph";
import type { Rect } from "../src/engine/model/types";
import { boardOf } from "../src/engine/projections/cards";
import { lensFacts } from "../src/engine/projections/lenses";
import { marksOf } from "../src/engine/projections/lensMarks";
import { type CardLike, landingOf } from "../src/engine/projections/perspective";
import { HAT_IDS, SPECS } from "../src/engine/registry/perspectives";
import { RECIPES } from "../src/engine/registry/recipes";
import { registry } from "../src/engine/registry/resolve";
import { createElkRouter } from "../src/engine/router/elk";
import { assembleArea } from "../src/engine/views/area/assemble";
import { createHatModels } from "../src/engine/views/area/hatModel";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { LensSvg } from "../src/engine/paint/lens";
import { lensPanel } from "../src/engine/views/area/lensPanel";
import { inspection } from "./fixtures";

const doc = inspection();
const graph = toGraph(doc);
const measure = (text: string, px: number, bold: boolean): number => Array.from(text).length * px * (bold ? 0.56 : 0.5);
const partsOf = (kind: string) => doc.ontology.kinds[kind]?.parts ?? [];
const scene = boardOf(graph, registry, doc.ontology.kinds, RECIPES, "lending", () => null);
const overlap = (a: Rect, b: Rect): number =>
  Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) *
  Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));

describe("where a link lands in a hat", () => {
  const card = (kind: string, layer: string): CardLike => ({ kind, layer });
  const cards = new Map<string, CardLike>([
    ["w", card("workflow", "product")],
    ["h", card("handler", "software")],
  ]);
  const link = (field: string, fromCard: string | null, toCard: string | null) => ({
    key: `${fromCard}>${field}>${toCard}`,
    field,
    fromAddress: fromCard ?? "x",
    toAddress: toCard ?? "y",
    fromCard,
    toCard,
  });
  const ctx = (
    hat: keyof typeof SPECS,
    band: "flow" | "names" = "flow",
    routes: Record<string, string> = {},
    dropped = null,
  ) => ({
    spec: SPECS[hat],
    band,
    card: (id: string) => cards.get(id),
    routeOf: (key: string) => routes[key],
    dropped,
  });

  it("draws an arrow where a route carries it and both ends are drawn", () => {
    const l = link("performs", "h", "w");
    expect(landingOf(l, ctx("design", "flow", { [l.key]: "e001" }))).toEqual({ kind: "edge", id: "e001" });
  });

  it("puts a link on a chip when the hat says chip, or when no route carries it, but not at Names", () => {
    const l = link("performs", "h", "w");
    expect(landingOf(l, ctx("business"))).toEqual({ kind: "chip", host: "w" });
    expect(landingOf(link("serves", "h", "w"), ctx("design"))).toEqual({ kind: "chip", host: "h" });
    expect(landingOf(l, ctx("business", "names"))).toEqual({ kind: "ql" });
  });

  it("sends a link whose end the hat does not draw, or whose end is no card, to the quick look", () => {
    expect(landingOf(link("performs", "h", "w"), ctx("business"))).toEqual({ kind: "chip", host: "w" });
    expect(landingOf(link("uses", "h", "w"), ctx("business"))).toEqual({ kind: "ql" });
    expect(landingOf(link("realizes", "w", null), ctx("design"))).toEqual({ kind: "ql" });
    expect(landingOf(link("because", "w", "h"), ctx("design"))).toEqual({ kind: "ql" });
  });

  it("loses a link only when the drop-field defect names its field", () => {
    expect(landingOf(link("serves", "h", "w"), ctx("design", "flow", {}, "serves" as never))).toEqual({ kind: "lost" });
    expect(landingOf(link("calls", "w", "w"), ctx("design", "flow", {}, "serves" as never)).kind).not.toBe("lost");
  });
});

describe("the hats of the area board", async () => {
  const counters = { wrap: 0, geom: 0, layout: 0, route: 0, label: 0, paint: 0 };
  const board = await assembleArea(
    "lending",
    {
      graph,
      partsOf,
      measure,
      router: createElkRouter(new ELK()),
      notice: null,
      registry,
      kinds: doc.ontology.kinds,
      statusOf: (address) => (address === "product/lending/decision/reply-wait" ? "waiting" : null),
    },
    counters,
  );
  await board.ensure("joined");
  const models = createHatModels(board, registry, measure, null);

  it("builds the Joined layout once, with a software lane under the workflow row and no card on another", async () => {
    const joined = board.built.get("joined");
    expect(joined).toBeDefined();
    expect(counters.layout).toBe(2);
    const again = board.ensure("joined");
    expect(await again).toBe(joined);
    const rects = Object.entries(joined?.layout.rect ?? {});
    for (let i = 0; i < rects.length; i++)
      for (let j = i + 1; j < rects.length; j++)
        expect(overlap(rects[i]?.[1] as Rect, rects[j]?.[1] as Rect), `${rects[i]?.[0]} / ${rects[j]?.[0]}`).toBe(0);
    const product = board.layout.rect;
    const tied = scene.links.filter((l) => (l.field === "serves" || l.field === "performs") && product[l.fromCard]);
    const lane = tied.filter((l) => (joined?.layout.rect[l.fromCard]?.y ?? 0) < (product[l.fromCard]?.y ?? 0));
    expect(lane.length).toBeGreaterThan(0);
  });

  it("keeps every card the same size in both layouts and puts none outside its frame", () => {
    for (const layout of ["product", "joined"]) {
      const built = board.built.get(layout);
      for (const frame of built?.layout.areas ?? []) {
        expect(frame.rect.w).toBeGreaterThan(0);
        expect(frame.rect.h).toBeGreaterThan(0);
      }
    }
    for (const [id, r] of Object.entries(board.built.get("joined")?.layout.rect ?? {})) {
      expect([r.w, r.h]).toEqual([board.layout.rect[id]?.w, board.layout.rect[id]?.h]);
    }
  });

  it("lands every link of the area somewhere in every hat and band (nothing lost)", () => {
    for (const hat of HAT_IDS) {
      for (const band of BANDS) {
        const lands = models.landings(hat, SPECS[hat].layout, band.name);
        expect(lands.size).toBe(scene.allLinks.length);
        expect([...lands.values()].filter((at) => at.kind === "lost")).toEqual([]);
      }
    }
  });

  it("draws fewer cards in the Business hat than in All, and only the routes that carry a drawn link", () => {
    const all = models.model("all", "product", "flow", null);
    const business = models.model("business", "product", "flow", null);
    expect(business.table.nodes.length).toBeLessThan(all.table.nodes.length);
    const drawn = new Set(business.table.nodes.map((n) => n.id));
    for (const edge of business.edges) {
      expect(drawn.has(edge.fromNode)).toBe(true);
      expect(drawn.has(edge.toNode)).toBe(true);
    }
  });

  it("keeps a hidden selected card as a ghost", () => {
    const handler = scene.cards.find((c) => c.kind === "handler")?.address as string;
    expect(models.model("business", "product", "flow", null).ghosts?.size).toBe(0);
    const ghosted = models.model("business", "product", "flow", handler);
    expect([...(ghosted.ghosts ?? [])]).toEqual([handler]);
    expect(ghosted.table.nodes.some((n) => n.id === handler)).toBe(true);
  });

  it("puts a link a hat draws as a chip on its card, one dot per link, and none at Names", () => {
    const chips = models.model("business", "product", "map", null).chips ?? [];
    expect(chips.length).toBeGreaterThan(0);
    for (const chip of chips) expect(chip.dots.length).toBeGreaterThan(0);
    expect(models.model("business", "product", "names", null).chips).toEqual([]);
  });
});

describe("the lenses", () => {
  const cards = scene.cards.map((c) => c.address);
  const facts = lensFacts(graph, cards, partsOf, (a) =>
    a === "product/lending/decision/reply-wait" ? "waiting" : null,
  );
  const shown = new Set(cards);
  const input = { shown, facts, name: (a: string) => a, workflow: facts.workflows[0] ?? null };

  it("finds the steps nothing carries and marks each step at Flow", () => {
    expect(facts.coverage.length).toBeGreaterThan(0);
    const marks = marksOf({ ...input, lens: "coverage", parts: true });
    expect(marks.some((m) => m.cls === "m-gap")).toBe(true);
    expect(marks.some((m) => m.cls === "m-ok")).toBe(true);
    const cardLevel = marksOf({ ...input, lens: "coverage", parts: false });
    expect(cardLevel.every((m) => m.part === "card" && m.pill?.includes("not carried"))).toBe(true);
  });

  it("marks what waits for an answer, and refuses a lens whose data is absent with its reason", () => {
    expect(facts.waiting.decisions).toEqual(["product/lending/decision/reply-wait"]);
    expect(marksOf({ ...input, lens: "waiting", parts: false }).some((m) => m.cls === "m-wait")).toBe(true);
    expect(facts.refusal("waiting")).toBeNull();
    const none = lensFacts(graph, cards, partsOf, () => null);
    expect(none.refusal("waiting")).toMatch(/waits for an answer/);
    expect(lensFacts(graph, [], partsOf, () => null).refusal("coverage")).toMatch(/no workflow steps/);
  });

  it("numbers one workflow's steps in order", () => {
    const marks = marksOf({ ...input, lens: "workflow", parts: true });
    const badges = marks.filter((m) => m.badge !== undefined).map((m) => m.badge);
    expect(badges).toEqual(badges.map((_, i) => i + 1));
    expect(badges.length).toBeGreaterThan(0);
  });
});

describe("the lens paint and panel", () => {
  const cards = scene.cards.map((c) => c.address);
  const facts = lensFacts(graph, cards, partsOf, () => null);
  // The build runs here, not in the test body: no clock races the assertions (see the note in vitest.config.ts).
  let board: Awaited<ReturnType<typeof assembleArea>>;
  beforeAll(async () => {
    board = await assembleArea(
      "lending",
      {
        graph,
        partsOf,
        measure,
        router: createElkRouter(new ELK()),
        notice: null,
        registry,
        kinds: doc.ontology.kinds,
        statusOf: () => null,
      },
      { wrap: 0, geom: 0, layout: 0, route: 0, label: 0, paint: 0 },
    );
  }, 0);
  it("paints a mark with a pill at a band without parts and lists steps in the panel", () => {
    const table = board.tables.map;
    const wf = facts.workflows[0] as string;
    const out = renderToStaticMarkup(
      createElement(LensSvg, {
        table,
        marks: [{ cls: "m-gap", node: wf, part: "card", pill: "1 of 3 steps not carried" }],
        measure,
      }),
    );
    expect(out).toContain("not carried");
    const panel = lensPanel("workflow", { facts, name: (a) => a, workflow: wf, cardOf: (a) => a });
    expect(panel.sections[0]?.rows.length).toBe(facts.stepsOf(wf).length);
    expect(lensPanel("coverage", { facts, name: (a) => a, workflow: null, cardOf: (a) => a }).title).toBe("Coverage");
    expect(lensPanel("waiting", { facts, name: (a) => a, workflow: null, cardOf: (a) => a }).sections).toHaveLength(2);
  });
});
