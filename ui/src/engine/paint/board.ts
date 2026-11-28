import { nothing, svg, type TemplateResult } from "lit-html";
import type { CardGeom, EndPort, GeomTable, NodeGeom, PartGeom, TextBlock } from "../geometry/types";
import type { Hop, Pt } from "../model/types";
import { areaOf, boardHref, hrefOf } from "../model/links";
import { iconPath } from "../registry/icons";
import { shapeOf } from "./path";

// Paint of the whole board in one band: area frames, cards, arrows and their labels, from the table and the routes only.
// It never measures, wraps or routes, and writes no `style` attribute (the CSP forbids it): positions are attributes,
// colours are classes that app.css maps to board.css tokens. Interaction toggles classes on what is painted here.

export interface PaintLabel {
  readonly x: number;
  readonly y: number;
  readonly w: number;
  readonly h: number;
  readonly text: string;
}

export interface PaintEdge {
  readonly id: string;
  readonly field: string;
  readonly tone: string;
  readonly fromAddress: string;
  readonly toAddress: string;
  readonly fromNode: string;
  readonly toNode: string;
  /** `from>field>to` keys of the links a roll-up holds; null for a single link. */
  readonly members: readonly string[] | null;
  readonly from: EndPort;
  readonly to: EndPort;
  /** The point on a frame's border where the outer and the inner piece meet, or null. */
  readonly join: EndPort | null;
  /** In travel order; the arrowhead sits on the last piece. */
  readonly pieces: readonly PaintPiece[];
  readonly label: PaintLabel | null;
}

export interface PaintPiece {
  readonly kind: "outer" | "inner";
  readonly pts: readonly Pt[];
  readonly hops: readonly Hop[];
}

/** One link on a card as a dot inside a field-word pill: hovering names the other end (a `title`). */
interface PaintChipDot {
  readonly link: string;
  readonly cx: number;
  readonly cy: number;
  readonly title: string;
}

/** A pill under a card: the field word and one dot per link that lands on the card as a chip. */
export interface PaintChip {
  readonly node: string;
  readonly field: string;
  readonly word: string;
  readonly tone: string;
  readonly x: number;
  readonly y: number;
  readonly w: number;
  readonly h: number;
  readonly dotR: number;
  readonly dots: readonly PaintChipDot[];
}

export interface BoardModel {
  readonly table: GeomTable;
  readonly edges: readonly PaintEdge[];
  /** Links a hat draws as chips on a card. */
  readonly chips?: readonly PaintChip[];
  /** Cards the hat hides but the selection keeps drawn, so nobody loses their place. */
  readonly ghosts?: ReadonlySet<string>;
}

const LAYER: Record<PartGeom["kind"], number> = {
  card: 0,
  head: 1,
  slot: 2,
  row: 3,
  badge: 4,
  chip: 5,
  icon: 6,
  dot: 6,
};

/** The chip part that says which product and area a decision belongs to (see geometry/recipes/note.ts). */
const AREA_BADGE_PART = "chip/area-badge/";

/** A mark that opens the board of the area the node belongs to. */
const areaLink = (node: string, shape: TemplateResult): TemplateResult => {
  const area = areaOf(node);
  return area ? svg`<a class="area-link" href=${boardHref(area)}>${shape}</a>` : shape;
};

const named = (node: string, block: TextBlock, shape: TemplateResult): TemplateResult => {
  if (block.part.startsWith(AREA_BADGE_PART)) return areaLink(node, shape);
  return block.role === "title" && areaOf(node) && node.split("/").length >= 4
    ? svg`<a class="name-link" href=${hrefOf(node)}>${shape}</a>`
    : shape;
};

const text = (node: string, block: TextBlock): TemplateResult =>
  named(
    node,
    block,
    svg`
  <text class="txt txt-${block.role}" data-node=${node} data-part=${block.part} data-role=${block.role} data-src=${block.src}
    data-lines=${block.lines.length} data-trunc=${block.trunc ? "1" : nothing} font-size=${block.px} x=${block.x} y=${block.y}>${block.lines.map(
      (line, i) => svg`<tspan x=${block.x} dy=${i === 0 ? 0 : block.lineH}>${line}</tspan>`,
    )}</text>`,
  );

/** The card's own corner radius: a header band is clipped to it, so the two can never disagree. */
const cardRadius = (u: number): number => 6 * u;
const clipId = (node: string, band: string): string => `cc-${band}-${node.replace(/[^A-Za-z0-9]/g, "-")}`;

function partShape(node: string, id: string, part: PartGeom, u: number, clip: string): TemplateResult | typeof nothing {
  if (part.kind === "card") return nothing;
  if (part.kind === "icon") {
    return svg`<path class="icon-glyph" data-node=${node} data-part=${id} d=${iconPath(part.tone ?? "dot")}
      transform=${`translate(${part.x},${part.y}) scale(${part.w / 24})`} vector-effect="non-scaling-stroke" />`;
  }
  if (part.kind === "dot") {
    return svg`<circle class="status-dot s-${part.tone}" data-node=${node} data-part=${id} cx=${part.x + part.w / 2} cy=${part.y + part.h / 2} r=${part.w / 2} />`;
  }
  if (part.kind === "head") {
    return svg`<rect class="part-rect part-head t-${part.tone ?? "none"}" data-node=${node} data-part=${id} x=${part.x} y=${part.y}
      width=${part.w} height=${part.h} clip-path=${`url(#${clip})`} />`;
  }
  const radius = part.kind === "chip" ? part.h / 2 : part.kind === "row" || part.kind === "badge" ? 3 * u : 4 * u;
  const shape = svg`<rect class="part-rect part-${part.kind} t-${part.tone ?? "none"}" data-node=${node} data-part=${id} x=${part.x} y=${part.y}
    width=${part.w} height=${part.h} rx=${radius} />`;
  return id.startsWith(AREA_BADGE_PART) ? areaLink(node, shape) : shape;
}

function areaFrame(node: NodeGeom, geom: CardGeom, band: string, u: number): TemplateResult {
  return svg`
    <g class="area" data-area=${node.id} data-kind="area" data-node=${node.id} transform=${`translate(${node.rect.x},${node.rect.y})`}>
      <g class="content live" data-band=${band}>
        <rect class=${band === "areas" ? "outline card-edge area-outline" : "area-outline"} data-node=${node.id} data-part="card" x="0" y="0" width=${geom.w} height=${geom.h} rx=${8 * u}
          vector-effect="non-scaling-stroke" />
        ${geom.texts.map((block) => text(node.id, block))}
      </g>
    </g>`;
}

export function paintCard(node: NodeGeom, geom: CardGeom, band: string, u: number, ghost = false): TemplateResult {
  const parts = Object.entries(geom.parts).sort(([, a], [, b]) => LAYER[a.kind] - LAYER[b.kind]);
  const clip = clipId(node.id, band);
  return svg`
    <g class="card ${node.kind === "workflow" ? "frame " : ""}${ghost ? "ghost " : ""}${node.unlinked ? "unlinked " : ""}tone-${node.tone ?? "neutral"} k-${node.kind}" data-node=${node.id} data-kind=${node.kind} tabindex="0"
      role="button" transform=${`translate(${node.rect.x},${node.rect.y})`}>
      <g class="content live" data-band=${band}>
        <clipPath id=${clip}><rect x="0" y="0" width=${geom.w} height=${geom.h} rx=${cardRadius(u)} /></clipPath>
        <rect class="outline card-edge" data-node=${node.id} data-part="card" x="0" y="0" width=${geom.w} height=${geom.h} rx=${cardRadius(u)}
          vector-effect="non-scaling-stroke" />
        ${parts.map(([id, part]) => partShape(node.id, id, part, u, clip))}
        ${geom.texts.map((block) => text(node.id, block))}
      </g>
    </g>`;
}

const port = (end: EndPort, edge: string, which: "from" | "to" | "join"): TemplateResult =>
  svg`<circle class="port" data-node=${end.node} data-part=${end.part} data-port=${end.side} data-edge=${edge} data-end=${which}
    cx=${end.pt[0]} cy=${end.pt[1]} r="0.5" />`;

function edge(item: PaintEdge, u: number): TemplateResult {
  const shapes = item.pieces.map((piece, i) => shapeOf(piece.pts, piece.hops, u, i === item.pieces.length - 1));
  const last = shapes[shapes.length - 1];
  return svg`
    <g class="edge l-${item.tone}" data-edge=${item.id} data-from=${item.fromAddress} data-to=${item.toAddress} data-field=${item.field}
      data-from-node=${item.fromNode} data-to-node=${item.toNode} data-members=${item.members ? item.members.join(",") : nothing}>
      ${item.pieces.map((piece, i) => {
        const shape = shapes[i];
        const skeleton = piece.pts.map((p) => `${p[0]},${p[1]}`).join(" ");
        return svg`<path class="edge-hit" data-edge=${item.id} d=${shape?.shaft} vector-effect="non-scaling-stroke" />
          <path class="edge-body" data-edge=${item.id} data-piece=${piece.kind} data-pts=${skeleton} d=${shape?.shaft} vector-effect="non-scaling-stroke" />`;
      })}
      <path class="edge-head" data-edge=${item.id} d=${last?.head} />
      ${port(item.from, item.id, "from")}${port(item.to, item.id, "to")}${item.join ? port(item.join, item.id, "join") : nothing}
      ${item.pieces.flatMap((piece) => piece.hops.map((hop) => svg`<circle class="edge-hop" data-edge=${item.id} data-over=${hop.over} cx=${hop.at[0]} cy=${hop.at[1]} r=${hop.r ?? last?.hopRadius ?? 0} />`))}
    </g>`;
}

/** A link key is `from>field>to`: a chip on one card opens the other end. */
const otherEnd = (key: string, node: string): string => {
  const [from = "", , to = ""] = key.split(">");
  return from === node ? to : from;
};

function chip(item: PaintChip, u: number): TemplateResult {
  return svg`
    <g class="chips-of l-${item.tone}" data-node=${item.node} data-field=${item.field}>
      <rect class="lc-pill" x=${item.x} y=${item.y} width=${item.w} height=${item.h} rx=${item.h / 3} />
      <text class="lc-text" x=${item.x + 5 * u} y=${item.y + item.h / 2 + 3.8 * u} font-size=${11 * u}>${item.word}</text>
      ${item.dots.map(
        (
          dot,
        ) => svg`<a href=${hrefOf(otherEnd(dot.link, item.node))}><g class="link-chip" data-link=${dot.link} data-field=${item.field} data-node=${item.node}>
          <circle cx=${dot.cx} cy=${dot.cy} r=${item.dotR}></circle><title>${dot.title}</title></g></a>`,
      )}
    </g>`;
}

function label(item: PaintEdge, u: number): TemplateResult | typeof nothing {
  const l = item.label;
  if (!l) return nothing;
  return svg`
    <g class="label l-${item.tone}" data-edge=${item.id}>
      <rect class="chip" x=${l.x - l.w / 2} y=${l.y - l.h / 2} width=${l.w} height=${l.h} rx=${l.h / 2} />
      <text class="chip-text" x=${l.x} y=${l.y + 3.8 * u} font-size=${11 * u} text-anchor="middle">${l.text}</text>
    </g>`;
}

/** Everything inside `g#vp` for one band: one transform on `#vp` (the camera's) moves all of it, so a zoom repaints nothing. */
export function paintBoard(model: BoardModel): TemplateResult {
  const { table, edges } = model;
  const frames = table.nodes.filter((node) => node.kind === "area");
  const cards = table.nodes.filter((node) => node.kind !== "area");
  return svg`
    ${frames.map((node) => (table.cards[node.id] ? areaFrame(node, table.cards[node.id] as CardGeom, table.band, table.u) : nothing))}
    ${cards.map((node) => (table.cards[node.id] ? paintCard(node, table.cards[node.id] as CardGeom, table.band, table.u, model.ghosts?.has(node.id) ?? false) : nothing))}
    <g class="chips" data-band=${table.band}>${(model.chips ?? []).map((item) => chip(item, table.u))}</g>
    <g class="edges" data-band=${table.band}>${edges.map((item) => edge(item, table.u))}</g>
    <g class="labels" data-band=${table.band}>${edges.map((item) => label(item, table.u))}</g>`;
}
