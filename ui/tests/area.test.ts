import ELK from "elkjs/lib/elk.bundled.js";
import { describe, expect, it, vi } from "vitest";
import { BANDS } from "../src/engine/bands/bands";
import { borderSide, truePartOf } from "../src/engine/geometry/border";
import { productLayout } from "../src/engine/geometry/layout";
import { buildNoteCard } from "../src/engine/geometry/recipes/note";
import { assignWorldRoutes, type EndSpec, type WorldLink, worldRouterInput } from "../src/engine/geometry/worldPorts";
import { toGraph } from "../src/engine/graph/toGraph";
import type { Pt, RouterInput } from "../src/engine/model/types";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { BoardSvg } from "../src/engine/paint/board";
import { boardOf } from "../src/engine/projections/cards";
import { RECIPES } from "../src/engine/registry/recipes";
import { registry } from "../src/engine/registry/resolve";
import { createElkRouter } from "../src/engine/router/elk";
import { createGridRouter } from "../src/engine/router/grid";
import { assembleArea } from "../src/engine/views/area/assemble";
import { createAreaApi } from "../src/engine/views/area/api";
import { inspection } from "./fixtures";

const doc = inspection();
const graph = toGraph(doc);
const measure = (text: string, px: number, bold: boolean): number => Array.from(text).length * px * (bold ? 0.56 : 0.5);
const partsOf = (kind: string) => doc.ontology.kinds[kind]?.parts ?? [];
const counters = () => ({ wrap: 0, geom: 0, layout: 0, route: 0, label: 0, paint: 0 });
const BORROW = "product/lending/workflow/borrow";

const scene = boardOf(graph, registry, doc.ontology.kinds, RECIPES, "lending", () => null);

describe("the cards of an area", () => {
  it("has one card per parentless entry of the area (not the area, not terms) in both layers", () => {
    expect(scene.layers).toEqual(["product", "software"]);
    expect(scene.cards.length).toBe(38);
    expect(scene.cards.some((card) => card.kind === "area" || card.kind === "term")).toBe(false);
    const kinds = new Set(scene.cards.map((card) => card.kind));
    for (const kind of [
      "workflow",
      "capability",
      "goal",
      "actor",
      "entity",
      "interface",
      "decision",
      "rule",
      "enum",
      "quantity",
      "setting",
    ]) {
      expect(kinds.has(kind)).toBe(true);
    }
  });

  it("gives every card lines per band, cumulative, and marks a kind without a recipe", () => {
    const goal = scene.cards.find((card) => card.kind === "goal");
    expect(goal?.lines.flow.length).toBeGreaterThanOrEqual(goal?.lines.map.length ?? 0);
    expect(goal?.lines.detail.length).toBeGreaterThanOrEqual(goal?.lines.flow.length ?? 0);
    const bare = boardOf(graph, registry, doc.ontology.kinds, {}, "lending", () => null);
    expect(bare.cards.every((card) => card.lines.map.length === 0)).toBe(true);
  });

  it("links the cards by the fields the registry draws, with stable ids, never a card to itself", () => {
    expect(scene.links.length).toBeGreaterThan(20);
    expect(scene.links.every((link) => link.fromCard !== link.toCard)).toBe(true);
    expect(scene.links.map((link) => link.id)).toEqual(scene.links.map((_, i) => `e${String(i).padStart(3, "0")}`));
    expect(scene.links.some((link) => link.field === "because")).toBe(false);
    expect(scene.links.some((link) => link.field === "realizes")).toBe(true);
  });
});

describe("the note recipe", () => {
  it("builds one outer size for every band, with the head and the name, and at Areas the name alone", () => {
    const card = scene.cards.find((c) => c.kind === "capability");
    if (!card) throw new Error("no capability");
    const built = buildNoteCard(card, measure, { wrap: 0 });
    for (const band of BANDS) {
      const geom = built.geoms[band.name];
      expect([geom.w, geom.h]).toEqual([built.w, built.h]);
      expect(geom.parts.head).toBeDefined();
    }
    expect(built.geoms.areas.texts.map((text) => text.role)).toEqual(["title"]);
    expect(built.geoms.names.texts.some((text) => text.role === "title")).toBe(true);
    expect(built.geoms.map.texts.some((text) => text.role === "chip")).toBe(true);
  });
});

describe("the product layout", () => {
  const cards = scene.cards.map((card) => ({ id: card.address, kind: card.kind, layer: card.layer, w: 400, h: 300 }));
  const laid = productLayout.build(
    cards,
    scene.links.map((l) => ({ from: l.fromCard, to: l.toCard })),
    "lending",
  );

  it("puts every card in a frame of its layer, product above software, with no two cards overlapping", () => {
    expect(laid.areas.map((a) => a.id)).toEqual(["product/lending", "software/lending"]);
    const rects = Object.values(laid.rect);
    expect(rects).toHaveLength(cards.length);
    for (const [i, a] of rects.entries()) {
      for (const b of rects.slice(i + 1)) {
        const apart = a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y;
        expect(apart).toBe(true);
      }
    }
    const [product, software] = laid.areas;
    expect((software?.rect.y ?? 0) >= (product?.rect.y ?? 0) + (product?.rect.h ?? 0)).toBe(true);
  });
});

describe("the grid router", () => {
  const box = (id: string, x: number, y: number, ports: RouterInput["boxes"][number]["ports"] = []) => ({
    id,
    x,
    y,
    w: 200,
    h: 100,
    ports,
  });
  const input = (boxes: RouterInput["boxes"], edges: RouterInput["edges"]): RouterInput => ({
    boxes,
    edges,
    stub: 34,
    bounds: { x: -400, y: -400, w: 2000, h: 1200 },
    lane: { first: 0, pitch: 0 },
  });

  it("draws a straight line between ports that face each other on one line", async () => {
    const a = box("a", 0, 0, [{ id: "p", x: 200, y: 50, side: "E" }]);
    const b = box("b", 600, 0, [{ id: "q", x: 600, y: 50, side: "W" }]);
    const out = await createGridRouter().route(input([a, b], [{ id: "e", from: "p", to: "q" }]));
    expect(out.routes[0]?.pts).toEqual([
      [200, 50],
      [600, 50],
    ]);
  });

  it("goes round a box in the way, orthogonally, with a stub at both ends and no fallback", async () => {
    const a = box("a", 0, 0, [{ id: "p", x: 200, y: 50, side: "E" }]);
    const wall = box("w", 400, -100, []);
    const b = box("b", 800, 0, [{ id: "q", x: 800, y: 50, side: "W" }]);
    const stats = { routes: 0, fallbacks: 0, failed: [] as string[] };
    const out = await createGridRouter(stats).route(input([a, wall, b], [{ id: "e", from: "p", to: "q" }]));
    const pts = out.routes[0]?.pts ?? [];
    expect(stats.fallbacks).toBe(0);
    pts.slice(1).forEach((q, i) => {
      const p = pts[i] as Pt;
      expect(p[0] === q[0] || p[1] === q[1]).toBe(true);
    });
    expect(Math.abs((pts[1]?.[0] ?? 0) - 200)).toBeGreaterThanOrEqual(34);
    expect(Math.abs((pts[pts.length - 2]?.[0] ?? 0) - 800)).toBeGreaterThanOrEqual(34);
  });

  it("gives a crossing of two routes one hop", async () => {
    const a = box("a", 0, 0, [{ id: "p", x: 200, y: 50, side: "E" }]);
    const b = box("b", 800, 0, [{ id: "q", x: 800, y: 50, side: "W" }]);
    const c = box("c", 400, -400, [{ id: "r", x: 500, y: -300, side: "S" }]);
    const d = box("d", 400, 400, [{ id: "s", x: 500, y: 400, side: "N" }]);
    const out = await createGridRouter().route(
      input(
        [a, b, c, d],
        [
          { id: "h", from: "p", to: "q" },
          { id: "v", from: "r", to: "s" },
        ],
      ),
    );
    expect(out.routes.flatMap((r) => r.hops)).toHaveLength(1);
  });
});

describe("the ports of the links between cards", () => {
  const rects = { a: { x: 0, y: 0, w: 300, h: 200 }, b: { x: 900, y: 0, w: 300, h: 200 } };
  const link = (id: string, field: string): WorldLink => ({
    id,
    field,
    tone: "neutral",
    fromAddress: "a",
    toAddress: "b",
    fromCard: "a",
    toCard: "b",
  });
  const plain = (node: string): EndSpec => ({ node, truePart: "card", part: "card", border: null });

  it("attaches facing sides, merges links with equal ends into one roll-up, and builds the router input from it", () => {
    const routes = assignWorldRoutes(rects, [link("e000", "serves"), link("e001", "realizes")], (l, end) =>
      plain(end === "from" ? l.fromCard : l.toCard),
    );
    expect(routes).toHaveLength(1);
    const route = routes[0];
    expect(route?.id).toBe("r000");
    expect(route?.members).toHaveLength(2);
    expect(route?.from.side).toBe("E");
    expect(route?.to.side).toBe("W");
    const routed = worldRouterInput(rects, routes, [], 1);
    expect(routed.stub).toBe(31);
    expect(routed.boxes.find((b) => b.id === "a")?.ports).toHaveLength(1);
  });

  it("keeps a border end where its join is, and spreads the plain ends clear of it", () => {
    const border: EndSpec = {
      node: "b",
      truePart: "step/ask",
      part: "step/ask",
      border: { side: "W", join: [900, 100], inner: [940, 100] },
    };
    const routes = assignWorldRoutes(
      rects,
      [link("e000", "serves"), { ...link("e001", "performs"), toAddress: "b/step/ask" }],
      (l, end) => (end === "to" && l.id === "e001" ? border : plain(end === "from" ? l.fromCard : l.toCard)),
    );
    const fixed = routes.find((r) => r.toInner);
    expect(fixed?.to.pt).toEqual([900, 100]);
    expect(fixed?.toInner?.pt).toEqual([940, 100]);
    const other = routes.find((r) => !r.toInner);
    expect(Math.abs((other?.to.pt[1] ?? 0) - 100)).toBeGreaterThanOrEqual(23);
  });
});

describe("the whole area, assembled once", async () => {
  const elk = createElkRouter(new ELK());
  const fakeDeps = {
    graph,
    partsOf,
    measure,
    router: elk,
    notice: null,
    registry,
    kinds: doc.ontology.kinds,
    statusOf: (address: string) => (address === BORROW ? "waiting" : null),
  };
  const c = counters();
  const board = await assembleArea("lending", fakeDeps, c);

  it("keeps every card's outer rectangle the same in the five bands and routes every band", () => {
    for (const card of scene.cards) {
      const sizes = BANDS.map((band) => board.tables[band.name].cards[card.address]).map((g) => [g?.w, g?.h].join("x"));
      expect(new Set(sizes).size).toBe(1);
    }
    for (const band of BANDS) expect(board.models[band.name].edges.length).toBeGreaterThan(0);
    expect(board.stats.fallbacks).toBe(0);
    // no route fell back to a straight guess, and no crossing of two edges is left without a hop (in any band)
    expect(board.stats.failed).toEqual([]);
    expect(c.route).toBe(5);
  });

  it("ends an arrow to a step on the card's border and then runs an inner piece to the step, in the Flow band", () => {
    const flow = board.models.flow.edges.filter(
      (edge) => edge.pieces.some((piece) => piece.kind === "inner") && edge.join,
    );
    expect(flow.length).toBeGreaterThan(0);
    for (const edge of flow) {
      const join = edge.join;
      const piece =
        edge.pieces.find((p) => p.kind === "inner" && p.pts[0]?.[0] === join?.pt[0] && p.pts[0]?.[1] === join?.pt[1]) ??
        edge.pieces.find((p) => p.kind === "inner");
      expect(piece).toBeDefined();
    }
    // at Names the card is all there is: every arrow ends on the card's border, in one piece
    const names = board.models.names.edges.filter((edge) => edge.to.node === BORROW || edge.from.node === BORROW);
    expect(names.every((edge) => edge.pieces.every((piece) => piece.kind === "outer"))).toBe(true);
  });

  it("finds the border side of a step from the Detail table", () => {
    const detail = board.tables.detail.cards[BORROW];
    if (!detail) throw new Error("no detail");
    expect(truePartOf(detail, BORROW, `${BORROW}/step/ask/choice/borrow`)).toBe("step/ask/choice/borrow");
    expect(truePartOf(detail, BORROW, BORROW)).toBe("card");
    expect(["E", "W", "S"]).toContain(borderSide([detail, board.tables.flow.cards[BORROW] ?? detail], "step/ask"));
  });

  it("paints every band to a template and answers the hooks of the harness", () => {
    for (const band of BANDS)
      expect(
        renderToStaticMarkup(createElement(BoardSvg, { model: board.models[band.name] as never })).length,
      ).toBeGreaterThan(10);
    let camera = { scale: 0.2, tx: 0, ty: 0 };
    const api = createAreaApi(
      {
        band: "flow",
        board,
        camera: {
          get: () => camera,
          set: (next) => {
            camera = next;
          },
          setScale: () => undefined,
          onChange: () => undefined,
        },
        focus: {
          select: (a) => a,
          selection: () => null,
          hover: () => null,
          clear: () => undefined,
          reapply: () => undefined,
          onChange: () => undefined,
        },
        persp: {
          hat: () => "all",
          lens: () => null,
          layout: () => "product",
          model: (band) => board.models[band],
          setHat: () => Promise.resolve("all"),
          setLens: () => null,
          refresh: () => undefined,
          tick: () => undefined,
          selectionChanged: () => undefined,
          attach: () => undefined,
          pending: () => Promise.resolve(),
          facts: () => {
            throw new Error("not used");
          },
        },
        settled: () => Promise.resolve(),
        counters: c,
        fit: () => ({ scale: 0.1, tx: 0, ty: 0 }),
        pinned: () => null,
      },
      Promise.resolve(),
    );
    expect(api.nodes().some((n) => n.kind === "area")).toBe(true);
    const routes = api.routes() as Record<string, { pieces: unknown[]; head: { len: number } }>;
    expect(Object.keys(routes).length).toBeGreaterThan(20);
    expect(Object.values(routes).every((r) => r.pieces.length >= 1 && r.head.len > 0)).toBe(true);
    expect(Object.keys(api.geom("detail")).length).toBeGreaterThan(30);
    expect(api.scene("fit")).toMatchObject({ scale: 0.1, tx: 0, ty: 0, hat: "all" });
    expect(api.scene("nonsense")).toEqual({ pending: "nonsense" });
    expect(api.setScale(1)).toBe("flow");
    // the hooks of the hats: hat, lens and select answer from the perspective; an address inside a card selects the card
    expect(api.hat()).toBe("all");
    expect(api.hat("design")).toBe("all");
    expect(api.lens()).toBeNull();
    expect(api.lens("coverage")).toBeNull();
    expect(api.select(`${BORROW}/step/ask`)).toBe(BORROW);
    expect(api.select("no/such/address")).toBe(null);
    expect(api.select("product/lending")).toBe("product/lending");
    expect(api.select(null)).toBe(null);
    vi.stubGlobal("innerWidth", 1440);
    vi.stubGlobal("innerHeight", 1000);
    expect(api.scene("borrow-100")).toMatchObject({ hat: "all" });
    expect(api.scene("design-coverage")).toMatchObject({ hat: "design" });
    expect(api.state()).toMatchObject({ hat: "all", lens: null });
    expect(api.info().nodes).toBe(scene.cards.length);
    expect(api.nodes().length).toBeGreaterThan(30);
    expect(api.getCamera()).toBeDefined();
    api.setCamera({ scale: 0.5, tx: 1, ty: 2 });
  });
});
