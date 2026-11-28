import type { Graph } from "../graph/toGraph";
import type { Measurer } from "../model/types";
import type { PartsOf } from "../projections/workflow";
import type { Registry } from "../registry/resolve";
import type { GridStats } from "../router/grid";
import type { Router } from "../router/types";

// What a board is given to draw: the graph, the measurer, the routers and the registry. A front end builds it from a snapshot.

export interface ViewDeps {
  readonly graph: Graph;
  readonly partsOf: PartsOf;
  readonly measure: Measurer;
  readonly router: Router;
  /** The grid router for the links between cards; the page gives a pool of workers, a test the router in the thread. */
  readonly grid?: (stats: GridStats) => Router;
  /** The registry (kinds, fields, recipes), the ontology's kinds and the standing facts' lifecycle word of an entry. */
  readonly registry: Registry;
  readonly kinds: Readonly<Record<string, { readonly parts?: readonly string[] }>>;
  readonly statusOf: (address: string) => string | null;
  /** A line the page shows as it is (for example `standing unavailable: <reason>`), or null. */
  readonly notice: string | null;
}
