import { effect, signal } from "@preact/signals-core";
import { render } from "lit-html";
import { canvasMeasurer } from "../text/canvasMeasure";
import type { createStore } from "../store/store";
import type { Registry } from "../registry/resolve";
import { createWorkerRouter, spawnElkWorker } from "../router/workerRouter";
import { mountFlow, type Mounted } from "../views/flow";
import { routeOf } from "./router";
import { shell } from "./view";

// The view host: the hash picks the view, the store's snapshot feeds it. A view is mounted once per (route, snapshot);
// the previous one is destroyed first, and a mount that finishes after a newer route began is destroyed unseen.

export function startHost(host: HTMLElement, store: ReturnType<typeof createStore>, registry: Registry): void {
  const route = signal(routeOf(location.hash, registry.views()));
  addEventListener("hashchange", () => {
    route.value = routeOf(location.hash, registry.views());
  });
  let mounted: Mounted | null = null;
  let generation = 0;
  let router: ReturnType<typeof createWorkerRouter> | null = null;
  effect(() => {
    const current = route.value;
    const snapshot = store.snapshot.value;
    const graph = store.graph.value;
    generation += 1;
    const mine = generation;
    mounted?.destroy();
    mounted = null;
    if (current.view !== "flow" || !snapshot || !graph) {
      render(shell(store.summary.value, store.error.value), host);
      return;
    }
    const kinds = snapshot.inspection.ontology.kinds;
    router ??= createWorkerRouter(spawnElkWorker());
    const measure = canvasMeasurer(getComputedStyle(document.body).fontFamily);
    void mountFlow(host, current.address, { graph, partsOf: (kind) => kinds[kind]?.parts ?? [], measure, router }).then(
      (view) => {
        if (mine === generation) mounted = view;
        else view.destroy();
      },
    );
  });
}
