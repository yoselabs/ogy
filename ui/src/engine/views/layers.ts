import type { BandName } from "../bands/bands";

// The band layers inside `g#vp`: one `g.layer` per painted band. A band change paints the new band's layer once from its
// table, fades it in (class `live`, a CSS transition of 150 ms: no style attribute) and fades the old one out; `settled()`
// resolves when the old layer is gone, so afterwards exactly one `.content.live` per card exists (CONTRACT section 2).

const FADE_MS = 150;

export interface Layers {
  /** Paint a band as the live layer; `again` paints the same band anew (a hat switch) and fades the old layer out. */
  show(band: BandName, again?: boolean): void;
  settled(): Promise<void>;
}

export function createLayers(
  viewport: SVGGElement,
  /** Makes an empty `g` for a layer, and paints one band into it (the only places that know the DOM and the painter; `dispose` hands a faded layer back to it). */
  make: { create(): SVGGElement; paint(band: BandName, layer: SVGGElement): void; dispose?(layer: SVGGElement): void },
  initial: BandName,
  onPaint: () => void,
): Layers {
  let current: SVGGElement | null = null;
  let band: BandName | null = null;
  const pending = new Set<Promise<void>>();
  const mount = (name: BandName, live: boolean): SVGGElement => {
    const layer = make.create();
    layer.setAttribute("class", live ? "layer live" : "layer");
    layer.setAttribute("data-band", name);
    viewport.append(layer);
    make.paint(name, layer);
    onPaint();
    return layer;
  };
  const show = (name: BandName, again = false): void => {
    if (name === band && !again) return;
    const outgoing = current;
    const incoming = mount(name, current === null);
    if (outgoing) {
      outgoing.classList.remove("live");
      outgoing.classList.add("out");
    }
    incoming.getBoundingClientRect();
    incoming.classList.add("live");
    current = incoming;
    band = name;
    viewport.setAttribute("data-band", name);
    if (!outgoing) return;
    const gone = new Promise<void>((resolve) => {
      setTimeout(() => {
        make.dispose?.(outgoing);
        outgoing.remove();
        resolve();
      }, FADE_MS);
    });
    pending.add(gone);
    void gone.then(() => pending.delete(gone));
  };
  show(initial);
  return {
    show,
    settled: async () => {
      await Promise.all([...pending]);
    },
  };
}
