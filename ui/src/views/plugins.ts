import { mountBoard } from "./area/board";
import type { ViewPlugin } from "./types";

/** Every canvas view that has code. A `VIEWS` row without a plugin here opens the overview. Add a view: add a row. */
export const PLUGINS: readonly ViewPlugin[] = [
  { id: "board", mount: (host, params, deps) => mountBoard(host, params[0] ?? "", deps, params[1]) },
  // `#/flow/<workflow address>` is the area board of that workflow's area with the workflow selected and centred
  {
    id: "flow",
    mount: (host, params, deps) => {
      const address = params[0] ?? "";
      return mountBoard(host, deps.graph.node(address)?.area ?? "", deps, address);
    },
  },
];
