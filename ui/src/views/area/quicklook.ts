import { html, nothing, render, svg, type TemplateResult } from "lit-html";
import { BANDS, type BandName } from "../../bands/bands";
import type { GeomTable } from "../../geometry/types";
import type { Camera } from "../../model/types";
import { paintCard } from "../../paint/board";
import type { CardScene, ModelLink } from "../../projections/cards";
import { hrefOf } from "../../model/links";

// The quick look (CONTRACT C13): a panel one band deeper than the canvas, built from the stored per-band tables and the
// card scene, never measured again. `data-band` is the canvas band + 1 (after Detail: `facts`, the sentence, every line and
// every link). Zoom-to-this fits the card and Backspace goes back; the panel can be pinned; Esc closes it. CSP-safe: the
// panel is a `popover="manual"` element placed by CSS, its picture an svg with width, height and viewBox attributes.

type QlBand = BandName | "facts";
const ORDER: readonly QlBand[] = ["areas", "names", "map", "flow", "detail", "facts"];
const HISTORY = 20;

export interface QuickLookDeps {
  readonly host: HTMLElement;
  readonly tables: Readonly<Record<BandName, GeomTable>>;
  readonly cards: ReadonlyMap<string, CardScene>;
  /** Every link of the model that touches a card of the area: the panel lists each, so none is lost whatever the hat draws. */
  readonly links: readonly ModelLink[];
  readonly band: () => BandName;
  readonly camera: { get(): Camera; set(c: Camera): void };
  readonly stage: () => { width: number; height: number };
  readonly rectOf: (address: string) => { x: number; y: number; w: number; h: number } | undefined;
  readonly clear: () => void;
  /** `?defect=panel-fixed-detail` makes the panel show Detail whatever the canvas shows (the harness proves C13 bites). */
  readonly fixedDetail?: boolean;
}

export interface QuickLook {
  show(address: string | null): void;
  refresh(): void;
  pinned(): string | null;
}

const last = (address: string): string => address.slice(address.lastIndexOf("/") + 1);

function link(l: ModelLink, from: string, cards: ReadonlyMap<string, CardScene>): TemplateResult {
  const out = l.fromCard === from;
  const other = out ? l.toAddress : l.fromAddress;
  const name = cards.get(out ? (l.toCard ?? "") : (l.fromCard ?? ""))?.title ?? last(other);
  return html`<div class="ql-link" data-link=${l.key} data-dir=${out ? "out" : "in"}>
    <span class="ql-f">${l.field}</span> ${out ? "to" : "from"} <a class="ql-name" href=${hrefOf(other)}>${name}</a></div>`;
}

export function createQuickLook(deps: QuickLookDeps): QuickLook {
  const panel = document.createElement("div");
  panel.id = "quicklook";
  panel.setAttribute("popover", "manual");
  deps.host.append(panel);
  let node: string | null = null;
  let offset = 0;
  let pin: string | null = null;
  const history: Camera[] = [];

  const bandOf = (): QlBand => (deps.fixedDetail ? "detail" : bandBelow());
  const bandBelow = (): QlBand => ORDER[Math.max(1, Math.min(5, ORDER.indexOf(deps.band()) + 1 + offset))] as QlBand;
  const picture = (address: string, band: BandName): TemplateResult | typeof nothing => {
    const table = deps.tables[band];
    const geom = table.cards[address];
    const nodeGeom = table.nodes.find((item) => item.id === address);
    if (!geom || !nodeGeom) return nothing;
    const lo = BANDS.find((b) => b.name === band)?.lo ?? 1;
    const s = Math.min(lo, 360 / geom.w, 420 / geom.h);
    const local = { ...nodeGeom, rect: { ...nodeGeom.rect, x: 0, y: 0 } };
    return html`<svg class="ql-svg" width=${Math.round(geom.w * s)} height=${Math.round(geom.h * s)} viewBox=${`0 0 ${geom.w} ${geom.h}`}>${svg`${paintCard(local, geom, band, table.u)}`}</svg>`;
  };
  const body = (address: string, band: QlBand): TemplateResult => {
    const card = deps.cards.get(address);
    const links = deps.links.filter((l) => l.fromCard === address || l.toCard === address);
    const list = html`<div class="ql-links"><div class="ql-lh">Every link of this card</div>${links.map((l) => link(l, address, deps.cards))}</div>`;
    if (band !== "facts") return html`<div class="ql-scroll">${picture(address, band)}</div>${list}`;
    const lines = card?.lines.detail ?? [];
    return html`<div class="ql-facts"><div class="ql-says">${card?.says ?? ""}</div>
      <div class="ql-meta">${card?.kind ?? "workflow"}${card?.status ? ` · ${card.status}` : ""}</div>
      ${lines.map((l) => html`<div class="ql-line">${l.word ?? ""} ${l.text}</div>`)}</div>${list}`;
  };
  const draw = (): void => {
    if (!node && !pin) {
      if (panel.matches(":popover-open")) panel.hidePopover();
      return;
    }
    const address = node ?? (pin as string);
    const band = bandOf();
    const name = deps.cards.get(address)?.title ?? address.slice(address.lastIndexOf("/") + 1);
    panel.setAttribute("data-node", address);
    panel.setAttribute("data-band", band);
    render(
      html`<div class="ql-head"><span class="ql-title">${name}</span><span class="ql-band">${band}</span>
        <button class="ql-step" data-dir="-1" title="Look one band up">&minus;</button>
        <button class="ql-step" data-dir="1" title="Look one band down">+</button>
        <button class="ql-zoom" title="Zoom to this (Enter); Backspace goes back">zoom</button>
        <button class="ql-pin" title="Pin">${pin === address ? "unpin" : "pin"}</button>
        <button class="ql-close" title="Close (Esc)">close</button></div>${body(address, band)}`,
      panel,
    );
    if (!panel.matches(":popover-open")) panel.showPopover();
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
  panel.addEventListener("click", (e) => {
    const button = (e.target as Element).closest("button");
    if (!button) return;
    if (button.classList.contains("ql-zoom")) zoom();
    else if (button.classList.contains("ql-pin")) {
      const address = node ?? pin;
      pin = pin === address ? null : address;
      draw();
    } else if (button.classList.contains("ql-close")) {
      pin = null;
      deps.clear();
    } else if (button.classList.contains("ql-step")) {
      const next = ORDER.indexOf(deps.band()) + 1 + offset + Number(button.getAttribute("data-dir"));
      if (next >= 1 && next <= 5) offset += Number(button.getAttribute("data-dir"));
      draw();
    }
  });
  // on the way down, before the focus handler selects: the Enter that opens the panel does not also zoom
  addEventListener(
    "keydown",
    (e) => {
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
    },
    true,
  );
  return {
    show(address) {
      if (address !== node) offset = 0;
      node = address;
      draw();
    },
    refresh: draw,
    pinned: () => pin,
  };
}
