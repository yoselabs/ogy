import { type Band, bandByName } from "../bands/bands";
import type { Measurer } from "../model/types";
import type { WorkflowScene } from "../projections/workflow";
import { buildFlowCard, type Counters } from "./flowTable";
import type { GeomTable } from "./types";

/** Where the workflow's card stands in the world (the margin keeps the first view clear of the stage edge). */
export const CARD_ORIGIN = { x: 60, y: 60 } as const;

export interface Built {
  readonly table: GeomTable;
  readonly band: Band;
}

/** The Flow band's geometry table for one workflow scene: built once, read by paint and by the router input. */
export function buildFlowTable(scene: WorkflowScene, measure: Measurer, counters: Counters): Built {
  const band = bandByName("flow");
  const card = buildFlowCard(scene, band, measure, counters);
  const table: GeomTable = {
    band: band.name,
    u: band.u,
    nodes: [{ id: scene.address, kind: "workflow", rect: { ...CARD_ORIGIN, w: card.w, h: card.h } }],
    cards: { [scene.address]: card },
  };
  return { table, band };
}
