import type { ReactElement } from "react";
import type { CardGeom, EdgeEnds, EndPort, GeomTable, NodeGeom, PartGeom, TextBlock } from "../geometry/types";
import type { RoutedEdge } from "../model/types";
import { shapeOf } from "./path";

// Paint: React SVG from the tables. It only READS the geometry table and the routes; it never measures, wraps or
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

function Text({ node, block }: { node: string; block: TextBlock }): ReactElement {
  return (
    <text
      className={`txt txt-${block.role}`}
      data-node={node}
      data-part={block.part}
      data-role={block.role}
      data-src={block.src}
      data-lines={block.lines.length}
      data-trunc={block.trunc ? "1" : undefined}
      fontSize={block.px}
      x={block.x}
      y={block.y}
    >
      {block.lines.map((line, i) => (
        // biome-ignore lint/suspicious/noArrayIndexKey: a text block's lines are positional and never reorder
        <tspan key={i} x={block.x} dy={i === 0 ? 0 : block.lineH}>
          {line}
        </tspan>
      ))}
    </text>
  );
}

function PartRect({ node, id, part, u }: { node: string; id: string; part: PartGeom; u: number }): ReactElement | null {
  if (part.kind === "card") return null;
  return (
    <rect
      className={`part-rect part-${part.kind} t-${part.tone ?? "none"}`}
      data-node={node}
      data-part={id}
      x={part.x}
      y={part.y}
      width={part.w}
      height={part.h}
      rx={part.kind === "chip" ? part.h / 2 : part.kind === "row" || part.kind === "badge" ? 3 * u : 4 * u}
    />
  );
}

function Card({ node, geom, band, u }: { node: NodeGeom; geom: CardGeom; band: string; u: number }): ReactElement {
  return (
    <g
      className="card frame tone-behaviour"
      data-node={node.id}
      data-kind={node.kind}
      transform={`translate(${node.rect.x},${node.rect.y})`}
    >
      <g className="content live" data-band={band}>
        <rect
          className="outline card-edge"
          data-node={node.id}
          data-part="card"
          x="0"
          y="0"
          width={geom.w}
          height={geom.h}
          rx={6 * u}
          vectorEffect="non-scaling-stroke"
        />
        {Object.entries(geom.parts)
          .sort(([, a], [, b]) => LAYER[a.kind] - LAYER[b.kind])
          .map(([id, part]) => (
            <PartRect key={id} node={node.id} id={id} part={part} u={u} />
          ))}
        {geom.texts.map((block) => (
          <Text key={block.part} node={node.id} block={block} />
        ))}
      </g>
    </g>
  );
}

function Port({ end, edge, which }: { end: EndPort; edge: string; which: "from" | "to" }): ReactElement {
  return (
    <circle
      className="port"
      data-node={end.node}
      data-part={end.part}
      data-port={end.side}
      data-edge={edge}
      data-end={which}
      cx={end.pt[0]}
      cy={end.pt[1]}
      r="0.5"
    />
  );
}

function Edge({ ends, route, u }: { ends: EdgeEnds; route: RoutedEdge; u: number }): ReactElement {
  const shape = shapeOf(route.pts, route.hops, u);
  const skeleton = route.pts.map((p) => `${p[0]},${p[1]}`).join(" ");
  return (
    <g
      className="edge"
      data-edge={ends.id}
      data-from={ends.fromAddress}
      data-to={ends.toAddress}
      data-field={ends.field}
      data-from-node={ends.from.node}
      data-to-node={ends.to.node}
    >
      <path className="edge-hit" data-edge={ends.id} d={shape.shaft} vectorEffect="non-scaling-stroke" />
      <path
        className="edge-body"
        data-edge={ends.id}
        data-piece="inner"
        data-pts={skeleton}
        d={shape.shaft}
        vectorEffect="non-scaling-stroke"
      />
      <path className="edge-head" data-edge={ends.id} d={shape.head} />
      <Port end={ends.from} edge={ends.id} which="from" />
      <Port end={ends.to} edge={ends.id} which="to" />
      {route.hops.map((hop, i) => (
        <circle
          // biome-ignore lint/suspicious/noArrayIndexKey: hops are positional within their route
          key={i}
          className="edge-hop"
          data-edge={ends.id}
          data-over={hop.over}
          cx={hop.at[0]}
          cy={hop.at[1]}
          r={shape.hopRadius}
        />
      ))}
    </g>
  );
}

/** Everything inside `g#vp`: one transform on `#vp` (the camera's) moves all of it, so a zoom repaints nothing. */
export function SceneSvg({ model }: { model: SceneModel }): ReactElement {
  const { table, ends, routes } = model;
  return (
    <>
      {table.nodes.map((node) => {
        const geom = table.cards[node.id];
        return geom ? <Card key={node.id} node={node} geom={geom} band={table.band} u={table.u} /> : null;
      })}
      <g className="edges" data-band={table.band}>
        {ends.map((item) => {
          const route = routes.find((candidate) => candidate.id === item.id);
          return route ? <Edge key={item.id} ends={item} route={route} u={table.u} /> : null;
        })}
      </g>
    </>
  );
}
