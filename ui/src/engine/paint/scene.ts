import { nothing, svg, type TemplateResult } from "lit-html";
import type { CardGeom, EdgeEnds, EndPort, GeomTable, NodeGeom, PartGeom, TextBlock } from "../geometry/types";
import type { RoutedEdge } from "../model/types";
import { shapeOf } from "./path";

// Paint: lit-html SVG from the tables. It only READS the geometry table and the routes; it never measures, wraps or
// routes. No `style` attribute anywhere (the CSP forbids it): positions are attributes, colours are classes that
// board.css and app.css map to tokens.

export interface SceneModel {
  readonly table: GeomTable;
  readonly ends: readonly EdgeEnds[];
  readonly routes: readonly RoutedEdge[];
}

/** Back to front: a slot is drawn before its rows, a row before its badges and chips. */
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

const text = (node: string, block: TextBlock): TemplateResult => svg`
  <text class="txt txt-${block.role}" data-node=${node} data-part=${block.part} data-role=${block.role} data-src=${block.src}
    data-lines=${block.lines.length} data-trunc=${block.trunc ? "1" : nothing} font-size=${block.px} x=${block.x} y=${block.y}>${block.lines.map(
      (line, i) => svg`<tspan x=${block.x} dy=${i === 0 ? 0 : block.lineH}>${line}</tspan>`,
    )}</text>`;

const partRect = (node: string, id: string, part: PartGeom, u: number): TemplateResult | typeof nothing =>
  part.kind === "card"
    ? nothing
    : svg`<rect class="part-rect part-${part.kind} t-${part.tone ?? "none"}" data-node=${node} data-part=${id} x=${part.x} y=${part.y} width=${part.w}
        height=${part.h} rx=${part.kind === "chip" ? part.h / 2 : part.kind === "row" || part.kind === "badge" ? 3 * u : 4 * u} />`;

function card(node: NodeGeom, geom: CardGeom, band: string, u: number): TemplateResult {
  return svg`
    <g class="card frame tone-behaviour" data-node=${node.id} data-kind=${node.kind} transform=${`translate(${node.rect.x},${node.rect.y})`}>
      <g class="content live" data-band=${band}>
        <rect class="outline card-edge" data-node=${node.id} data-part="card" x="0" y="0" width=${geom.w} height=${geom.h} rx=${6 * u}
          vector-effect="non-scaling-stroke" />
        ${Object.entries(geom.parts)
          .sort(([, a], [, b]) => LAYER[a.kind] - LAYER[b.kind])
          .map(([id, part]) => partRect(node.id, id, part, u))}
        ${geom.texts.map((block) => text(node.id, block))}
      </g>
    </g>`;
}

const port = (end: EndPort, edge: string, which: "from" | "to"): TemplateResult =>
  svg`<circle class="port" data-node=${end.node} data-part=${end.part} data-port=${end.side} data-edge=${edge} data-end=${which}
    cx=${end.pt[0]} cy=${end.pt[1]} r="0.5" />`;

function edge(ends: EdgeEnds, route: RoutedEdge, u: number): TemplateResult {
  const shape = shapeOf(route.pts, route.hops, u);
  const skeleton = route.pts.map((p) => `${p[0]},${p[1]}`).join(" ");
  return svg`
    <g class="edge" data-edge=${ends.id} data-from=${ends.fromAddress} data-to=${ends.toAddress} data-field=${ends.field}
      data-from-node=${ends.from.node} data-to-node=${ends.to.node}>
      <path class="edge-hit" data-edge=${ends.id} d=${shape.shaft} vector-effect="non-scaling-stroke" />
      <path class="edge-body" data-edge=${ends.id} data-piece="inner" data-pts=${skeleton} d=${shape.shaft} vector-effect="non-scaling-stroke" />
      <path class="edge-head" data-edge=${ends.id} d=${shape.head} />
      ${port(ends.from, ends.id, "from")}${port(ends.to, ends.id, "to")}
      ${route.hops.map((hop) => svg`<circle class="edge-hop" data-edge=${ends.id} data-over=${hop.over} cx=${hop.at[0]} cy=${hop.at[1]} r=${shape.hopRadius} />`)}
    </g>`;
}

/** Everything inside `g#vp`: one transform on `#vp` (the camera's) moves all of it, so a zoom repaints nothing. */
export function paintScene(model: SceneModel): TemplateResult {
  const { table, ends, routes } = model;
  return svg`
    ${table.nodes.map((node) => {
      const geom = table.cards[node.id];
      return geom ? card(node, geom, table.band, table.u) : nothing;
    })}
    <g class="edges" data-band=${table.band}>${ends.map((item) => {
      const route = routes.find((candidate) => candidate.id === item.id);
      return route ? edge(item, route, table.u) : nothing;
    })}</g>`;
}
