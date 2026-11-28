import type { GridStats } from "./grid";
import type { GridReply, GridRequest } from "./gridWorker";
import type { Router } from "./types";

/** The slice of a Worker the pool talks to: a test gives it a fake, the page a module worker. */
export interface GridWorkerLike {
  onmessage: ((event: MessageEvent<GridReply>) => void) | null;
  onerror: ((event: ErrorEvent) => void) | null;
  postMessage(message: GridRequest): void;
}

export interface GridPool {
  /** A Router whose requests spread over the pool; the search's counters are added to `stats` as each answer arrives. */
  router(stats?: GridStats): Router;
}

/** A pool of grid-router workers: the bands of a board route side by side, off the page thread. A request goes to the idlest worker. */
export function createGridPool(spawn: () => GridWorkerLike, size: number): GridPool {
  const workers = Array.from({ length: Math.max(1, size) }, () => spawn());
  const busy = workers.map(() => 0);
  let next = 0;
  const open = new Map<
    number,
    { worker: number; stats?: GridStats; ok: (reply: GridReply) => void; fail: (error: Error) => void }
  >();
  workers.forEach((worker, index) => {
    worker.onmessage = (event) => {
      const reply = event.data;
      const waiting = open.get(reply.id);
      open.delete(reply.id);
      busy[index] = (busy[index] as number) - 1;
      waiting?.ok(reply);
    };
    worker.onerror = (event) => {
      for (const [id, waiting] of open) {
        if (waiting.worker !== index) continue;
        open.delete(id);
        waiting.fail(new Error(event.message || "grid worker failed"));
      }
      busy[index] = 0;
    };
  });
  return {
    router: (stats) => ({
      route: (input) =>
        new Promise((ok, fail) => {
          const worker = busy.indexOf(Math.min(...busy));
          busy[worker] = (busy[worker] as number) + 1;
          next += 1;
          const id = next;
          open.set(id, {
            worker,
            fail,
            ok: (reply) => {
              if ("error" in reply) return fail(new Error(reply.error));
              if (stats) {
                stats.routes += reply.stats.routes;
                stats.fallbacks += reply.stats.fallbacks;
                stats.failed.push(...reply.stats.failed);
              }
              ok(reply.output);
            },
          });
          (workers[worker] as GridWorkerLike).postMessage({ id, input });
        }),
    }),
  };
}

export const spawnGridWorker = (): GridWorkerLike =>
  new Worker(new URL("./gridWorker.ts", import.meta.url), { type: "module" }) as unknown as GridWorkerLike;
