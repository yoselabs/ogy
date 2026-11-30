import { cloneElement, memo, type ReactElement } from "react";
import type { CardGeom, GeomTable, NodeGeom, PartGeom, TextBlock } from "../geometry/types";
import { areaOf, boardHref, hrefOf } from "../model/links";
import { iconPath } from "../registry/icons";
import { ChipSvg, EdgeSvg, LabelSvg, type PaintChip, type PaintEdge } from "./arrows";
import { mountInto } from "./mount";

export type { PaintChip, PaintEdge, PaintLabel, PaintPiece } from "./arrows";

// Paint of the whole board in one band: area frames, cards, arrows and their labels, from the table and the routes only.
// It never measures, wraps or routes, and writes no `style` attribute (the CSP forbids it): positions are attributes,
// colours are classes that app.css maps to board.css tokens. Interaction toggles classes on what is painted here.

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
function areaLinked(node: string, children: ReactElement): ReactElement {
  const area = areaOf(node);
  return area ? (
    <a className="area-link" href={boardHref(area)}>
      {children}
    </a>
  ) : (
    children
  );
}

/** Parts and texts are drawn by plain functions, not components (one fiber less each at 300 cards); the key goes on after. */
const keyed = (element: ReactElement | null, key: string): ReactElement | null =>
  element && cloneElement(element, { key });

function textOf({ node, block }: { node: string; block: TextBlock }): ReactElement {
  const shape = (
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
  if (block.part.startsWith(AREA_BADGE_PART)) return areaLinked(node, shape);
  return block.role === "title" && areaOf(node) && node.split("/").length >= 4 ? (
    <a className="name-link" href={hrefOf(node)}>
      {shape}
    </a>
  ) : (
    shape
  );
}

/** The card's own corner radius: a header band is clipped to it, so the two can never disagree. */
const cardRadius = (u: number): number => 6 * u;
const clipId = (node: string, band: string): string => `cc-${band}-${node.replace(/[^A-Za-z0-9]/g, "-")}`;

function partOf({
  node,
  id,
  part,
  u,
  clip,
}: {
  node: string;
  id: string;
  part: PartGeom;
  u: number;
  clip: string;
}): ReactElement | null {
  if (part.kind === "card") return null;
  if (part.kind === "icon") {
    return (
      <path
        className="icon-glyph"
        data-node={node}
        data-part={id}
        d={iconPath(part.tone ?? "dot")}
        transform={`translate(${part.x},${part.y}) scale(${part.w / 24})`}
        vectorEffect="non-scaling-stroke"
      />
    );
  }
  if (part.kind === "dot") {
    return (
      <circle
        className={`status-dot s-${part.tone}`}
        data-node={node}
        data-part={id}
        cx={part.x + part.w / 2}
        cy={part.y + part.h / 2}
        r={part.w / 2}
      />
    );
  }
  if (part.kind === "head") {
    return (
      <rect
        className={`part-rect part-head t-${part.tone ?? "none"}`}
        data-node={node}
        data-part={id}
        x={part.x}
        y={part.y}
        width={part.w}
        height={part.h}
        clipPath={`url(#${clip})`}
      />
    );
  }
  const radius = part.kind === "chip" ? part.h / 2 : part.kind === "row" || part.kind === "badge" ? 3 * u : 4 * u;
  const shape = (
    <rect
      className={`part-rect part-${part.kind} t-${part.tone ?? "none"}`}
      data-node={node}
      data-part={id}
      x={part.x}
      y={part.y}
      width={part.w}
      height={part.h}
      rx={radius}
    />
  );
  return id.startsWith(AREA_BADGE_PART) ? areaLinked(node, shape) : shape;
}

function AreaFrame({ node, geom, band, u }: { node: NodeGeom; geom: CardGeom; band: string; u: number }): ReactElement {
  return (
    <g
      className="area"
      data-area={node.id}
      data-kind="area"
      data-node={node.id}
      transform={`translate(${node.rect.x},${node.rect.y})`}
    >
      <g className="content live" data-band={band}>
        <rect
          className={band === "areas" ? "outline card-edge area-outline" : "area-outline"}
          data-node={node.id}
          data-part="card"
          x="0"
          y="0"
          width={geom.w}
          height={geom.h}
          rx={8 * u}
          vectorEffect="non-scaling-stroke"
        />
        {geom.texts.map((block) => keyed(textOf({ node: node.id, block }), block.part))}
      </g>
    </g>
  );
}

interface CardProps {
  readonly node: NodeGeom;
  readonly geom: CardGeom;
  readonly band: string;
  readonly u: number;
  readonly ghost: boolean;
}

/** One card, keyed by its address by whoever lists it; a memo, so a repaint of the same card is no work at all. */
const CardSvg = memo(function CardSvg({ node, geom, band, u, ghost }: CardProps): ReactElement {
  const parts = Object.entries(geom.parts).sort(([, a], [, b]) => LAYER[a.kind] - LAYER[b.kind]);
  const clip = clipId(node.id, band);
  return (
    // biome-ignore lint/a11y/useSemanticElements: an svg group cannot be a button; the card is a focusable mark the board drives
    <g
      className={`card ${node.kind === "workflow" ? "frame " : ""}${ghost ? "ghost " : ""}${node.unlinked ? "unlinked " : ""}tone-${node.tone ?? "neutral"} k-${node.kind}`}
      data-node={node.id}
      data-kind={node.kind}
      tabIndex={0}
      role="button"
      transform={`translate(${node.rect.x},${node.rect.y})`}
    >
      <g className="content live" data-band={band}>
        <clipPath id={clip}>
          <rect x="0" y="0" width={geom.w} height={geom.h} rx={cardRadius(u)} />
        </clipPath>
        <rect
          className="outline card-edge"
          data-node={node.id}
          data-part="card"
          x="0"
          y="0"
          width={geom.w}
          height={geom.h}
          rx={cardRadius(u)}
          vectorEffect="non-scaling-stroke"
        />
        {parts.map(([id, part]) => keyed(partOf({ node: node.id, id, part, u, clip }), id))}
        {geom.texts.map((block) => keyed(textOf({ node: node.id, block }), block.part))}
      </g>
    </g>
  );
});

/** Everything inside `g#vp` for one band: one transform on `#vp` (the camera's) moves all of it, so a zoom repaints nothing. */
export function BoardSvg({ model }: { model: BoardModel }): ReactElement {
  const { table, edges } = model;
  const frames = table.nodes.filter((node) => node.kind === "area");
  const cards = table.nodes.filter((node) => node.kind !== "area");
  return (
    <>
      {frames.map((node) => {
        const geom = table.cards[node.id];
        return geom ? <AreaFrame key={node.id} node={node} geom={geom} band={table.band} u={table.u} /> : null;
      })}
      {cards.map((node) => {
        const geom = table.cards[node.id];
        return geom ? (
          <CardSvg
            key={node.id}
            node={node}
            geom={geom}
            band={table.band}
            u={table.u}
            ghost={model.ghosts?.has(node.id) ?? false}
          />
        ) : null;
      })}
      <g className="chips" data-band={table.band}>
        {(model.chips ?? []).map((item) => (
          <ChipSvg key={`${item.node}|${item.field}`} item={item} u={table.u} />
        ))}
      </g>
      <g className="edges" data-band={table.band}>
        {edges.map((item) => (
          <EdgeSvg key={item.id} item={item} u={table.u} />
        ))}
      </g>
      <g className="labels" data-band={table.band}>
        {edges.map((item) => (
          <LabelSvg key={item.id} item={item} u={table.u} />
        ))}
      </g>
    </>
  );
}

/** Paint a band into its layer (a `g`): the one place the board's DOM meets paint. */
export function paintBoardInto(layer: Element, model: BoardModel): void {
  mountInto(layer, <BoardSvg model={model} />);
}

/** Paint one card on its own (the quick look's picture); it runs inside an effect, so it does not flush. */
export function paintCardInto(target: Element, node: NodeGeom, geom: CardGeom, band: string, u: number): void {
  mountInto(target, <CardSvg node={node} geom={geom} band={band} u={u} ghost={false} />, false);
}
