import type { PaintEdge } from "../../paint/board";
import { findHops, type HopMiss } from "../../router/hops";

/**
 * The hops of one band, found across every piece of every edge together (outer pieces from the grid router, inner pieces
 * from ELK or the straight joins): a crossing of a world route and an inner route is a crossing like any other.
 */
export function withBandHops(edges: readonly PaintEdge[], u: number): { edges: PaintEdge[]; missed: HopMiss[] } {
  const flat = edges.flatMap((edge) => edge.pieces.map((piece) => ({ edge: edge.id, pts: piece.pts })));
  const { hops, missed } = findHops(flat, u);
  let at = 0;
  const out = edges.map((edge) => ({
    ...edge,
    pieces: edge.pieces.map((piece) => ({ ...piece, hops: hops[at++] ?? [] })),
  }));
  return { edges: out, missed };
}
