import { computed, signal } from "@preact/signals-core";
import type { Snapshot } from "../data/live";
import { type Overview, overview } from "../projections/overview";
import type { Registry } from "../registry/resolve";
import { type Graph, toGraph } from "../graph/toGraph";

// View state as signals: the snapshot comes from the data layer, everything else is derived from it with `computed`.
export function createStore(registry: Registry) {
  const snapshot = signal<Snapshot | null>(null);
  const error = signal<string | null>(null);
  const graph = computed<Graph | null>(() => (snapshot.value ? toGraph(snapshot.value.inspection) : null));
  const summary = computed<Overview | null>(() => {
    const current = snapshot.value;
    const built = graph.value;
    return current && built ? overview(current, built, registry) : null;
  });
  return {
    snapshot,
    error,
    graph,
    summary,
    accept(next: Snapshot) {
      snapshot.value = next;
      error.value = null;
    },
    fail(reason: unknown) {
      error.value = reason instanceof Error ? reason.message : String(reason);
    },
  };
}

export type Store = ReturnType<typeof createStore>;
