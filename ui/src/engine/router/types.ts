import type { RouterInput, RouterOutput } from "../model/types";

/**
 * The one seam between geometry and arrows. Input: fixed boxes with ports (each with a side), edges naming a from and a
 * to port, per-edge hints. Output: an orthogonal polyline per edge, first point on the from port and last on the to
 * port, with the hops where it crosses another edge. A router never moves a box and never invents an attachment.
 * Implementations are swappable (ELK today; a fixed-box router such as libavoid can follow).
 */
export interface Router {
  route(input: RouterInput): Promise<RouterOutput>;
}
