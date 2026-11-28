import { afterEach, describe, expect, it, vi } from "vitest";
import { createCamera } from "../src/engine/camera/camera";
import { buildNoteCard } from "../src/engine/geometry/recipes/note";
import { toGraph } from "../src/engine/graph/toGraph";
import { boardOf } from "../src/engine/projections/cards";
import { RECIPES } from "../src/engine/registry/recipes";
import { registry } from "../src/engine/registry/resolve";
import { inspection } from "./fixtures";

const doc = inspection();
const graph = toGraph(doc);
const measure = (text: string, px: number, bold: boolean): number => Array.from(text).length * px * (bold ? 0.56 : 0.5);

describe("a decision no link touches", () => {
  it("is marked unlinked, and only a decision is", () => {
    for (const area of ["lending", "reminders"]) {
      const scene = boardOf(graph, registry, doc.ontology.kinds, RECIPES, area, () => null);
      const touched = new Set(
        scene.allLinks.filter((l) => l.fromCard !== l.toCard).flatMap((l) => [l.fromCard, l.toCard]),
      );
      for (const card of scene.cards) {
        expect(card.unlinked).toBe(card.kind === "decision" && !touched.has(card.address));
      }
    }
  });

  it("says so in the kind line from the Map band up and keeps its name at Areas", () => {
    const scene = boardOf(graph, registry, doc.ontology.kinds, RECIPES, "lending", () => null);
    const base = scene.cards.find((card) => card.kind === "capability");
    if (!base) throw new Error("no capability");
    const built = buildNoteCard({ ...base, unlinked: true }, measure, { wrap: 0 });
    expect(built.geoms.map.texts.some((text) => text.src.includes("not yet connected"))).toBe(true);
    expect(built.geoms.areas.texts.map((text) => text.src)).toEqual([base.title]);
  });
});

describe("the wheel of the camera", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("eases toward a target scale 2.5 times the old step and stops there", () => {
    class FakeSvg {
      ownerSVGElement = null;
      hasAttribute = () => false;
      width = { baseVal: { value: 1000 } };
      height = { baseVal: { value: 800 } };
    }
    vi.stubGlobal("SVGElement", FakeSvg);
    const frames: FrameRequestCallback[] = [];
    vi.stubGlobal("requestAnimationFrame", (cb: FrameRequestCallback) => frames.push(cb));
    const handlers: Record<string, (event: unknown) => void> = {};
    const stage = Object.assign(new FakeSvg(), {
      addEventListener: (type: string, fn: (event: unknown) => void) => {
        handlers[type] = fn;
      },
      removeEventListener: () => undefined,
      getBoundingClientRect: () => ({ left: 0, top: 0, width: 1000, height: 800 }),
    }) as unknown as SVGSVGElement;
    const viewport = { setAttribute: () => undefined } as unknown as SVGGElement;
    const camera = createCamera(stage, viewport, { min: 0.05, max: 3 });
    camera.set({ scale: 0.5, tx: 0, ty: 0 });
    const wheel = handlers.wheel;
    if (!wheel) throw new Error("no wheel handler");
    const prevented = vi.fn();
    wheel({ deltaY: -100, deltaMode: 0, clientX: 500, clientY: 400, preventDefault: prevented });
    expect(prevented).toHaveBeenCalled();
    let guard = 0;
    while (frames.length > 0 && guard++ < 100) frames.shift()?.(0);
    expect(camera.get().scale).toBeCloseTo(0.5 * Math.exp(0.5), 2);
    // line mode, a huge delta is capped, and the scale stays inside the limits
    wheel({ deltaY: 100, deltaMode: 1, clientX: 0, clientY: 0, preventDefault: prevented });
    wheel({ deltaY: 100, deltaMode: 1, clientX: 0, clientY: 0, preventDefault: prevented });
    guard = 0;
    while (frames.length > 0 && guard++ < 200) frames.shift()?.(0);
    expect(camera.get().scale).toBeGreaterThanOrEqual(0.05);
  });

  it("scales about a point and clamps to its limits", () => {
    class FakeSvg {
      ownerSVGElement = null;
      hasAttribute = () => false;
      width = { baseVal: { value: 1000 } };
      height = { baseVal: { value: 800 } };
    }
    vi.stubGlobal("SVGElement", FakeSvg);
    const stage = Object.assign(new FakeSvg(), {
      addEventListener: () => undefined,
      removeEventListener: () => undefined,
      getBoundingClientRect: () => ({ left: 0, top: 0, width: 1000, height: 800 }),
    }) as unknown as SVGSVGElement;
    const camera = createCamera(stage, { setAttribute: () => undefined } as unknown as SVGGElement, {
      min: 0.1,
      max: 2,
    });
    const seen: number[] = [];
    camera.onChange((c) => seen.push(c.scale));
    camera.setScale(1);
    camera.setScale(5, 100, 100);
    expect(camera.get().scale).toBe(2);
    camera.setScale(0.001);
    expect(camera.get().scale).toBe(0.1);
    expect(seen.length).toBeGreaterThan(0);
  });
});
