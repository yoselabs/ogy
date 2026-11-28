import { mountBoard } from "./area/board";
import { mountFlow } from "./flow";
import type { ViewPlugin } from "./types";

/** Every canvas view that has code. A `VIEWS` row without a plugin here opens the overview. Add a view: add a row. */
export const PLUGINS: readonly ViewPlugin[] = [
  { id: "board", mount: (host, params, deps) => mountBoard(host, params[0] ?? "", deps, params[1]) },
  { id: "flow", mount: (host, params, deps) => mountFlow(host, params[0] ?? "", deps) },
];
