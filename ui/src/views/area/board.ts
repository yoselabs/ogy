import { html, nothing, render, svg } from "lit-html";
import { type BandName, bandOf } from "../../bands/bands";
import { createCamera } from "../../camera/camera";
import { paintBoard } from "../../paint/board";
import { installDefect } from "../defects";
import { createLayers } from "../layers";
import type { Mounted } from "../types";
import { type AreaState, createAreaApi, fitTo } from "./api";
import { type AreaDeps, type Counters, assembleArea } from "./assemble";
import { createFocus } from "./focus";
import { createQuickLook } from "./quicklook";

// The area board view: every card of one area (the layers of that area name, product above software) in one world, five
// bands, arrows between cards. Order of work, once: assemble (project, recipes, layout, tables, routes), paint the first band.
// After that a zoom or a pan is the camera's transform, a band change one more paint of a table already built, and a hover or
// a click is a class: nothing here measures or routes again.

const LIMITS = { min: 0.05, max: 3.0 } as const;

declare global {
  interface Window {
    __board?: unknown;
  }
}

const message = (host: HTMLElement, text: string, state: string): Mounted => {
  render(html`<main class="shell"><p class="pending" data-state=${state}>${text}</p></main>`, host);
  return { destroy: () => render(html``, host) };
};

export async function mountBoard(host: HTMLElement, area: string, deps: AreaDeps): Promise<Mounted> {
  const t0 = performance.now();
  const counters: Counters = { wrap: 0, geom: 0, layout: 0, route: 0, label: 0, paint: 0 };
  render(
    html`<div id="stage" data-state="building" data-area=${area}>
      <svg id="stage-svg" xmlns="http://www.w3.org/2000/svg"><rect class="bg" x="-100000" y="-100000" width="200000" height="200000" /><g id="vp" data-band="flow" data-scale="1"></g></svg>
      ${deps.notice ? html`<p class="notice" data-notice="standing" role="status">${deps.notice}</p>` : nothing}
    </div>`,
    host,
  );
  const stage = host.querySelector<SVGSVGElement>("#stage-svg");
  const viewport = host.querySelector<SVGGElement>("#vp");
  const root = host.querySelector<HTMLElement>("#stage");
  if (!stage || !viewport || !root) throw new Error("board: the stage did not render");
  const board = await assembleArea(area, deps, counters);
  if (board.scene.cards.length === 0) return message(host, `No cards in the area ${area}`, "missing");

  const camera = createCamera(stage, viewport, LIMITS);
  const focus = createFocus(stage, viewport);
  const size = () => stage.getBoundingClientRect();
  const fitBoard = () => fitTo(board.bounds, { camera }, size());
  const first = fitBoard();
  const state: AreaState = {
    band: bandOf(first.scale).name,
    board,
    camera,
    focus,
    settled: () => Promise.resolve(),
    counters,
    fit: fitBoard,
    pinned: () => quick.pinned(),
  };
  const quick = createQuickLook({
    host: root,
    tables: board.tables,
    cards: board.cards,
    links: board.scene.links,
    band: () => state.band,
    camera,
    stage: size,
    rectOf: (address) => board.tables[state.band].nodes.find((n) => n.id === address)?.rect,
    clear: () => focus.clear(),
    fixedDetail: new URLSearchParams(location.search).get("defect") === "panel-fixed-detail",
  });
  focus.onChange((selection) => quick.show(selection));
  const layers = createLayers(
    viewport,
    {
      create: () => document.createElementNS("http://www.w3.org/2000/svg", "g"),
      paint: (band: BandName, layer) => render(svg`${paintBoard(board.models[band])}`, layer),
    },
    state.band,
    () => {
      counters.paint += 1;
    },
  );
  state.settled = layers.settled;
  camera.onChange((next) => {
    const band = bandOf(next.scale, state.band).name;
    if (band === state.band) return;
    state.band = band;
    layers.show(band);
    focus.reapply();
    quick.refresh();
  });
  window.__board = createAreaApi(state, Promise.resolve());
  camera.set(first);
  installDefect(new URLSearchParams(location.search).get("defect"), stage, viewport, camera, counters);
  root.setAttribute("data-state", "ready");
  root.setAttribute("data-boot-ms", String(Math.round(performance.now() - t0)));
  root.setAttribute("data-route-ms", String(board.stats.routeMs));
  return {
    destroy() {
      render(html``, host);
      window.__board = undefined;
    },
  };
}
