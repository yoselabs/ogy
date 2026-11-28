import { html, render, svg } from "lit-html";
import { createCamera } from "../camera/camera";
import { assignEnds, routerInput } from "../geometry/ports";
import { buildFlowTable, CARD_ORIGIN } from "../geometry/table";
import type { Graph } from "../graph/toGraph";
import type { Camera, Measurer, Rect } from "../model/types";
import { paintScene } from "../paint/scene";
import { type PartsOf, workflowOf } from "../projections/workflow";
import type { Router } from "../router/types";
import { type BoardState, createBoardApi } from "./boardApi";
import { installDefect } from "./defects";

// The flow view plugin: one workflow as a card with its steps, rows and the arrows between them, at the Flow band.
// Order of work, once: project the workflow, build the geometry table, route from it, paint from both. After that a
// zoom or a pan is the camera's transform and a hover is a class: nothing here runs again.

export interface FlowDeps {
  readonly graph: Graph;
  readonly partsOf: PartsOf;
  readonly measure: Measurer;
  readonly router: Router;
}

export interface Mounted {
  destroy(): void;
}

const FLOW_LIMITS = { min: 0.75, max: 1.35 } as const;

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

/** The card at the largest scale (the band's own limits) that shows all of it, or at the lowest and top left if it cannot. */
function fitCamera(stage: SVGSVGElement, rect: Rect | undefined): Camera {
  const { width, height } = stage.getBoundingClientRect();
  if (!rect) return { scale: 1, tx: 0, ty: 0 };
  const margin = 16;
  const want = Math.min((width - 2 * margin) / rect.w, (height - 2 * margin) / rect.h);
  const scale = Math.max(FLOW_LIMITS.min, Math.min(1, want));
  const tx = Math.max(margin, (width - rect.w * scale) / 2) - rect.x * scale;
  return { scale, tx, ty: margin - rect.y * scale };
}

function message(host: HTMLElement, text: string, state: string): Mounted {
  render(html`<main class="shell"><p class="pending" data-state=${state}>${text}</p></main>`, host);
  return { destroy: () => render(html``, host) };
}

export async function mountFlow(host: HTMLElement, address: string, deps: FlowDeps): Promise<Mounted> {
  const t0 = performance.now();
  const scene = workflowOf(deps.graph, address, deps.partsOf);
  if (!scene) return message(host, `No workflow at ${address}`, "missing");
  const counters = { wrap: 0, geom: 0, layout: 0, route: 0, label: 0, paint: 0 };
  const state: BoardState = {
    band: "flow",
    table: null,
    ends: [],
    routes: [],
    camera: null,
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
    html`<div id="stage" data-state="building" data-address=${address}><svg id="stage-svg" xmlns="http://www.w3.org/2000/svg"><g id="vp" data-band="flow" data-scale="1"></g></svg></div>`,
    host,
  );
  const stage = host.querySelector<SVGSVGElement>("#stage-svg");
  const viewport = host.querySelector<SVGGElement>("#vp");
  if (!stage || !viewport) throw new Error("flow view: the stage did not render");

  const { table, band } = buildFlowTable(scene, deps.measure, counters);
  counters.geom += 1;
  counters.layout += 1;
  const card = table.cards[address];
  if (!card) throw new Error("flow view: no card geometry");
  const ends = assignEnds(card, address, CARD_ORIGIN, scene.links);
  const output = await deps.router.route(routerInput(card, CARD_ORIGIN, ends, band.u));
  counters.route += 1;
  Object.assign(state, { table, ends, routes: output.routes });

  render(svg`${paintScene({ table, ends, routes: output.routes })}`, viewport);
  counters.paint += 1;
  state.camera = createCamera(stage, viewport, FLOW_LIMITS);
  state.fit = () => fitCamera(stage, table.nodes[0]?.rect);
  state.camera.set(state.fit());
  hover(stage, state);
  installDefect(new URLSearchParams(location.search).get("defect"), stage, viewport, state.camera);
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
