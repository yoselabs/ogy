// Plain shapes shared by geometry, router and paint. No behaviour, no imports: the one place the layers agree on words.

export type Side = "N" | "E" | "S" | "W";
export type Pt = readonly [number, number];

export interface Rect {
  readonly x: number;
  readonly y: number;
  readonly w: number;
  readonly h: number;
}

/** A port as the router sees it: a point on a box side, in world units. `id` is unique in one routing request. */
export interface RouterPort {
  readonly id: string;
  readonly x: number;
  readonly y: number;
  readonly side: Side;
}

/** A fixed rectangle with its ports. The router never moves it. */
export interface RouterBox extends Rect {
  readonly id: string;
  readonly ports: readonly RouterPort[];
}

export interface RouterEdge {
  readonly id: string;
  readonly from: string;
  readonly to: string;
  /** Per-edge hints; every one is optional and a router may ignore it. */
  readonly hints?: { readonly stub?: number };
}

export interface RouterInput {
  readonly boxes: readonly RouterBox[];
  readonly edges: readonly RouterEdge[];
  /** Straight length every route keeps at both ends, perpendicular to the box side. */
  readonly stub: number;
  /** The band's unit u (head 10u, corner 8u, hop 6u): sizes a router draws with; absent, it reads it off the stub. */
  readonly unit?: number;
  /** The region routes stay in (the card's body); detours run in the free strip under the boxes. */
  readonly bounds: Rect;
  /** Where a detour lane starts under the lowest box, and the pitch between lanes. */
  readonly lane: { readonly first: number; readonly pitch: number };
}

/** `at` is the crossing point; `seg` the index of the segment of `pts` the hop sits on. */
export interface Hop {
  readonly seg: number;
  readonly at: Pt;
  readonly over: string;
  /** The arc's radius when the room is less than the band's hop size; paint uses its own size without it. */
  readonly r?: number;
}

export interface RoutedEdge {
  readonly id: string;
  /** Orthogonal polyline, first point on the from port and last on the to port, before corner rounding. */
  readonly pts: readonly Pt[];
  readonly hops: readonly Hop[];
}

export interface RouterOutput {
  readonly routes: readonly RoutedEdge[];
}

export interface Camera {
  readonly scale: number;
  readonly tx: number;
  readonly ty: number;
}

/** The one text-measuring function, injected: canvas `measureText` in the page, a fake in tests. */
export type Measurer = (text: string, px: number, bold: boolean) => number;

/** A mark a lens puts on a card or on one of its parts (a colour class, never a position): paint reads it with the table. */
export interface LensMark {
  readonly cls: "m-gap" | "m-ok" | "m-wait" | "m-flow";
  readonly node: string;
  /** Part id inside the card (`step/ask`), or `card`. */
  readonly part: string;
  readonly row?: boolean;
  readonly tip?: string;
  /** A pill above the mark (counts at the bands without parts), or a numbered badge at its corner. */
  readonly pill?: string;
  readonly badge?: number;
}
