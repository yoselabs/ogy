import { html, nothing, render, svg } from "lit-html";
import { type BandName, bandOf } from "../../bands/bands";
import { createCamera } from "../../camera/camera";
import { cardOf, homeHref } from "../../model/links";
import { paintBoard } from "../../paint/board";
import { installDefect } from "../defects";
import { createLayers } from "../layers";
import type { Mounted } from "../types";
import { type AreaState, createAreaApi, fitTo } from "./api";
import { type AreaDeps, type Counters, assembleArea } from "./assemble";
import { EVERY_AREA } from "../../projections/cards";
import { type AreaLine, createChrome } from "./chrome";
import { createFocus } from "./focus";
import { createPerspective } from "./perspective";
import { createQuickLook } from "./quicklook";

// The area board view: every card of one area (the layers of that area name, product above software) in one world, five
// bands, arrows between cards, five hats and three lenses. Order of work, once: assemble (project, recipes, layout, tables,
// routes), paint the first band, then build the other layout in the background (the first switch to it is cached by then).
// After that a zoom or a pan is the camera's transform, a band change one more paint of a table already built, a hat switch a
// fade to the hat's model, a lens a mark layer, and a hover or a click a class: nothing here measures or routes again.

const LIMITS = { min: 0.05, max: 3.0 } as const;
const HAT_KEYS = ["business", "design", "build", "operate", "all"] as const;

declare global {
  interface Window {
    __board?: unknown;
    /** The model the QA harness lists the links from (CONTRACT C14): every link of the area as `{s, f, t}`. */
    D?: { readonly edges: readonly { readonly s: string; readonly f: string; readonly t: string }[] };
  }
}

const message = (host: HTMLElement, text: string, state: string): Mounted => {
  render(
    html`<main class="shell"><p class="pending" data-state=${state}>${text}</p><p><a class="home-link" href=${homeHref()}>home</a></p></main>`,
    host,
  );
  return { destroy: () => render(html``, host) };
};

/** The area line: the other areas that the area entries of both layers say it is unlike, by name, once each. */
function areaLineOf(deps: AreaDeps, area: string): AreaLine | null {
  if (area === EVERY_AREA) return null;
  const others = new Set<string>();
  for (const node of deps.graph.nodes.values()) {
    if (node.kind !== "area" || node.area !== area) continue;
    const value = (node.fields as { unlike?: unknown } | null)?.unlike;
    for (const target of Array.isArray(value) ? value : []) {
      const name = typeof target === "string" ? deps.graph.node(target)?.area : undefined;
      if (name && name !== area) others.add(name);
    }
  }
  return { name: area, unlike: [...others].sort() };
}

const sceneOf = (): string | null => /[#&?]scene=([\w-]+)/.exec(location.hash)?.[1] ?? null;

export async function mountBoard(
  host: HTMLElement,
  rawArea: string,
  deps: AreaDeps,
  target?: string,
): Promise<Mounted> {
  const area = rawArea.split(/[#&?]/)[0] ?? rawArea;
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
  if (target !== undefined && !deps.graph.node(target)) return message(host, `not found: ${target}`, "not-found");
  // only the band the board opens on is routed before the first paint: the rest warm in the background (`ready` is all of them)
  const size = () => stage.getBoundingClientRect();
  const board = await assembleArea(area, deps, counters, (bounds) => bandOf(fitTo(bounds, null, size()).scale).name);
  if (board.scene.cards.length === 0) return message(host, `No cards in the area ${area}`, "missing");

  const defect = new URLSearchParams(location.search).get("defect");
  const camera = createCamera(stage, viewport, LIMITS);
  const focus = createFocus(stage, viewport);
  const fitBoard = () => fitTo(board.bounds, { camera }, size());
  const first = fitBoard();
  const band = { name: bandOf(first.scale).name as BandName };
  // the toolbar needs the perspective and the perspective the toolbar: the handlers read `persp` when they are called
  const handlers = {
    fit: () => camera.set(fitBoard()),
    hat: (id: string) => void persp.setHat(id),
    lens: (id: string | null) => void persp.setLens(id),
    goto: (card: string) => focus.select(card),
  };
  const chrome = createChrome(root, handlers, areaLineOf(deps, area));
  const persp = createPerspective({
    board,
    graph: deps.graph,
    registry: deps.registry,
    measure: deps.measure,
    partsOf: deps.partsOf,
    statusOf: deps.statusOf,
    viewport,
    focus,
    camera,
    chrome,
    band: () => band.name,
    defect,
  });
  const state: AreaState = {
    band: band.name,
    board,
    camera,
    focus,
    persp,
    settled: () => Promise.resolve(),
    counters,
    fit: fitBoard,
    pinned: () => quick.pinned(),
  };
  const quick = createQuickLook({
    host: root,
    tables: board.tables,
    cards: board.cards,
    // the `drop-field:<word>` defect hides that word from the panel too, so the harness can see C14 bite
    links: board.scene.allLinks.filter((l) => l.field !== defect?.replace(/^drop-field:/, "")),
    band: () => state.band,
    camera,
    stage: size,
    rectOf: (address) => persp.model(state.band).table.nodes.find((n) => n.id === address)?.rect,
    clear: () => focus.clear(),
    fixedDetail: defect === "panel-fixed-detail",
  });
  focus.onChange((selection) => {
    quick.show(selection);
    persp.selectionChanged();
  });
  const layers = createLayers(
    viewport,
    {
      create: () => document.createElementNS("http://www.w3.org/2000/svg", "g"),
      paint: (name: BandName, layer) => render(svg`${paintBoard(persp.model(name))}`, layer),
    },
    state.band,
    () => {
      counters.paint += 1;
    },
  );
  persp.attach(layers);
  state.settled = async () => {
    await persp.pending();
    await layers.settled();
  };
  camera.onChange((next) => {
    const name = bandOf(next.scale, state.band).name;
    if (name === state.band) return persp.tick();
    // a band whose routes are still being built waits: the board stays in the band it has, and looks again when they are there
    if (!board.has(name)) {
      void board.band(name).then(() => camera.set(camera.get()));
      return persp.tick();
    }
    state.band = name;
    band.name = name;
    layers.show(name);
    focus.reapply();
    quick.refresh();
    persp.refresh();
  });
  // every link of the area, as the model the harness checks the hats against
  window.D = { edges: board.scene.allLinks.map((l) => ({ s: l.fromAddress, f: l.field, t: l.toAddress })) };
  // the other layout is built in the background so the first hat that needs it switches from cache
  const ready = Promise.all([board.warm(), board.ensure("joined")]).then(() => undefined);
  window.__board = createAreaApi(state, ready);
  const onKey = (e: KeyboardEvent): void => {
    if (e.ctrlKey || e.metaKey || e.altKey || (e.target as Element | null)?.closest?.("input,textarea,select")) return;
    const hat = HAT_KEYS[Number(e.key) - 1];
    if (hat) void persp.setHat(hat);
    else if (e.key === "f" || e.key === "F") handlers.fit();
  };
  addEventListener("keydown", onKey);
  camera.set(first);
  persp.refresh();
  installDefect(defect, stage, viewport, camera, counters);
  root.setAttribute("data-state", "ready");
  root.setAttribute("data-boot-ms", String(Math.round(performance.now() - t0)));
  root.setAttribute("data-route-ms", String(board.stats.routeMs));
  /** A followed link: the card the address is drawn as is selected (the quick look opens) and the camera frames it. */
  const go = (address: string | null): void => {
    root.querySelector("[data-notice=no-card]")?.remove();
    if (!address) return;
    const card = cardOf(address, (candidate) => board.cards.has(candidate));
    const rect = card ? persp.model(state.band).table.nodes.find((n) => n.id === card)?.rect : undefined;
    if (!card || !rect) {
      root.insertAdjacentHTML("beforeend", '<p class="notice" data-notice="no-card" role="status"></p>');
      const note = root.querySelector("[data-notice=no-card]");
      if (note) note.textContent = `${address} has no card on this board`;
      return;
    }
    focus.select(card);
    const { width, height } = size();
    const k = Math.max(LIMITS.min, Math.min(LIMITS.max, (width - 120) / rect.w, (height - 140) / rect.h));
    camera.set({ scale: k, tx: width / 2 - (rect.x + rect.w / 2) * k, ty: height / 2 - (rect.y + rect.h / 2) * k });
  };
  if (target) go(target);
  const scene = sceneOf();
  if (scene) void ready.then(() => (window.__board as { scene(name: string): unknown }).scene(scene));
  return {
    goto: go,
    destroy() {
      render(html``, host);
      removeEventListener("keydown", onKey);
      window.__board = undefined;
      delete window.D;
    },
  };
}
