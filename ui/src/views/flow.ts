import { html, nothing, render, svg } from "lit-html";
import { BANDS, type BandName, bandOf } from "../bands/bands";
import { createCamera } from "../camera/camera";
import { assignEnds, routerInput } from "../geometry/ports";
import { buildBandTables, CARD_ORIGIN } from "../geometry/table";
import type { Camera, Rect } from "../model/types";
import { paintScene } from "../paint/scene";
import type { GeomTable } from "../geometry/types";
import { type LinkSpec, workflowOf } from "../projections/workflow";
import type { Router } from "../router/types";
import { type BandData, type BoardState, createBoardApi } from "./boardApi";
import { installDefect } from "./defects";
import { createLayers } from "./layers";
import type { Mounted, ViewDeps } from "./types";

// The flow view plugin: one workflow as a card at five bands (Areas, Names, Map, Flow, Detail).
// Order of work, once: project the workflow, build every band's geometry table, route the linked bands from them, paint the
// first band from the tables. After that a zoom or a pan is the camera's transform, a band change is one more paint of a
// table already built (a layer fading in over the old one), and a hover is a class: nothing here measures or routes again.

/** The camera range of the contract (section 2): 5 % to 300 %. */
const LIMITS = { min: 0.05, max: 3.0 } as const;
/** The bands that draw the `then` links inside the card (CONTRACT: `inner` links at Flow and Detail only). */
const LINKED: readonly BandName[] = ["flow", "detail"];

declare global {
  interface Window {
    __board?: unknown;
  }
}

function hover(stage: SVGSVGElement, state: BoardState): void {
  let current: Element | null = null;
  const set = (next: Element | null) => {
    if (next === current) return;
    current?.classList.remove("on");
    next?.classList.add("on");
    current = next;
    state.hover = next?.getAttribute("data-edge") ?? null;
  };
  stage.addEventListener("mouseover", (event) => set((event.target as Element).closest(".edge")));
  stage.addEventListener("mouseleave", () => set(null));
}

/** The card at the largest scale (at most 1) that shows all of it, centred, or at the camera's lowest if it cannot. */
function fitCamera(stage: SVGSVGElement, rect: Rect | undefined): Camera {
  const { width, height } = stage.getBoundingClientRect();
  if (!rect) return { scale: 1, tx: 0, ty: 0 };
  const margin = 16;
  const want = Math.min((width - 2 * margin) / rect.w, (height - 2 * margin) / rect.h);
  const scale = Math.max(LIMITS.min, Math.min(1, want));
  const tx = Math.max(margin, (width - rect.w * scale) / 2) - rect.x * scale;
  const ty = Math.max(margin, (height - rect.h * scale) / 2) - rect.y * scale;
  return { scale, tx, ty };
}

function message(host: HTMLElement, text: string, state: string): Mounted {
  render(html`<main class="shell"><p class="pending" data-state=${state}>${text}</p></main>`, host);
  return { destroy: () => render(html``, host) };
}

/** The data of every band: its table, and for the linked bands the ends and one route per link (computed here, once). */
async function routeBands(
  tables: Readonly<Record<BandName, GeomTable>>,
  address: string,
  links: readonly LinkSpec[],
  router: Router,
  counters: { route: number },
): Promise<Record<BandName, BandData>> {
  const entries: (readonly [BandName, BandData])[] = [];
  for (const band of BANDS) {
    const table = tables[band.name];
    const card = table.cards[address];
    if (!card) throw new Error("flow view: no card geometry");
    if (!LINKED.includes(band.name)) {
      entries.push([band.name, { table, ends: [], routes: [] }]);
      continue;
    }
    const ends = assignEnds(card, address, CARD_ORIGIN, links);
    const output = await router.route(routerInput(card, CARD_ORIGIN, ends, band.u));
    counters.route += 1;
    entries.push([band.name, { table, ends, routes: output.routes }]);
  }
  return Object.fromEntries(entries) as Record<BandName, BandData>;
}

export async function mountFlow(host: HTMLElement, address: string, deps: ViewDeps): Promise<Mounted> {
  const t0 = performance.now();
  const scene = workflowOf(deps.graph, address, deps.partsOf);
  if (!scene) return message(host, `No workflow at ${address}`, "missing");
  const counters = { wrap: 0, geom: 0, layout: 0, route: 0, label: 0, paint: 0 };
  const state: BoardState = {
    band: "flow",
    data: null,
    camera: null,
    settled: () => Promise.resolve(),
    hover: null,
    counters,
    fit: (): Camera => ({ scale: 1, tx: 16 - CARD_ORIGIN.x, ty: 16 - CARD_ORIGIN.y }),
  };
  let done: () => void = () => undefined;
  const ready = new Promise<void>((resolve) => {
    done = resolve;
  });
  window.__board = createBoardApi(state, ready);
  render(
    html`<div id="stage" data-state="building" data-address=${address}>
      <svg id="stage-svg" xmlns="http://www.w3.org/2000/svg"><rect class="bg" x="-100000" y="-100000" width="200000" height="200000" /><g id="vp" data-band="flow" data-scale="1"></g></svg>
      ${deps.notice ? html`<p class="notice" data-notice="standing" role="status">${deps.notice}</p>` : nothing}
    </div>`,
    host,
  );
  const stage = host.querySelector<SVGSVGElement>("#stage-svg");
  const viewport = host.querySelector<SVGGElement>("#vp");
  if (!stage || !viewport) throw new Error("flow view: the stage did not render");

  // Geometry once: every band's table, with the one outer rectangle. Routes once per linked band. Nothing below runs on a zoom.
  const built = buildBandTables(scene, deps.measure, counters);
  counters.geom += 1;
  counters.layout += 1;
  const data = await routeBands(built.tables, address, scene.links, deps.router, counters);
  state.data = data;

  state.camera = createCamera(stage, viewport, LIMITS);
  state.fit = () => fitCamera(stage, built.rect);
  const first = state.fit();
  state.band = bandOf(first.scale).name;
  const layers = createLayers(
    viewport,
    {
      create: () => document.createElementNS("http://www.w3.org/2000/svg", "g"),
      paint: (band, layer) => render(svg`${paintScene(data[band])}`, layer),
    },
    state.band,
    () => {
      counters.paint += 1;
    },
  );
  state.settled = layers.settled;
  state.camera.onChange((camera) => {
    const next = bandOf(camera.scale, state.band).name;
    if (next === state.band) return;
    state.band = next;
    layers.show(next);
  });
  state.camera.set(first);
  hover(stage, state);
  installDefect(new URLSearchParams(location.search).get("defect"), stage, viewport, state.camera, counters);
  host.querySelector("#stage")?.setAttribute("data-state", "ready");
  host.querySelector("#stage")?.setAttribute("data-boot-ms", String(Math.round(performance.now() - t0)));
  done();
  return {
    destroy() {
      render(html``, host);
      window.__board = undefined;
    },
  };
}
