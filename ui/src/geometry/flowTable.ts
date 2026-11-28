import type { Band } from "../bands/bands";
import type { Measurer, Side } from "../model/types";
import type { SlotSpec, WorkflowScene } from "../projections/workflow";
import { wrapText } from "../text/wrap";
import type { CardGeom, PartGeom, PortAnchor, TextBlock, TextRole } from "./types";

// The Flow band's geometry for one workflow card: a header, the slots (steps, ends) in columns, the rows inside a step.
// Everything is laid out once, in layout pixels times the band unit `u`; text is wrapped here and never again.

export const even = (n: number): number => Math.round(n / 2) * 2;

/** Layout constants in layout pixels (multiplied by `u`). */
const PAD = 8;
const SLOT_W = 192;
const END_W = 168;
const COLUMN_GAP = 132;
const STACK_GAP = 36;
const ROW_GAP = 5;
const ROW_PAD = 5;
const TITLE_PX = 14;
const BODY_PX = 11;

export interface Counters {
  wrap: number;
}

interface Placed {
  readonly texts: TextBlock[];
  readonly parts: Record<string, PartGeom>;
  readonly h: number;
  readonly w: number;
}

interface Env {
  readonly u: number;
  readonly measure: Measurer;
  readonly counters: Counters;
}

function block(
  env: Env,
  part: string,
  role: TextRole,
  src: string,
  x: number,
  top: number,
  width: number,
): { block: TextBlock | null; h: number } {
  const bold = role === "title";
  const px = (bold ? TITLE_PX : BODY_PX) * env.u;
  const wrapped = wrapText(src, {
    measure: (text, size) => env.measure(text, size, bold),
    width,
    fontPx: px,
    minPx: px,
    capWidth: width,
  });
  env.counters.wrap += 1;
  if (wrapped.lines.length === 0) return { block: null, h: 0 };
  const lineH = px * (bold ? 1.25 : 1.3);
  return {
    block: {
      part,
      role,
      src,
      lines: wrapped.lines,
      x,
      y: top + lineH / 2 + px * 0.35,
      lineH,
      px,
      trunc: wrapped.truncated,
    },
    h: lineH * wrapped.lines.length,
  };
}

/** One slot (step or end) at local origin (0,0): its title, sentence, chip and rows. Placed later by translation. */
function layoutSlot(env: Env, slot: SlotSpec): Placed {
  const pad = PAD * env.u;
  const width = even((slot.kind === "end" ? END_W : SLOT_W) * env.u);
  const inner = width - 2 * pad;
  const texts: TextBlock[] = [];
  const parts: Record<string, PartGeom> = {};
  let y = pad;
  const add = (role: TextRole, src: string | null, part: string, x: number, w: number, gap: number) => {
    if (!src) return;
    const made = block(env, part, role, src, x, y, w);
    if (made.block) texts.push(made.block);
    y += made.h + gap;
  };
  add("title", slot.title, slot.id, pad, inner, 2 * env.u);
  add("says", slot.says, slot.id, pad, inner, 4 * env.u);
  add("chip", slot.chip, slot.id, pad, inner, 4 * env.u);
  const rowW = inner;
  for (const row of slot.rows) {
    const top = y;
    const made = block(
      env,
      row.id,
      "row",
      row.text,
      pad + ROW_PAD * env.u,
      top + ROW_PAD * env.u,
      rowW - 2 * ROW_PAD * env.u,
    );
    const h = even((made.h || 0) + 2 * ROW_PAD * env.u);
    if (made.block) texts.push(made.block);
    parts[row.id] = { x: even(pad), y: even(top), w: even(rowW), h, kind: "row", box: slot.id };
    y = even(top) + h + ROW_GAP * env.u;
  }
  const h = even(slot.rows.length > 0 ? y - ROW_GAP * env.u + pad : y - 4 * env.u + pad);
  return { texts, parts, h, w: width };
}

const slotOf = (part: string): string => part.split("/").slice(0, 2).join("/");

/** Column of each slot: the longest `then` path from the start; ends go in the column after the last step. */
function columnsOf(scene: WorkflowScene): Map<string, number> {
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
function laneRoom(scene: WorkflowScene, columns: ReadonlyMap<string, number>): number {
  const column = (part: string) => columns.get(part.split("/").slice(0, 2).join("/")) ?? 0;
  const detours = scene.links.filter((link) => column(link.toPart) - column(link.fromPart) !== 1).length;
  return detours > 0 ? LANE_FIRST + LANE_PITCH * detours : 0;
}

function anchors(rect: PartGeom, ownerRect: PartGeom, row: boolean): Partial<Record<Side, PortAnchor>> {
  const cx = even(rect.x + rect.w / 2);
  const cy = even(rect.y + rect.h / 2);
  if (row) return { W: { x: ownerRect.x, y: cy }, E: { x: ownerRect.x + ownerRect.w, y: cy } };
  return {
    N: { x: cx, y: rect.y },
    E: { x: rect.x + rect.w, y: cy },
    S: { x: cx, y: rect.y + rect.h },
    W: { x: rect.x, y: cy },
  };
}

export function buildFlowCard(scene: WorkflowScene, band: Band, measure: Measurer, counters: Counters): CardGeom {
  const env: Env = { u: band.u, measure, counters };
  const pad = PAD * env.u;
  const laid = new Map(scene.slots.map((slot) => [slot.id, layoutSlot(env, slot)]));
  const columns = columnsOf(scene);
  const count = Math.max(0, ...columns.values()) + 1;
  const colSlots = Array.from({ length: count }, (_, c) => scene.slots.filter((slot) => columns.get(slot.id) === c));
  const colH = colSlots.map((slots) =>
    slots.reduce((sum, s, i) => sum + (laid.get(s.id)?.h ?? 0) + (i ? even(STACK_GAP * env.u) : 0), 0),
  );
  const colW = colSlots.map((slots) => Math.max(0, ...slots.map((s) => laid.get(s.id)?.w ?? 0)));
  const gap = even(COLUMN_GAP * env.u);
  const innerW = colW.reduce((a, b) => a + b, 0) + gap * (count - 1);
  const width = even(innerW + 2 * pad * 2);
  const head: { texts: TextBlock[]; h: number } = { texts: [], h: 0 };
  const inner = width - 2 * pad;
  const title = block(env, "head", "title", scene.title, pad, pad, inner);
  const says = block(env, "head", "says", scene.says ?? "", pad, pad + title.h + 2 * env.u, inner);
  for (const made of [title, says]) if (made.block) head.texts.push(made.block);
  const headH = even(pad + title.h + (says.h ? 2 * env.u + says.h : 0) + pad);
  const bodyH = Math.max(0, ...colH);
  const height = even(headH + pad + bodyH + laneRoom(scene, columns) + pad);
  const parts: Record<string, PartGeom> = {
    card: { x: 0, y: 0, w: width, h: height, kind: "card", box: "card" },
    head: { x: 0, y: 0, w: width, h: headH, kind: "head", box: "card" },
  };
  const texts: TextBlock[] = [...head.texts];
  let x = even(2 * pad);
  // A slot stands at the mean height of the rows that lead to it, so links run level and cross less.
  const barycentre = (slot: SlotSpec): number => {
    const ys = scene.links
      .filter((link) => slotOf(link.toPart) === slot.id)
      .flatMap((link) => {
        const from = parts[link.fromPart];
        return from ? [from.y + from.h / 2] : [];
      });
    return ys.length ? ys.reduce((a, b) => a + b, 0) / ys.length : Number.POSITIVE_INFINITY;
  };
  colSlots.forEach((slots, c) => {
    if (c > 0) slots.sort((a, b) => barycentre(a) - barycentre(b));
    let y = even(headH + pad + (bodyH - (colH[c] ?? 0)) / 2);
    for (const slot of slots) {
      const item = laid.get(slot.id) as Placed;
      parts[slot.id] = { x, y, w: item.w, h: item.h, kind: "slot", box: slot.id };
      for (const [id, rect] of Object.entries(item.parts)) parts[id] = { ...rect, x: rect.x + x, y: rect.y + y };
      for (const text of item.texts) texts.push({ ...text, x: text.x + x, y: text.y + y });
      y += item.h + even(STACK_GAP * env.u);
    }
    x += (colW[c] ?? 0) + gap;
  });
  const ports: Record<string, Partial<Record<Side, PortAnchor>>> = {};
  for (const [id, rect] of Object.entries(parts)) {
    ports[id] = anchors(rect, parts[rect.box] ?? rect, rect.kind === "row");
  }
  ports.head = {};
  return { w: width, h: height, parts, ports, texts };
}
