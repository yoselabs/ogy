import type { Graph } from "../graph/toGraph";
import type { Measurer } from "../model/types";
import type { PartsOf } from "../projections/workflow";
import type { Registry } from "../registry/resolve";
import type { GridStats } from "../router/grid";
import type { Router } from "../router/types";

// The view plugin contract (architecture review 4.2): a view declares its route in the registry (`VIEWS`) and is mounted
// by id; the host knows no view by name. `params` are the route pattern's captured groups, in order.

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

export interface Mounted {
  destroy(): void;
  /** Move to another address of the same open view (a link followed inside it); absent when the view builds again instead. */
  goto?(address: string | null): void;
}

export interface ViewPlugin {
  /** The id of the `VIEWS` row whose route opens this view. */
  readonly id: string;
  mount(host: HTMLElement, params: readonly string[], deps: ViewDeps): Promise<Mounted>;
}
