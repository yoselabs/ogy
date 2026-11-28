import type { Snapshot } from "../../contracts/snapshot";
import type { Graph } from "../../engine/graph/toGraph";
import { registry } from "../../engine/registry/resolve";
import type { GridStats } from "../../engine/router/grid";
import { createGridPool, type GridPool, spawnGridWorker } from "../../engine/router/gridPool";
import { createWorkerRouter, spawnElkWorker } from "../../engine/router/workerRouter";
import { canvasMeasurer } from "../../engine/text/canvasMeasure";
import type { AreaDeps } from "../../engine/views/area/assemble";

// What the engine is given to draw a board from the loaded snapshot. The workers are made once for the page: a board that
// goes away leaves them for the next one.

let router: ReturnType<typeof createWorkerRouter> | null = null;
let pool: GridPool | null = null;

export function buildBoardDeps(snapshot: Snapshot, graph: Graph): AreaDeps {
  const kinds = snapshot.inspection.ontology.kinds;
  const standing = snapshot.standing;
  router ??= createWorkerRouter(spawnElkWorker());
  pool ??= createGridPool(spawnGridWorker, Math.min(6, Math.max(2, (navigator.hardwareConcurrency || 4) - 1)));
  const grid = pool;
  return {
    registry,
    kinds,
    graph,
    partsOf: (kind) => kinds[kind]?.parts ?? [],
    statusOf: (address) => {
      if (standing?.decisions[address]?.status === "waiting") return "waiting";
      const entry = standing?.entries[address];
      if (entry?.changed) return "changed";
      return entry?.source === "ai" ? "unagreed" : null;
    },
    measure: canvasMeasurer(getComputedStyle(document.body).fontFamily),
    router,
    grid: (stats: GridStats) => grid.router(stats),
    notice: snapshot.standingNote,
  };
}
