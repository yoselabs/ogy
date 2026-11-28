import type { BandName } from "../bands/bands";
import type { Rect, Side } from "../model/types";

// The geometry table: DATA, built once per (layout, band). Paint and router both read it and neither measures.
// Card-local coordinates have their origin at the card's top-left; every length is a world unit.

type PartKind = "card" | "head" | "slot" | "row" | "chip" | "badge" | "icon" | "dot";
export type TextRole = "title" | "says" | "row" | "chip" | "badge";

export interface PartGeom extends Rect {
  readonly kind: PartKind;
  /** The slot or card whose box carries this part's ports (a row's ports sit on its slot's border). */
  readonly box: string;
  /** A colour word for paint (a class `t-<tone>`): the end's result, the row's kind, the chip's entity kind. */
  readonly tone?: string;
}

export interface TextBlock {
  readonly part: string;
  readonly role: TextRole;
  readonly src: string;
  readonly lines: readonly string[];
  /** Left edge and first baseline, local. */
  readonly x: number;
  readonly y: number;
  readonly lineH: number;
  readonly px: number;
  readonly trunc: boolean;
}

export interface PortAnchor {
  readonly x: number;
  readonly y: number;
}

export interface CardGeom {
  readonly w: number;
  readonly h: number;
  /** Where the body starts: the routes, the slots and the lanes all live below this line. */
  readonly bodyTop: number;
  readonly parts: Readonly<Record<string, PartGeom>>;
  /** Slot 0 anchor of each side of each part. Rows have W and E only. */
  readonly ports: Readonly<Record<string, Readonly<Partial<Record<Side, PortAnchor>>>>>;
  readonly texts: readonly TextBlock[];
}

export interface NodeGeom {
  readonly id: string;
  readonly kind: string;
  readonly rect: Rect;
  /** The colour family of the card (a class `tone-<tone>`); an area frame has none. */
  readonly tone?: string;
  /** A decision with no link at all: drawn dashed with a "not yet connected" word. */
  readonly unlinked?: boolean;
}

export interface GeomTable {
  readonly band: BandName;
  readonly u: number;
  readonly nodes: readonly NodeGeom[];
  readonly cards: Readonly<Record<string, CardGeom>>;
}

export interface EndPort {
  readonly node: string;
  readonly part: string;
  readonly side: Side;
  readonly slot: number;
  /** World point of the attachment. */
  readonly pt: readonly [number, number];
  /** The part whose box the router attaches the port to. */
  readonly box: string;
}

export interface EdgeEnds {
  readonly id: string;
  readonly field: string;
  readonly fromAddress: string;
  readonly toAddress: string;
  readonly from: EndPort;
  readonly to: EndPort;
}
