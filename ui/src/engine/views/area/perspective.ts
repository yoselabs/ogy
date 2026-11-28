import { render } from "lit-html";
import type { BandName } from "../../bands/bands";
import type { CameraControl } from "../../camera/camera";
import type { Measurer } from "../../model/types";
import type { BoardModel } from "../../paint/board";
import { paintLens } from "../../paint/lens";
import { type LensFacts, lensFacts } from "../../projections/lenses";
import { lensBase, marksOf } from "../../projections/lensMarks";
import { isShown } from "../../projections/perspective";
import type { PartsOf } from "../../projections/workflow";
import { SPECS } from "../../registry/perspectives";
import type { Registry } from "../../registry/resolve";
import type { Graph } from "../../graph/toGraph";
import type { Layers } from "../layers";
import type { AreaBoard } from "./assemble";
import type { Chrome, ChromeView, PanelSection } from "./chrome";
import type { Focus } from "./focus";
import { createHatModels } from "./hatModel";
import { LENSES_BUILT, lensPanel } from "./lensPanel";

// The perspective of the board: the hat (which kinds and links are drawn, on which layout), the lens (a mark layer that
// recolours, never moves) and what follows from a switch: the layer fades by class, the camera stays, the selection stays
// (or the selected card is drawn as a ghost and a note says why), the toolbar and the lens panel follow. The layouts are
// built once (the first switch to a new one waits for it); a hat switch paints from tables already built.

const HAT_LABELS: Readonly<Record<string, string>> = {
  business: "Business",
  design: "Design",
  build: "Build",
  operate: "Operate",
  all: "All",
};
const LENS_LABELS: Readonly<Record<string, string>> = {
  coverage: "Coverage",
  waiting: "Waiting",
  workflow: "One workflow",
};

export interface Perspective {
  hat(): string;
  lens(): string | null;
  layout(): string;
  /** The model of the current hat and layout in one band, with the selected card as a ghost when the hat hides it. */
  model(band: BandName): BoardModel;
  /** Switch hat: at once when its layout is built, else after it is. */
  setHat(hat: string): Promise<string>;
  /** Switch lens; one whose data or hat refuses it keeps the old one and says why in the toolbar. */
  setLens(lens: string | null): string | null;
  /** The marks, the dimming, the toolbar and the panel again: after a band change, a camera move or a selection. */
  refresh(): void;
  /** Only the toolbar's band and zoom readout (a camera move: nothing is painted again). */
  tick(): void;
  /** Repaint when the selection hid or showed a ghost. */
  selectionChanged(): void;
  attach(layers: Layers): void;
  pending(): Promise<unknown>;
  facts(): LensFacts;
}

export interface PerspectiveDeps {
  readonly board: AreaBoard;
  readonly graph: Graph;
  readonly registry: Registry;
  readonly measure: Measurer;
  readonly partsOf: PartsOf;
  readonly statusOf: (address: string) => string | null;
  readonly viewport: SVGGElement;
  readonly focus: Focus;
  readonly camera: CameraControl;
  readonly chrome: Chrome;
  readonly band: () => BandName;
  readonly defect: string | null;
}

const humanize = (key: string): string => {
  const words = key.replace(/[-_]+/g, " ").trim();
  return words ? words.charAt(0).toUpperCase() + words.slice(1) : key;
};

export function createPerspective(d: PerspectiveDeps): Perspective {
  const { board, viewport } = d;
  const dropped = d.defect?.startsWith("drop-field:") ? d.defect.slice("drop-field:".length) : null;
  const models = createHatModels(board, d.registry, d.measure, dropped);
  let hat = "all";
  let layout = SPECS.all.layout as string;
  let lens: string | null = null;
  let refusal: string | null = null;
  let painted: string | null = null;
  let layers: Layers | null = null;
  let switching: Promise<unknown> = Promise.resolve();
  const cache: { facts?: LensFacts; view?: ChromeView } = {};
  const spec = () => SPECS[hat as keyof typeof SPECS];
  const facts = (): LensFacts => {
    cache.facts ??= lensFacts(d.graph, [...board.cards.keys()], d.partsOf, d.statusOf);
    return cache.facts;
  };
  const lensGroup = document.createElementNS("http://www.w3.org/2000/svg", "g");
  lensGroup.setAttribute("class", "lens-layer");
  const nameOf = (address: string): string => {
    const card = board.cards.get(address);
    if (card) return card.title;
    const node = d.graph.node(address);
    return node?.title ?? humanize(node?.key ?? address.slice(address.lastIndexOf("/") + 1));
  };
  const ghostOf = (): string | null => {
    const sel = d.focus.selection();
    return sel && board.cards.has(sel) && !isShown(spec(), board.cards.get(sel)) ? sel : null;
  };
  const offered = (id: string): boolean => spec().lenses.includes(id as never) && LENSES_BUILT.includes(id);
  const model = (band: BandName): BoardModel => {
    painted = ghostOf();
    return models.model(hat, layout, band, painted);
  };

  /** The workflow the One-workflow lens follows: the one named by the lens, else the selected one, else the first drawn. */
  const workflowFor = (shown: BoardModel): string | null => {
    const wanted = lens?.startsWith("workflow:") ? lens.slice("workflow:".length) : d.focus.selection();
    const drawn = shown.table.nodes
      .filter((n) => n.kind === "workflow")
      .sort((a, b) => a.rect.y - b.rect.y || a.rect.x - b.rect.x);
    return drawn.find((n) => n.id === wanted)?.id ?? drawn[0]?.id ?? null;
  };
  const lit = (workflow: string): Set<string> => {
    const out = new Set([workflow]);
    for (const step of facts().stepsOf(workflow)) for (const c of facts().carriers(step.address)) out.add(c);
    for (const link of board.scene.allLinks) {
      if (link.fromCard === workflow && link.toCard) out.add(link.toCard);
      if (link.toCard === workflow && link.fromCard) out.add(link.fromCard);
    }
    return out;
  };
  const dim = (workflow: string | null): void => {
    const on = lens !== null && lensBase(lens) === "workflow" && workflow !== null ? lit(workflow) : null;
    for (const el of viewport.querySelectorAll(".card,.edge,.label")) {
      const card = el.classList.contains("card");
      const ends = [el.getAttribute("data-from-node"), el.getAttribute("data-to-node")];
      const off =
        on !== null &&
        (card ? !on.has(el.getAttribute("data-node") ?? "") : !ends.every((e) => e !== null && on.has(e)));
      el.classList.toggle("lens-dim", off);
    }
  };
  const sections = (workflow: string | null): { title: string; sections: PanelSection[] } | null => {
    if (!lens) return null;
    return lensPanel(lensBase(lens), {
      facts: facts(),
      name: nameOf,
      workflow,
      cardOf: (a) => board.cards.get(a)?.address ?? a,
    });
  };
  const refresh = (): void => {
    const band = d.band();
    const shown = models.model(hat, layout, band, ghostOf());
    const workflow = workflowFor(shown);
    const marks = lens
      ? marksOf({
          lens,
          parts: band === "flow" || band === "detail",
          shown: new Set(shown.table.nodes.filter((n) => n.kind !== "area").map((n) => n.id)),
          facts: facts(),
          name: nameOf,
          workflow,
        })
      : [];
    if (lensGroup.parentNode !== viewport || viewport.lastElementChild !== lensGroup) viewport.append(lensGroup);
    render(paintLens(shown.table, marks, d.measure), lensGroup);
    dim(workflow);
    const ghost = ghostOf();
    const view: ChromeView = {
      band,
      scale: d.camera.get().scale,
      hats: Object.keys(HAT_LABELS).map((id, i) => ({ id, label: HAT_LABELS[id] as string, key: String(i + 1) })),
      hat,
      lenses: Object.keys(LENS_LABELS).map((id) => ({ id, label: LENS_LABELS[id] as string, offered: offered(id) })),
      lens,
      refusal,
      panel: sections(workflow),
      note: ghost
        ? `${nameOf(ghost)} is not drawn in the ${HAT_LABELS[hat]} hat. It stays selected so you keep your place; its links are in the quick look.`
        : null,
    };
    cache.view = view;
    d.chrome.update(view);
  };
  const repaint = (): void => {
    layers?.show(d.band(), true);
    d.focus.reapply();
    refresh();
  };
  /** Where the selected card stands in a layout, as the centre of its rectangle (null: no selection, or the layout does not hold it). */
  const centreOf = (layoutId: string): { x: number; y: number } | null => {
    const sel = d.focus.selection();
    const r = sel ? board.built.get(layoutId)?.layout.rect[sel] : undefined;
    return r ? { x: r.x + r.w / 2, y: r.y + r.h / 2 } : null;
  };
  const apply = (next: string): string => {
    const from = centreOf(layout);
    const cam = d.camera.get();
    hat = next;
    layout = SPECS[next as keyof typeof SPECS].layout;
    refusal = null;
    if (lens && !offered(lensBase(lens))) lens = null;
    if (d.defect === "clear-selection-on-hat") d.focus.clear();
    // a hat that stands on another layout moves the cards: the camera follows, so the selected card stays under the same screen point
    const to = centreOf(layout);
    if (from && to)
      d.camera.set({
        scale: cam.scale,
        tx: cam.tx + (from.x - to.x) * cam.scale,
        ty: cam.ty + (from.y - to.y) * cam.scale,
      });
    repaint();
    return hat;
  };
  return {
    hat: () => hat,
    lens: () => lens,
    layout: () => layout,
    model,
    setHat(next) {
      if (!(next in SPECS) || next === hat) return Promise.resolve(hat);
      const want = SPECS[next as keyof typeof SPECS].layout;
      if (board.built.has(want)) return Promise.resolve(apply(next));
      switching = board.ensure(want).then(() => apply(next));
      return switching as Promise<string>;
    },
    setLens(next) {
      if (next === lens) return lens;
      if (next === null) {
        lens = null;
        refusal = null;
      } else {
        const base = lensBase(next);
        const why =
          !(base in LENS_LABELS) || !LENSES_BUILT.includes(base)
            ? `the ${base} lens is not built yet`
            : !spec().lenses.includes(base as never)
              ? `the ${HAT_LABELS[hat]} hat has no ${LENS_LABELS[base]} lens`
              : facts().refusal(base);
        refusal = why ? `${LENS_LABELS[base] ?? base} lens: ${why}` : null;
        if (!why) lens = next;
      }
      refresh();
      return lens;
    },
    refresh,
    tick() {
      if (cache.view) d.chrome.update({ ...cache.view, band: d.band(), scale: d.camera.get().scale });
    },
    selectionChanged() {
      if (ghostOf() !== painted) repaint();
      else refresh();
    },
    attach(next) {
      layers = next;
    },
    pending: () => switching,
    facts,
  };
}
