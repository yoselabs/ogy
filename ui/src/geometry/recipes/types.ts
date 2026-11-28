import type { BandName } from "../../bands/bands";
import type { CardGeom } from "../types";

/** What a per-kind recipe gives the layout: the one outer size and the card's local geometry for every band. */
export interface CardBuild {
  readonly w: number;
  readonly h: number;
  readonly geoms: Readonly<Record<BandName, CardGeom>>;
}
