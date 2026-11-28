import { render, svg } from "lit-html";
import { BANDS, type BandName } from "../../bands/bands";
import type { GeomTable } from "../../geometry/types";
import { hrefOf } from "../../model/links";
import type { Camera } from "../../model/types";
import { paintCard } from "../../paint/board";
import type { CardScene, ModelLink } from "../../projections/cards";
import type { QuickLink, QuickPicture, QuickView } from "./view";

// The quick look (CONTRACT C13), as logic and data: a panel one band deeper than the canvas, built from the stored per-band
// tables and the card scene, never measured again. `band` is the canvas band + 1 (after Detail: `facts`, the sentence, every
// line and every link). Zoom-to-this fits the card and Backspace goes back; the panel can be pinned; Esc closes it. The
// engine only says what the panel shows (`QuickView`); the front end draws it and sends the commands back.

type QlBand = BandName | "facts";
const ORDER: readonly QlBand[] = ["areas", "names", "map", "flow", "detail", "facts"];
const HISTORY = 20;

export interface QuickLookDeps {
  readonly tables: Readonly<Record<BandName, GeomTable>>;
  readonly cards: ReadonlyMap<string, CardScene>;
  /** Every link of the model that touches a card of the area: the panel lists each, so none is lost whatever the hat draws. */
  readonly links: readonly ModelLink[];
  readonly band: () => BandName;
  readonly camera: { get(): Camera; set(c: Camera): void };
  readonly stage: () => { width: number; height: number };
  readonly rectOf: (address: string) => { x: number; y: number; w: number; h: number } | undefined;
  readonly clear: () => void;
  /** Where the panel's view goes: a view, or null when the panel is closed. */
  readonly onView: (view: QuickView | null) => void;
  /** `?defect=panel-fixed-detail` makes the panel show Detail whatever the canvas shows (the harness proves C13 bites). */
  readonly fixedDetail?: boolean;
}

export interface QuickLook {
  show(address: string | null): void;
  refresh(): void;
  pinned(): string | null;
  step(direction: -1 | 1): void;
  zoom(): void;
  pin(): void;
  close(): void;
  dispose(): void;
}

const last = (address: string): string => address.slice(address.lastIndexOf("/") + 1);

export function createQuickLook(deps: QuickLookDeps): QuickLook {
  let node: string | null = null;
  let offset = 0;
  let pin: string | null = null;
  const history: Camera[] = [];

  const bandBelow = (): QlBand => ORDER[Math.max(1, Math.min(5, ORDER.indexOf(deps.band()) + 1 + offset))] as QlBand;
  const bandOf = (): QlBand => (deps.fixedDetail ? "detail" : bandBelow());
  const picture = (address: string, band: BandName): QuickPicture | null => {
    const table = deps.tables[band];
    const geom = table.cards[address];
    const nodeGeom = table.nodes.find((item) => item.id === address);
    if (!geom || !nodeGeom) return null;
    const lo = BANDS.find((b) => b.name === band)?.lo ?? 1;
    const s = Math.min(lo, 360 / geom.w, 420 / geom.h);
    const local = { ...nodeGeom, rect: { ...nodeGeom.rect, x: 0, y: 0 } };
    return {
      width: Math.round(geom.w * s),
      height: Math.round(geom.h * s),
      viewBox: `0 0 ${geom.w} ${geom.h}`,
      paint: (target) => render(svg`${paintCard(local, geom, band, table.u)}`, target),
    };
  };
  const linkOf = (l: ModelLink, from: string): QuickLink => {
    const out = l.fromCard === from;
    const other = out ? l.toAddress : l.fromAddress;
    const name = deps.cards.get(out ? (l.toCard ?? "") : (l.fromCard ?? ""))?.title ?? last(other);
    return { key: l.key, field: l.field, dir: out ? "out" : "in", name, href: hrefOf(other) };
  };
  const draw = (): void => {
    if (!node && !pin) {
      deps.onView(null);
      return;
    }
    const address = node ?? (pin as string);
    const band = bandOf();
    const card = deps.cards.get(address);
    const facts = band === "facts";
    deps.onView({
      address,
      title: card?.title ?? last(address),
      band,
      kind: facts ? (card?.kind ?? "workflow") : null,
      status: facts ? (card?.status ?? null) : null,
      says: facts ? (card?.says ?? "") : null,
      lines: facts ? (card?.lines.detail ?? []).map((l) => ({ word: l.word ?? null, text: l.text })) : [],
      links: deps.links.filter((l) => l.fromCard === address || l.toCard === address).map((l) => linkOf(l, address)),
      pinned: pin === address,
      picture: facts ? null : picture(address, band as BandName),
    });
  };
  const zoom = (): void => {
    const address = node ?? pin;
    const rect = address ? deps.rectOf(address) : undefined;
    if (!address || !rect) return;
    const q = bandOf();
    const target = BANDS.find((b) => b.name === (q === "facts" ? "detail" : q)) ?? (BANDS[3] as (typeof BANDS)[number]);
    const { width, height } = deps.stage();
    const fit = Math.min((width - 120) / rect.w, (height - 140) / rect.h);
    let s = Math.max(target.lo * 1.06, Math.min(fit, target.hi * 0.92));
    const now = deps.camera.get();
    const next = (k: number): Camera => ({
      scale: k,
      tx: width / 2 - (rect.x + rect.w / 2) * k,
      ty: height / 2 - (rect.y + rect.h / 2) * k,
    });
    const first = next(s);
    // already there: go to the band's reading scale instead, so the button always does something
    if (
      Math.abs(now.scale - first.scale) < 1e-6 &&
      Math.abs(now.tx - first.tx) < 1e-6 &&
      Math.abs(now.ty - first.ty) < 1e-6
    ) {
      s = Math.abs(now.scale - target.lo * 1.06) > 1e-6 ? target.lo * 1.06 : target.hi * 0.92;
    }
    history.push(now);
    if (history.length > HISTORY) history.shift();
    deps.camera.set(next(s));
  };
  // on the way down, before the focus handler selects: the Enter that opens the panel does not also zoom
  const onKey = (e: KeyboardEvent): void => {
    if (e.key === "Escape") {
      pin = null;
      node = null;
      draw();
    } else if (e.key === "Enter" && node) {
      e.preventDefault();
      zoom();
    } else if (e.key === "Backspace" && history.length > 0) {
      e.preventDefault();
      deps.camera.set(history.pop() as Camera);
    }
  };
  addEventListener("keydown", onKey, true);
  return {
    show(address) {
      if (address !== node) offset = 0;
      node = address;
      draw();
    },
    refresh: draw,
    pinned: () => pin,
    step(direction) {
      const next = ORDER.indexOf(deps.band()) + 1 + offset + direction;
      if (next >= 1 && next <= 5) offset += direction;
      draw();
    },
    zoom,
    pin() {
      const address = node ?? pin;
      pin = pin === address ? null : address;
      draw();
    },
    close() {
      pin = null;
      deps.clear();
    },
    dispose: () => removeEventListener("keydown", onKey, true),
  };
}
