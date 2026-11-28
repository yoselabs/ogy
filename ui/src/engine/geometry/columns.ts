import type { WorkflowScene } from "../projections/workflow";

// Where the slots stand in columns: the order of the flow, shared by every band so a slot never changes its column.

export const slotOf = (part: string): string => part.split("/").slice(0, 2).join("/");

/** Column of each slot: the longest `then` path from the start; ends go in the column after the last step. */
export function columnsOf(scene: WorkflowScene): Map<string, number> {
  const steps = scene.slots.filter((slot) => slot.kind !== "end").map((slot) => slot.id);
  const depth = new Map<string, number>(steps.map((id) => [id, 0]));
  const forward = scene.links
    .map((link) => [slotOf(link.fromPart), slotOf(link.toPart)] as const)
    .filter(([from, to]) => depth.has(from) && depth.has(to) && from !== to);
  for (let pass = 0; pass < steps.length; pass++) {
    for (const [from, to] of forward) {
      const next = (depth.get(from) ?? 0) + 1;
      if (next > (depth.get(to) ?? 0) && next < steps.length) depth.set(to, next);
    }
  }
  const lastStep = Math.max(0, ...depth.values());
  const columns = new Map(depth);
  for (const slot of scene.slots) if (slot.kind === "end") columns.set(slot.id, lastStep + 1);
  return columns;
}

/** Room under the columns for the lanes of links that skip a column or go back: the router detours them there. */
export const LANE_FIRST = 24;
export const LANE_PITCH = 16;
export function laneRoom(scene: WorkflowScene, columns: ReadonlyMap<string, number>): number {
  const column = (part: string) => columns.get(slotOf(part)) ?? 0;
  const detours = scene.links.filter((link) => column(link.toPart) - column(link.fromPart) !== 1).length;
  return detours > 0 ? LANE_FIRST + LANE_PITCH * detours : 0;
}
