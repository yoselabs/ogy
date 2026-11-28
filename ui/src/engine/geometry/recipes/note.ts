import { BANDS, type Band, type BandName } from "../../bands/bands";
import type { Measurer } from "../../model/types";
import type { CardScene } from "../../projections/cards";
import { areaBadgeText, areaToneKey } from "../../model/areaTone";
import {
  AREAS_PAD,
  addText,
  type Counters,
  chipLine,
  type Env,
  emptyPiece,
  even,
  PAD,
  type Piece,
  titlePxOf,
} from "../blocks";
import type { CardGeom, PartGeom } from "../types";
import type { CardBuild } from "./types";

// The generic card of a kind that is not a workflow (goal, capability, actor, interface, entity, decision, rule, enum,
// quantity, setting, handler, dependency, principle, term, area, and any kind without a recipe row). Every band is laid out
// at its own unit and shows what CARD-SPEC lists for it: Areas a mark, Names the head (icon, name), Map adds the kind word,
// the sentence and the Map lines, Flow and Detail their lines. One outer rectangle serves every band.

/** The owner word of the area badge's chip part (`chip/area-badge/0`); paint makes that chip a link. */
const AREA_BADGE = "area-badge";
const WIDTHS = [330, 410, 490] as const;
/** A line is never narrower than its longest word up to 480 world units (CONTRACT D8); the card adds its padding at Map. */
const WIDTH_CAP = 480 + 2 * 8 * (1 / 0.45);
/** An aspect the card should not exceed (height over width) before a wider width is tried. */
const TALL = 0.8;

interface Laid {
  readonly piece: Piece;
  readonly head: number;
  readonly need: number;
}

const kindWord = (scene: CardScene): string => {
  const word = scene.hint === "default" ? `${scene.kind} · no view hint` : scene.kind;
  return scene.unlinked ? `${word} · not yet connected` : word;
};

function layoutBand(scene: CardScene, band: Band, width: number, measure: Measurer, counters: Counters): Laid {
  const env: Env = { u: band.u, titlePx: titlePxOf(band.name), measure, counters };
  const u = band.u;
  const pad = PAD * u;
  const iconW = even(titlePxOf(band.name) * u * 1.25);
  const textX = even(pad + iconW + 4 * u);
  const dot = scene.status ? even(6 * u) : 0;
  const piece = emptyPiece();
  piece.h = pad;
  if (band.name === "areas") {
    // a mark that still says its name: the kind's colour and the title in large type, no icon (an icon would set the height)
    const edge = even(AREAS_PAD * u);
    piece.h = edge;
    addText(env, piece, "head", "title", scene.title, edge, width - 2 * edge, 0);
    const strip = even(Math.max(piece.h, 6 * u) + edge);
    return { piece, head: strip, need: strip };
  }
  const textW = width - textX - pad - (dot ? dot + 4 * u : 0);
  addText(env, piece, "head", "title", scene.title, textX, textW, 2 * u);
  const showMore = band.name !== "names";
  if (showMore) addText(env, piece, "head", "chip", kindWord(scene), textX, textW, 2 * u);
  const head = even(Math.max(piece.h - (showMore ? 2 : 2) * u, pad + iconW) + pad);
  piece.h = head + pad;
  // a decision says which product and area it belongs to: a coloured pill, a link to the area's board (paint reads the owner word)
  const badged = scene.kind === "decision" && scene.area !== "";
  if (badged) {
    const label = band.name === "names" ? scene.area : areaBadgeText(scene.layer, scene.area);
    chipLine(env, piece, AREA_BADGE, null, [label], areaToneKey(scene.area), pad, width - 2 * pad, 2 * u);
  }
  if (showMore) {
    addText(env, piece, "card", "says", scene.says, pad, width - 2 * pad, 4 * u);
    const key = band.name === "map" ? "map" : band.name === "flow" ? "flow" : "detail";
    for (const line of scene.lines[key]) {
      addText(
        env,
        piece,
        "card",
        "says",
        line.word ? `${line.word} ${line.text}` : line.text,
        pad,
        width - 2 * pad,
        3 * u,
      );
    }
  }
  const body = showMore ? piece.h - (scene.says || scene.lines.map.length > 0 ? 3 * u : 0) : badged ? piece.h : head;
  return { piece, head, need: even(Math.max(head, body) + (showMore || badged ? pad : 0)) };
}

/** The part rectangles of a laid band: the card, its head, the icon box and the status dot. */
function place(scene: CardScene, band: Band, width: number, height: number, laid: Laid): CardGeom {
  const u = band.u;
  const pad = PAD * u;
  const iconW = even(titlePxOf(band.name) * u * 1.25);
  const parts: Record<string, PartGeom> = {
    card: { x: 0, y: 0, w: width, h: height, kind: "card", box: "card" },
    head: { x: 0, y: 0, w: width, h: laid.head, kind: "head", box: "card", tone: scene.tone },
  };
  if (band.name !== "areas") {
    parts.icon = { x: even(pad), y: even(pad), w: iconW, h: iconW, kind: "icon", box: "card", tone: scene.icon };
  }
  if (scene.status && band.name !== "areas") {
    const d = even(6 * u);
    parts.dot = { x: even(width - pad - d), y: even(pad), w: d, h: d, kind: "dot", box: "card", tone: scene.status };
  }
  for (const [id, part] of Object.entries(laid.piece.parts)) parts[id] = part;
  const cx = even(width / 2);
  const cy = even(height / 2);
  const ports = {
    card: { N: { x: cx, y: 0 }, E: { x: width, y: cy }, S: { x: cx, y: height }, W: { x: 0, y: cy } },
  };
  return { w: width, h: height, bodyTop: laid.head, parts, ports, texts: laid.piece.texts };
}

function build(scene: CardScene, width: number, measure: Measurer, counters: Counters) {
  const laid = BANDS.map((band) => ({ band, laid: layoutBand(scene, band, width, measure, counters) }));
  return { laid, height: even(Math.max(...laid.map((item) => item.laid.need))) };
}

/** The narrowest width (>= the first) whose card is not taller than TALL of it; else the one with the least area. */
function chooseWidth(scene: CardScene, measure: Measurer, counters: Counters): number {
  const floor = (() => {
    const u = BANDS[1]?.u ?? 5;
    const longest = Math.max(0, ...scene.title.split(/\s+/).map((word) => measure(word, titlePxOf("names") * u, true)));
    const areasU = BANDS[0]?.u ?? 20;
    const longestAreas = Math.max(
      0,
      ...scene.title.split(/\s+/).map((word) => measure(word, titlePxOf("areas") * areasU, true)),
    );
    const named = even(2 * PAD * u + titlePxOf("names") * u * 1.25 + 8 * u + (scene.status ? 10 * u : 0) + longest);
    // the area pill of a decision is never wrapped: the card is at least as wide as the pill at the Names band, which shows the area word alone (the other bands say layer / area)
    const pill =
      scene.kind === "decision" && scene.area !== ""
        ? even(4 * PAD * u + 2 * u + measure(scene.area, 11 * u, false))
        : 0;
    return Math.max(named, pill, even(2 * AREAS_PAD * areasU + longestAreas));
  })();
  const bodyFloor = (() => {
    const mapU = BANDS[2]?.u ?? 2.2;
    const words = [scene.says ?? "", ...scene.lines.map.map((l) => l.text), ...scene.lines.map.map((l) => l.word ?? "")]
      .join(" ")
      .split(/\s+/);
    return even(2 * PAD * mapU + Math.max(0, ...words.map((word) => measure(word, 11 * mapU, false))));
  })();
  let best = { width: 0, area: Number.POSITIVE_INFINITY };
  for (const base of WIDTHS) {
    const width = Math.min(WIDTH_CAP, Math.max(base, floor, bodyFloor));
    const { height } = build(scene, width, measure, counters);
    if (height <= TALL * width) return width;
    if (width * height < best.area) best = { width, area: width * height };
  }
  return best.width;
}

export function buildNoteCard(scene: CardScene, measure: Measurer, counters: Counters): CardBuild {
  const width = chooseWidth(scene, measure, counters);
  const { laid, height } = build(scene, width, measure, counters);
  const entries = laid.map(({ band, laid: item }) => [band.name, place(scene, band, width, height, item)] as const);
  return { w: width, h: height, geoms: Object.fromEntries(entries) as Record<BandName, CardGeom> };
}
