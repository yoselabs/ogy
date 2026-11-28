import { BANDS, type BandName } from "../bands/bands";
import type { CameraControl } from "../camera/camera";
import type { EdgeEnds, GeomTable } from "../geometry/types";
import type { Camera, RoutedEdge } from "../model/types";

// `window.__board`: the hooks the independent QA harness reads (CONTRACT section 5). It reports the same tables the page
// paints from; it computes nothing of its own. Hooks for stages that are not built answer `{pending}`.

interface Counters {
  wrap: number;
  geom: number;
  layout: number;
  route: number;
  label: number;
  paint: number;
}

/** What one band holds: its table, the ends of its links and their routes, all built once and never touched by a zoom. */
export interface BandData {
  readonly table: GeomTable;
  readonly ends: readonly EdgeEnds[];
  readonly routes: readonly RoutedEdge[];
}

export interface BoardState {
  band: BandName;
  data: Readonly<Record<BandName, BandData>> | null;
  camera: CameraControl | null;
  /** Resolves when the cross-fade of the last band change is done. */
  settled: () => Promise<void>;
  hover: string | null;
  readonly counters: Counters;
  fit(): Camera;
}

export interface BoardApi {
  readonly version: 1;
  readonly stage: string;
  readonly ready: Promise<void>;
  readonly counters: Counters;
  readonly bands: typeof BANDS;
  setScale(scale: number, wx?: number, wy?: number): BandName;
  setCamera(camera: Camera): void;
  getCamera(): Camera;
  band(): BandName;
  settled(): Promise<void>;
  nodes(): unknown[];
  routes(): Record<string, unknown>;
  geom(band?: string): Record<string, unknown>;
  scene(name: string): unknown;
  hat(hat?: string): string;
  lens(lens?: string | null): string | null;
  select(address: string | null): void;
  state(): unknown;
}

function need<T>(value: T | null, what: string): T {
  if (value === null) throw new Error(`board: ${what} is not built yet`);
  return value;
}

function routeTable(state: BoardState): Record<string, unknown> {
  const table: Record<string, unknown> = {};
  const here = state.data?.[state.band];
  for (const route of here?.routes ?? []) {
    const ends = here?.ends.find((item) => item.id === route.id);
    table[route.id] = {
      pieces: [{ kind: "inner", pts: route.pts, hops: route.hops.map((hop) => ({ seg: hop.seg, at: hop.at })) }],
      from: ends
        ? { node: ends.from.node, part: ends.from.part, side: ends.from.side, slot: ends.from.slot, pt: ends.from.pt }
        : null,
      to: ends
        ? { node: ends.to.node, part: ends.to.part, side: ends.to.side, slot: ends.to.slot, pt: ends.to.pt }
        : null,
      join: null,
      rollup: null,
    };
  }
  return table;
}

function geomOf(state: BoardState, band?: string): Record<string, unknown> {
  const table = state.data?.[(band ?? state.band) as BandName]?.table;
  if (!table) return {};
  return Object.fromEntries(
    Object.entries(table.cards).map(([id, card]) => [
      id,
      { w: card.w, h: card.h, bodyTop: card.bodyTop, parts: card.parts, ports: card.ports, texts: card.texts },
    ]),
  );
}

export function createBoardApi(state: BoardState, ready: Promise<void>): BoardApi {
  const camera = () => need(state.camera, "the camera");
  const scenes: Record<string, () => Camera> = {
    fit: () => state.fit(),
    "borrow-100": () => ({ scale: 1, tx: 16, ty: 16 }),
    "borrow-127": () => ({ scale: 1.27, tx: 16, ty: 16 }),
    "borrow-143": () => ({ scale: 1.43, tx: 16, ty: 16 }),
  };
  return {
    version: 1,
    stage: "slice-bands",
    ready,
    counters: state.counters,
    bands: BANDS,
    setScale(scale, wx, wy) {
      camera().setScale(scale, wx, wy);
      return state.band;
    },
    setCamera: (next) => camera().set(next),
    getCamera: () => camera().get(),
    band: () => state.band,
    settled: () => state.settled(),
    nodes: () =>
      (state.data?.[state.band].table.nodes ?? []).map((node) => ({
        id: node.id,
        kind: node.kind,
        parent: null,
        rect: node.rect,
      })),
    routes: () => routeTable(state),
    geom: (band) => geomOf(state, band),
    scene(name) {
      const make = scenes[name];
      if (!make) return { pending: name };
      camera().set(make());
      return camera().get();
    },
    hat: () => "all",
    lens: () => null,
    select: () => undefined,
    state: () => ({
      camera: camera().get(),
      band: state.band,
      hat: "all",
      lens: null,
      hover: state.hover,
      selection: null,
      pinned: null,
    }),
  };
}
