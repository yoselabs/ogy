import type { RouterOutput } from "../model/types";
import type { WorkerReply, WorkerRequest } from "./elkWorker";
import type { Router } from "./types";

/** The slice of a Worker the proxy talks to: a test gives it a fake, the page a module worker. */
export interface WorkerLike {
  onmessage: ((event: MessageEvent<WorkerReply>) => void) | null;
  onerror: ((event: ErrorEvent) => void) | null;
  postMessage(message: WorkerRequest): void;
}

/** A Router that runs in a worker. Requests are matched to replies by id; a worker error rejects every open request. */
export function createWorkerRouter(worker: WorkerLike): Router {
  let next = 0;
  const open = new Map<number, { ok: (output: RouterOutput) => void; fail: (error: Error) => void }>();
  worker.onmessage = (event) => {
    const reply = event.data;
    const waiting = open.get(reply.id);
    open.delete(reply.id);
    if (!waiting) return;
    if ("error" in reply) waiting.fail(new Error(reply.error));
    else waiting.ok(reply.output);
  };
  worker.onerror = (event) => {
    for (const waiting of open.values()) waiting.fail(new Error(event.message || "router worker failed"));
    open.clear();
  };
  return {
    route: (input) =>
      new Promise((ok, fail) => {
        next += 1;
        const id = next;
        open.set(id, { ok, fail });
        worker.postMessage({ id, input });
      }),
  };
}

export const spawnElkWorker = (): WorkerLike =>
  new Worker(new URL("./elkWorker.ts", import.meta.url), { type: "module" }) as unknown as WorkerLike;
