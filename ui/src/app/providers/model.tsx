import { createContext, type ReactNode, useContext, useMemo } from "react";
import { useSnapshot } from "../../api/queries";
import type { Snapshot } from "../../contracts/snapshot";
import { type Graph, toGraph } from "../../engine/graph/toGraph";

// The loaded document as the pages see it: the snapshot and the graph built from it once. A failed reload keeps the
// last good snapshot and carries the reason, so the page shows both.

export type Model =
  | { readonly status: "loading"; readonly error: null }
  | { readonly status: "failed"; readonly error: string }
  | { readonly status: "ready"; readonly error: string | null; readonly snapshot: Snapshot; readonly graph: Graph };

const Context = createContext<Model>({ status: "loading", error: null });

export function ModelProvider({ children }: { children: ReactNode }) {
  const query = useSnapshot();
  const snapshot = query.data;
  const graph = useMemo(() => (snapshot ? toGraph(snapshot.inspection) : null), [snapshot]);
  const error = query.error ? query.error.message : null;
  const value = useMemo<Model>(
    () =>
      snapshot && graph
        ? { status: "ready", error, snapshot, graph }
        : error
          ? { status: "failed", error }
          : { status: "loading", error: null },
    [snapshot, graph, error],
  );
  return <Context value={value}>{children}</Context>;
}

export const useModel = (): Model => useContext(Context);
