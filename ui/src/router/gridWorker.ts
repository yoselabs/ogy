import type { RouterInput, RouterOutput } from "../model/types";
import { createGridRouter, type GridStats } from "./grid";

// The grid router's worker entry: one request in, one answer out (with the search's counters), matched by id.

export interface GridRequest {
  readonly id: number;
  readonly input: RouterInput;
}

export type GridReply =
  | { readonly id: number; readonly output: RouterOutput; readonly stats: GridStats }
  | { readonly id: number; readonly error: string };

self.onmessage = async (event: MessageEvent<GridRequest>) => {
  const { id, input } = event.data;
  const stats: GridStats = { routes: 0, fallbacks: 0, failed: [] };
  try {
    const reply: GridReply = { id, output: await createGridRouter(stats).route(input), stats };
    self.postMessage(reply);
  } catch (error) {
    const reply: GridReply = { id, error: error instanceof Error ? error.message : String(error) };
    self.postMessage(reply);
  }
};
