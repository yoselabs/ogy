import type { Snapshot } from "../../contracts/snapshot";
import type { Graph } from "../graph/toGraph";
import type { Hint } from "../registry/types";
import type { Registry } from "../registry/resolve";

interface KindCount {
  readonly kind: string;
  readonly count: number;
  readonly hint: Hint;
  readonly icon: string;
  readonly tone: string;
}

export interface AreaOverview {
  readonly key: string;
  readonly total: number;
  /** The cards the area's board would draw (an area's frame and its terms are not cards): 0 means there is no board to open. */
  readonly cards: number;
  /** Decisions the standing facts say wait, and work rows (unbuilt, changed, unused) of the area; null when standing is unavailable. */
  readonly waiting: number | null;
  readonly owed: number | null;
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

const NOT_CARDS: ReadonlySet<string> = new Set(["area", "term"]);

export function overview(snapshot: Snapshot, graph: Graph, registry: Registry): Overview {
  const kinds = snapshot.inspection.ontology.kinds;
  const present = new Set<string>();
  const standing = snapshot.standing;
  const cards = new Map<string, number>();
  for (const node of graph.nodes.values()) {
    if (node.part || node.parent !== null || NOT_CARDS.has(node.kind)) continue;
    cards.set(node.area, (cards.get(node.area) ?? 0) + 1);
  }
  const within = (key: string, address: string): boolean => address.startsWith(`${key}/`);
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
      const waiting = standing
        ? Object.entries(standing.decisions).filter(([at, d]) => d.status === "waiting" && within(key, at)).length
        : null;
      const owed = standing ? standing.work.filter((row) => within(key, row.address)).length : null;
      const name = key.split("/")[1] ?? key;
      return {
        key,
        total: rows.reduce((sum, row) => sum + row.count, 0),
        cards: cards.get(name) ?? 0,
        waiting,
        owed,
        kinds: rows,
      };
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
