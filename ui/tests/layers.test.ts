import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { createLayers } from "../src/engine/views/layers";

// A layer is a tiny stand-in for an SVG `g`: the cross-fade is about classes, attributes and a timer, not about pixels.
class FakeLayer {
  attrs = new Map<string, string>();
  classes = new Set<string>();
  removed = false;
  classList = {
    add: (name: string) => void this.classes.add(name),
    remove: (name: string) => void this.classes.delete(name),
  };
  setAttribute(name: string, value: string) {
    this.attrs.set(name, value);
    if (name === "class") this.classes = new Set(value.split(" "));
  }
  getBoundingClientRect() {
    return {};
  }
  remove() {
    this.removed = true;
  }
}

describe("band layers", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  function setup() {
    const made: FakeLayer[] = [];
    const painted: string[] = [];
    const viewport = { append: vi.fn(), setAttribute: vi.fn() };
    const layers = createLayers(
      viewport as unknown as SVGGElement,
      {
        create: () => {
          const layer = new FakeLayer();
          made.push(layer);
          return layer as unknown as SVGGElement;
        },
        paint: (band) => void painted.push(band),
      },
      "flow",
      () => undefined,
    );
    return { layers, made, painted, viewport };
  }

  it("paints the first band live at once, with no fade", () => {
    const { made, painted } = setup();
    expect(painted).toEqual(["flow"]);
    expect(made[0]?.classes.has("live")).toBe(true);
  });

  it("fades the new band in over the old one and removes the old one when settled", async () => {
    const { layers, made, painted, viewport } = setup();
    layers.show("detail");
    expect(painted).toEqual(["flow", "detail"]);
    expect(made[0]?.classes.has("out")).toBe(true);
    expect(made[0]?.classes.has("live")).toBe(false);
    expect(made[1]?.classes.has("live")).toBe(true);
    expect(viewport.setAttribute).toHaveBeenLastCalledWith("data-band", "detail");
    let settled = false;
    void layers.settled().then(() => {
      settled = true;
    });
    await vi.advanceTimersByTimeAsync(149);
    expect(settled).toBe(false);
    await vi.advanceTimersByTimeAsync(2);
    expect(settled).toBe(true);
    expect(made[0]?.removed).toBe(true);
  });

  it("does not paint again for the band already shown", () => {
    const { layers, painted } = setup();
    layers.show("flow");
    expect(painted).toEqual(["flow"]);
  });
});
