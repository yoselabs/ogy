import type { Graph } from "../graph/toGraph";
import type { Measurer } from "../model/types";
import type { PartsOf } from "../projections/workflow";
import type { Router } from "../router/types";

// The view plugin contract (architecture review 4.2): a view declares its route in the registry (`VIEWS`) and is mounted
// by id; the host knows no view by name. `params` are the route pattern's captured groups, in order.

export interface ViewDeps {
  readonly graph: Graph;
  readonly partsOf: PartsOf;
  readonly measure: Measurer;
  readonly router: Router;
  /** A line the page shows as it is (for example `standing unavailable: <reason>`), or null. */
  readonly notice: string | null;
}

export interface Mounted {
  destroy(): void;
}

export interface ViewPlugin {
  /** The id of the `VIEWS` row whose route opens this view. */
  readonly id: string;
  mount(host: HTMLElement, params: readonly string[], deps: ViewDeps): Promise<Mounted>;
}
