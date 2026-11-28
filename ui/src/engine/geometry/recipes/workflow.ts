import { BANDS, type BandName } from "../../bands/bands";
import type { Measurer } from "../../model/types";
import type { WorkflowScene } from "../../projections/workflow";
import type { Counters } from "../blocks";
import { buildBandTables } from "../table";
import type { CardGeom } from "../types";
import type { CardBuild } from "./types";

// The workflow card: a frame with steps and ends inside (geometry/table.ts builds its five bands). This recipe only hands
// the result to the board in the shape every recipe gives: one outer size, the local geometry per band.
export function buildWorkflowCard(scene: WorkflowScene, measure: Measurer, counters: Counters): CardBuild {
  const built = buildBandTables(scene, measure, counters);
  const geoms = Object.fromEntries(
    BANDS.map((band) => [band.name, built.tables[band.name].cards[scene.address] as CardGeom] as const),
  ) as Record<BandName, CardGeom>;
  return { w: built.rect.w, h: built.rect.h, geoms };
}
