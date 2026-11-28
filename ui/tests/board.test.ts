import { describe, expect, it } from "vitest";
import type { CameraControl } from "../src/camera/camera";
import { assignEnds } from "../src/geometry/ports";
import { buildFlowTable, CARD_ORIGIN } from "../src/geometry/table";
import { toGraph } from "../src/graph/toGraph";
import type { Camera } from "../src/model/types";
import { workflowOf } from "../src/projections/workflow";
import { VIEWS } from "../src/registry/hats";
import { routeOf } from "../src/shell/router";
import { type BoardState, createBoardApi } from "../src/views/boardApi";
import { inspection } from "./fixtures";

const BORROW = "product/lending/workflow/borrow";

describe("the URL is the view state", () => {
  it("opens the view whose registry route matches, with its captured groups, and no view for anything else", () => {
    expect(routeOf(`#/flow/${BORROW}`, VIEWS)).toEqual({ view: "flow", params: [BORROW] });
    expect(routeOf("", VIEWS)).toEqual({ view: null, params: [] });
    expect(routeOf("#/product/lending", VIEWS)).toEqual({ view: null, params: [] });
    expect(routeOf("#/canvas", VIEWS)).toEqual({ view: "canvas", params: [] });
  });
});

describe("window.__board", () => {
  const doc = inspection();
  const scene = workflowOf(toGraph(doc), BORROW, (kind) => doc.ontology.kinds[kind]?.parts ?? []);
  if (!scene) throw new Error("no Borrow workflow");
  const counters = { wrap: 0, geom: 0, layout: 0, route: 0, label: 0, paint: 0 };
  const { table } = buildFlowTable(scene, (text, px) => text.length * px * 0.5, counters);
  const card = table.cards[BORROW];
  if (!card) throw new Error("no card");
  let camera: Camera = { scale: 1, tx: 0, ty: 0 };
  const control: CameraControl = {
    get: () => camera,
    set: (next) => {
      camera = next;
    },
    setScale: (scale) => {
      camera = { ...camera, scale };
    },
    onChange: () => undefined,
  };
  const state: BoardState = {
    band: "flow",
    table,
    ends: assignEnds(card, BORROW, CARD_ORIGIN, scene.links),
    routes: [],
    camera: control,
    hover: null,
    counters,
    fit: () => ({ scale: 1, tx: 8, ty: 8 }),
  };
  const board = createBoardApi(state, Promise.resolve());

  it("reports the table the page paints from: nodes, the card geometry per band", () => {
    expect(board.nodes()).toEqual([{ id: BORROW, kind: "workflow", parent: null, rect: table.nodes[0]?.rect }]);
    expect(Object.keys(board.geom("flow"))).toEqual([BORROW]);
    expect(board.geom("names")).toEqual({});
    expect(board.band()).toBe("flow");
    expect(board.counters.wrap).toBeGreaterThan(0);
  });

  it("moves the camera and answers pending for a scene it does not have", () => {
    expect(board.setScale(1.2)).toBe("flow");
    expect(board.getCamera().scale).toBe(1.2);
    expect(board.scene("fit")).toEqual({ scale: 1, tx: 8, ty: 8 });
    expect(board.scene("design-coverage")).toEqual({ pending: "design-coverage" });
  });
});
