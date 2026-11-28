import { BANDS, type BandName } from "../../bands/bands";
import type { CameraControl } from "../../camera/camera";
import type { Camera, Pt, Rect } from "../../model/types";
import type { PaintEdge } from "../../paint/board";
import type { Focus } from "./focus";
import type { AreaBoard, Counters } from "./assemble";

// `window.__board`: the hooks the independent QA harness reads (CONTRACT section 5). It reports the same tables the page
// paints from and computes nothing of its own. Hooks of stages not built (hats, lenses) answer with what they are.

export interface AreaState {
  band: BandName;
  board: AreaBoard;
  camera: CameraControl;
  focus: Focus;
  settled: () => Promise<void>;
  readonly counters: Counters;
  fit(): Camera;
  pinned(): string | null;
}

const headOf = (edge: PaintEdge, u: number) => {
  const pts = (edge.pieces[edge.pieces.length - 1] as PaintEdge["pieces"][number]).pts;
  const tip = pts[pts.length - 1] as Pt;
  const prev = pts[pts.length - 2] as Pt;
  const len = Math.hypot(tip[0] - prev[0], tip[1] - prev[1]) || 1;
  const dir: Pt = [(tip[0] - prev[0]) / len, (tip[1] - prev[1]) / len];
  const name = Math.abs(dir[0]) > Math.abs(dir[1]) ? (dir[0] > 0 ? "E" : "W") : dir[1] > 0 ? "S" : "N";
  return { tip, base: [tip[0] - dir[0] * 10 * u, tip[1] - dir[1] * 10 * u], len: 10 * u, halfW: 4.5 * u, dir: name };
};

const endOf = (end: PaintEdge["from"]) => ({
  node: end.node,
  part: end.part,
  side: end.side,
  slot: end.slot,
  pt: end.pt,
});

function routesOf(state: AreaState): Record<string, unknown> {
  const model = state.board.models[state.band];
  const out: Record<string, unknown> = {};
  for (const edge of model.edges) {
    out[edge.id] = {
      pieces: edge.pieces.map((piece) => ({
        kind: piece.kind,
        pts: piece.pts,
        hops: piece.hops.map((h) => ({ seg: h.seg, at: h.at })),
      })),
      from: endOf(edge.from),
      to: endOf(edge.to),
      join: edge.join ? { node: edge.join.node, part: edge.join.part, side: edge.join.side, pt: edge.join.pt } : null,
      head: headOf(edge, model.table.u),
      label: edge.label,
      rollup: edge.members ? { count: edge.members.length, members: edge.members } : null,
    };
  }
  return out;
}

export function createAreaApi(state: AreaState, ready: Promise<void>) {
  const rectOf = (id: string): Rect | undefined => state.board.tables[state.band].nodes.find((n) => n.id === id)?.rect;
  const around = (ids: readonly string[]): Camera => {
    const rects = ids.flatMap((id) => (rectOf(id) ? [rectOf(id) as Rect] : []));
    const full = state.fit();
    if (rects.length === 0) return full;
    const x0 = Math.min(...rects.map((r) => r.x));
    const y0 = Math.min(...rects.map((r) => r.y));
    const x1 = Math.max(...rects.map((r) => r.x + r.w));
    const y1 = Math.max(...rects.map((r) => r.y + r.h));
    return fitTo({ x: x0, y: y0, w: x1 - x0, h: y1 - y0 }, state);
  };
  const find = (word: string): string => state.board.scene.cards.find((c) => c.address.endsWith(word))?.address ?? "";
  const scenes: Record<string, () => Camera> = {
    fit: () => state.fit(),
    "lend-borrow-33": () => around([find("/lend-tools"), find("/borrow"), find("handler/lend")]),
    "borrow-100": () => centred(find("/workflow/borrow"), 1),
    "borrow-127": () => centred(find("/workflow/borrow"), 1.27),
    "borrow-143": () => centred(find("/workflow/borrow"), 1.43),
  };
  const centred = (id: string, scale: number): Camera => {
    const r = rectOf(id);
    const [w, h] = [innerWidth, innerHeight];
    return r ? { scale, tx: w / 2 - (r.x + r.w / 2) * scale, ty: h / 2 - (r.y + r.h / 2) * scale } : state.fit();
  };
  return {
    version: 1 as const,
    stage: "slice-board",
    ready,
    counters: state.counters,
    bands: BANDS,
    pinned: () => state.pinned(),
    setScale(scale: number, wx?: number, wy?: number): BandName {
      state.camera.setScale(scale, wx, wy);
      return state.band;
    },
    setCamera: (next: Camera) => state.camera.set(next),
    getCamera: () => state.camera.get(),
    band: () => state.band,
    settled: () => state.settled(),
    nodes: () =>
      state.board.tables[state.band].nodes.map((node) => ({
        id: node.id,
        kind: node.kind,
        parent:
          node.kind === "area" ? null : (state.board.scene.cards.find((c) => c.address === node.id)?.layer ?? null),
        rect: node.rect,
      })),
    routes: () => routesOf(state),
    geom(band?: string) {
      const table = state.board.tables[(band ?? state.band) as BandName];
      return Object.fromEntries(
        Object.entries(table.cards).map(([id, card]) => [
          id,
          {
            w: card.w,
            h: card.h,
            bodyTop: card.bodyTop,
            parts: card.parts,
            ports: card.ports,
            borderPorts: {},
            texts: card.texts,
          },
        ]),
      );
    },
    scene(name: string): unknown {
      const make = scenes[name];
      if (!make) return { pending: name };
      state.camera.set(make());
      return state.camera.get();
    },
    hat: () => "all",
    lens: () => null,
    select: (address: string | null) => state.focus.select(address),
    warm: () => Promise.resolve(),
    info: () => ({
      nodes: state.board.scene.cards.length,
      links: state.board.scene.links.length,
      ...state.board.stats,
    }),
    state: () => ({
      camera: state.camera.get(),
      band: state.band,
      hat: "all",
      lens: null,
      hover: state.focus.hover(),
      selection: state.focus.selection(),
      pinned: state.pinned(),
    }),
  };
}

/** The camera that shows `rect` whole, centred, between the camera's limits and at most 1. */
export function fitTo(rect: Rect, state: { camera: CameraControl }, stage?: { width: number; height: number }): Camera {
  const { width, height } = stage ?? { width: innerWidth, height: innerHeight };
  void state;
  const margin = 24;
  const want = Math.min((width - 2 * margin) / rect.w, (height - 2 * margin) / rect.h);
  const scale = Math.max(0.05, Math.min(1, want));
  return { scale, tx: width / 2 - (rect.x + rect.w / 2) * scale, ty: height / 2 - (rect.y + rect.h / 2) * scale };
}
