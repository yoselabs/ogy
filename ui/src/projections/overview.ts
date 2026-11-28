import type { Snapshot } from "../data/live";
import type { Graph } from "../graph/toGraph";
import type { Hint } from "../registry/types";
import type { Registry } from "../registry/resolve";

export interface KindCount {
  readonly kind: string;
  readonly count: number;
  readonly hint: Hint;
  readonly icon: string;
  readonly tone: string;
}

export interface AreaOverview {
  readonly key: string;
  readonly total: number;
  readonly kinds: readonly KindCount[];
}

export interface Overview {
  readonly version: string;
  readonly nodes: number;
  readonly edges: number;
  readonly dangling: number;
  readonly areas: readonly AreaOverview[];
  /** Kinds in the document with no registry row; each renders with the default and a "no view hint" mark. */
  readonly undeclared: readonly string[];
  readonly totals: Readonly<Record<string, number>> | null;
}

function numbers(table: Record<string, unknown>): Record<string, number> {
  return Object.fromEntries(
    Object.entries(table).filter((pair): pair is [string, number] => typeof pair[1] === "number"),
  );
}

export function overview(snapshot: Snapshot, graph: Graph, registry: Registry): Overview {
  const kinds = snapshot.inspection.ontology.kinds;
  const present = new Set<string>();
  const areas = [...graph.count()]
    .map(([key, table]): AreaOverview => {
      const rows = [...table].map(([kind, count]): KindCount => {
        present.add(kind);
        const view = registry.kind(kind, kinds[kind]);
        return { kind, count, hint: view.hint, icon: view.icon, tone: view.tone };
      });
      rows.sort(
        (a, b) =>
          registry.kind(a.kind, kinds[a.kind]).rank - registry.kind(b.kind, kinds[b.kind]).rank ||
          a.kind.localeCompare(b.kind),
      );
      return { key, total: rows.reduce((sum, row) => sum + row.count, 0), kinds: rows };
    })
    .sort((a, b) => a.key.localeCompare(b.key));
  return {
    version: snapshot.version,
    nodes: graph.nodes.size,
    edges: graph.edges.length,
    dangling: graph.dangling().length,
    areas,
    undeclared: registry.undeclared(present),
    totals: snapshot.standing ? numbers(snapshot.standing.totals) : null,
  };
}
