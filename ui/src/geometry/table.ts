import { BANDS, type Band, type BandName, bandByName } from "../bands/bands";
import type { Measurer, Side } from "../model/types";
import type { SlotSpec, WorkflowScene } from "../projections/workflow";
import { type Counters, type Env, emptyPiece, even, PAD, type Piece, translate } from "./blocks";
import { columnsOf, laneRoom, slotOf } from "./columns";
import { type Head, layoutHead } from "./head";
import { layoutSlot } from "./slots";
import type { CardGeom, GeomTable, PartGeom, PortAnchor } from "./types";

// The geometry tables: DATA, built once per (layout, band) and never again. Every band lays the card out at its own
// lowest zoom (unit `u`, text 11u) inside ONE outer rectangle that is the same in every band (CONTRACT C4): the columns
// stand where the Flow band puts them, and the height is the tallest any band needs.

/** Where the workflow's card stands in the world (the margin keeps the first view clear of the stage edge). */
export const CARD_ORIGIN = { x: 60, y: 60 } as const;

const SLOT_W = 168;
const END_W = 150;
const COLUMN_GAP = 110;
const STACK_GAP = 36;
/** Between the frame's border and the first or last column: room for the inner piece of an arrow (a run of 22u at Map, 49 world units). */
const EDGE_MARGIN = 56;

interface Plan {
  readonly band: Band;
  readonly env: Env;
  readonly head: Head;
  readonly laid: ReadonlyMap<string, Piece>;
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

/** Slot sizes are the Flow band's, in world units, for every band (the columns never move). */
const slotWidth = (slot: SlotSpec): number => even((slot.kind === "end" ? END_W : SLOT_W) * bandByName("flow").u);

/** Areas and Names show the card as a mark and a name: no slots, so their large text never sets the card's height. */
function plan(scene: WorkflowScene, band: Band, width: number, measure: Measurer, counters: Counters): Plan {
  const env: Env = { u: band.u, measure, counters };
  const head = layoutHead(env, scene, band.name, width);
  const bare = band.name === "areas" || band.name === "names";
  const laid = new Map<string, Piece>();
  if (!bare) for (const slot of scene.slots) laid.set(slot.id, layoutSlot(env, slot, band.name, slotWidth(slot)));
  return { band, env, head, laid };
}

const STACK = even(STACK_GAP * bandByName("flow").u);

interface Frame {
  readonly columns: ReadonlyMap<string, number>;
  readonly colSlots: readonly (readonly SlotSpec[])[];
  readonly colX: readonly number[];
  readonly width: number;
  readonly lane: number;
}

function frameOf(scene: WorkflowScene): Frame {
  const flow = bandByName("flow");
  const columns = columnsOf(scene);
  const count = Math.max(0, ...columns.values()) + 1;
  const colSlots = Array.from({ length: count }, (_, c) => scene.slots.filter((slot) => columns.get(slot.id) === c));
  const colW = colSlots.map((slots) => Math.max(0, ...slots.map(slotWidth)));
  const gap = even(COLUMN_GAP * flow.u);
  const colX: number[] = [];
  let x = EDGE_MARGIN;
  for (const w of colW) {
    colX.push(x);
    x += w + gap;
  }
  return { columns, colSlots, colX, width: even(x - gap + EDGE_MARGIN), lane: laneRoom(scene, columns) };
}

/** The height a band needs: its head, the tallest column, the lanes under it and the padding. */
function needOf(plans: Plan, frame: Frame): number {
  const heights = frame.colSlots.map((slots) =>
    slots.reduce((sum, slot, i) => sum + (plans.laid.get(slot.id)?.h ?? 0) + (i ? STACK : 0), 0),
  );
  if (plans.laid.size === 0) return even(plans.head.bodyTop);
  return even(plans.head.bodyTop + PAD * plans.band.u + Math.max(0, ...heights) + frame.lane + PAD * plans.band.u);
}

function place(
  scene: WorkflowScene,
  p: Plan,
  frame: Frame,
  height: number,
  centres?: ReadonlyMap<string, number>,
): CardGeom {
  const { band } = p;
  const pad = PAD * band.u;
  const parts: Record<string, PartGeom> = {
    card: { x: 0, y: 0, w: frame.width, h: height, kind: "card", box: "card" },
  };
  const out = emptyPiece();
  translate(p.head.piece, 0, 0, out);
  Object.assign(parts, out.parts);
  const texts = [...out.texts];
  const top = p.head.bodyTop + pad;
  const bottom = height - frame.lane - pad;
  const placedY = new Map<string, number>();
  const barycentre = (slot: SlotSpec): number => {
    const ys = scene.links
      .filter((link) => slotOf(link.toPart) === slot.id)
      .flatMap((link) => {
        const from = parts[link.fromPart];
        return from ? [from.y + from.h / 2] : [];
      });
    return ys.length ? ys.reduce((a, b) => a + b, 0) / ys.length : Number.POSITIVE_INFINITY;
  };
  frame.colSlots.forEach((slots, c) => {
    if (p.laid.size === 0) return;
    // a band after Detail keeps every slot's centre where Detail put it, so the straight corridor of a border port is the same
    // in every band (CONTRACT section 4); the slot only grows or shrinks around its centre
    const fixed = (id: string): number => centres?.get(id) ?? 0;
    const ordered = centres
      ? [...slots].sort((a, b) => fixed(a.id) - fixed(b.id))
      : c > 0
        ? [...slots].sort((a, b) => barycentre(a) - barycentre(b))
        : slots;
    const total = ordered.reduce((sum, slot, i) => sum + (p.laid.get(slot.id)?.h ?? 0) + (i ? STACK : 0), 0);
    let y = centres ? top : even(top + (bottom - top - total) / 2);
    for (const slot of ordered) {
      const item = p.laid.get(slot.id) as Piece;
      if (centres) y = Math.max(y, Math.min(bottom - item.h, even(fixed(slot.id) - item.h / 2)));
      const shifted = emptyPiece();
      translate(item, frame.colX[c] ?? 0, y, shifted);
      Object.assign(parts, shifted.parts);
      texts.push(...shifted.texts);
      placedY.set(slot.id, y);
      y += item.h + STACK;
    }
  });
  const ports: Record<string, Partial<Record<Side, PortAnchor>>> = {};
  for (const [id, rect] of Object.entries(parts)) {
    if (rect.kind === "chip" || rect.kind === "badge" || rect.kind === "head") ports[id] = {};
    else ports[id] = anchors(rect, parts[rect.box] ?? rect, rect.kind === "row");
  }
  return { w: frame.width, h: height, bodyTop: p.head.bodyTop, parts, ports, texts };
}

export interface Built {
  readonly tables: Readonly<Record<BandName, GeomTable>>;
  readonly rect: { readonly x: number; readonly y: number; readonly w: number; readonly h: number };
}

/** All five band tables for one workflow scene: laid out once each, the outer rectangle the same in every band. */
export function buildBandTables(scene: WorkflowScene, measure: Measurer, counters: Counters): Built {
  const frame = frameOf(scene);
  const plans = BANDS.map((band) => plan(scene, band, frame.width, measure, counters));
  const height = Math.max(...plans.map((p) => needOf(p, frame)));
  const rect = { ...CARD_ORIGIN, w: frame.width, h: height };
  const detail = plans.find((p) => p.band.name === "detail") as Plan;
  const fullest = place(scene, detail, frame, height);
  const centres = new Map(
    Object.entries(fullest.parts)
      .filter(([, part]) => part.kind === "slot")
      .map(([id, part]) => [id, part.y + part.h / 2] as const),
  );
  const entries = plans.map((p) => {
    const card = p === detail ? fullest : place(scene, p, frame, height, centres);
    const table: GeomTable = {
      band: p.band.name,
      u: p.band.u,
      nodes: [{ id: scene.address, kind: "workflow", rect }],
      cards: { [scene.address]: card },
    };
    return [p.band.name, table] as const;
  });
  return { tables: Object.fromEntries(entries) as Record<BandName, GeomTable>, rect };
}
