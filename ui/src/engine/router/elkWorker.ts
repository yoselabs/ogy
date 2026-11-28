import ELK from "elkjs/lib/elk.bundled.js";
import type { RouterInput, RouterOutput } from "../model/types";
import { createElkRouter } from "./elk";

// The worker entry: ELK runs here so the page thread never routes. One request in, one answer out, matched by id.

export interface WorkerRequest {
  readonly id: number;
  readonly input: RouterInput;
}

export type WorkerReply =
  | { readonly id: number; readonly output: RouterOutput }
  | { readonly id: number; readonly error: string };

const router = createElkRouter(new ELK());

self.onmessage = async (event: MessageEvent<WorkerRequest>) => {
  const { id, input } = event.data;
  try {
    const reply: WorkerReply = { id, output: await router.route(input) };
    self.postMessage(reply);
  } catch (error) {
    const reply: WorkerReply = { id, error: error instanceof Error ? error.message : String(error) };
    self.postMessage(reply);
  }
};
