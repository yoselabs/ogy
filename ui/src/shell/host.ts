import { effect, signal } from "@preact/signals-core";
import { html, render } from "lit-html";
import type { GridStats } from "../router/grid";
import type { Registry } from "../registry/resolve";
import { createGridPool, type GridPool, spawnGridWorker } from "../router/gridPool";
import { createWorkerRouter, spawnElkWorker } from "../router/workerRouter";
import type { createStore } from "../store/store";
import { canvasMeasurer } from "../text/canvasMeasure";
import { PLUGINS } from "../views/plugins";
import type { Mounted } from "../views/types";
import { routeOf } from "./router";
import { notFound, shell } from "./view";

// The view host: the hash picks a view plugin by id, the store's snapshot feeds it. Mounts run one after another: the
// previous view is destroyed before the next one starts, and a mount that finishes after a newer route began is
// destroyed unseen, so a stale view never blanks the page of the current one.

export function startHost(host: HTMLElement, store: ReturnType<typeof createStore>, registry: Registry): void {
  const route = signal(routeOf(location.hash, registry.views()));
  addEventListener("hashchange", () => {
    route.value = routeOf(location.hash, registry.views());
  });
  let mounted: Mounted | null = null;
  let generation = 0;
  let queue: Promise<void> = Promise.resolve();
  let router: ReturnType<typeof createWorkerRouter> | null = null;
  let pool: GridPool | null = null;
  let last: { snapshot: unknown; view: string | null; area: string | undefined } | null = null;
  effect(() => {
    const current = route.value;
    const snapshot = store.snapshot.value;
    const graph = store.graph.value;
    const summary = store.summary.value;
    const error = store.error.value;
    const plugin = PLUGINS.find((item) => item.id === current.view);
    // a route that differs only in its address (a link inside the board) moves the open board instead of building it again
    const same = last && last.snapshot === snapshot && last.view === current.view && last.area === current.params[0];
    last = { snapshot, view: current.view, area: current.params[0] };
    if (same && mounted?.goto) {
      mounted.goto(current.params[1] ?? null);
      return;
    }
    generation += 1;
    const mine = generation;
    queue = queue.then(async () => {
      mounted?.destroy();
      mounted = null;
      if (mine !== generation) return;
      if (current.unknown !== undefined) {
        render(notFound(current.unknown), host);
        return;
      }
      if (!plugin || !snapshot || !graph) {
        render(shell(summary, error, snapshot?.standingNote ?? null), host);
        return;
      }
      const kinds = snapshot.inspection.ontology.kinds;
      router ??= createWorkerRouter(spawnElkWorker());
      pool ??= createGridPool(spawnGridWorker, Math.min(6, Math.max(2, (navigator.hardwareConcurrency || 4) - 1)));
      const grid = pool;
      const standing = snapshot.standing;
      const statusOf = (address: string): string | null => {
        if (standing?.decisions[address]?.status === "waiting") return "waiting";
        const entry = standing?.entries[address];
        if (entry?.changed) return "changed";
        return entry?.source === "ai" ? "unagreed" : null;
      };
      const deps = {
        registry,
        kinds,
        statusOf,
        graph,
        partsOf: (kind: string) => kinds[kind]?.parts ?? [],
        measure: canvasMeasurer(getComputedStyle(document.body).fontFamily),
        router,
        grid: (stats: GridStats) => grid.router(stats),
        notice: snapshot.standingNote,
      };
      try {
        const view = await plugin.mount(host, current.params, deps);
        if (mine === generation) mounted = view;
        else view.destroy();
      } catch (failure) {
        const reason = failure instanceof Error ? failure.message : String(failure);
        render(html`<main class="shell"><p class="error" role="alert" data-state="error">${reason}</p></main>`, host);
      }
    });
  });
}
