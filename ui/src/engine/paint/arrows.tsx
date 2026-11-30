import { memo, Fragment, type ReactElement } from "react";
import type { EndPort } from "../geometry/types";
import type { Hop, Pt } from "../model/types";
import { hrefOf } from "../model/links";
import { shapeOf } from "./path";

// The arrows of a band and what hangs on them: the route of each link, its label pill, and the chips a hat draws on a card.
// Each is keyed by its edge id (or card and field word) and memoised, so a repaint of the same route does no work.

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

function port({ end, edge, which }: { end: EndPort; edge: string; which: "from" | "to" | "join" }): ReactElement {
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

export const EdgeSvg = memo(function EdgeSvg({ item, u }: { item: PaintEdge; u: number }): ReactElement {
  const shapes = item.pieces.map((piece, i) => shapeOf(piece.pts, piece.hops, u, i === item.pieces.length - 1));
  const last = shapes[shapes.length - 1];
  return (
    <g
      className={`edge l-${item.tone}`}
      data-edge={item.id}
      data-from={item.fromAddress}
      data-to={item.toAddress}
      data-field={item.field}
      data-from-node={item.fromNode}
      data-to-node={item.toNode}
      data-members={item.members ? item.members.join(",") : undefined}
    >
      {item.pieces.map((piece, i) => {
        const shape = shapes[i];
        const skeleton = piece.pts.map((p) => `${p[0]},${p[1]}`).join(" ");
        return (
          // biome-ignore lint/suspicious/noArrayIndexKey: a route's pieces are positional (travel order)
          <Fragment key={i}>
            <path className="edge-hit" data-edge={item.id} d={shape?.shaft} vectorEffect="non-scaling-stroke" />
            <path
              className="edge-body"
              data-edge={item.id}
              data-piece={piece.kind}
              data-pts={skeleton}
              d={shape?.shaft}
              vectorEffect="non-scaling-stroke"
            />
          </Fragment>
        );
      })}
      <path className="edge-head" data-edge={item.id} d={last?.head} />
      {port({ end: item.from, edge: item.id, which: "from" })}
      {port({ end: item.to, edge: item.id, which: "to" })}
      {item.join ? port({ end: item.join, edge: item.id, which: "join" }) : null}
      {item.pieces.flatMap((piece, p) =>
        piece.hops.map((hop, h) => (
          <circle
            // biome-ignore lint/suspicious/noArrayIndexKey: hops are positional within their piece
            key={`${p}.${h}`}
            className="edge-hop"
            data-edge={item.id}
            data-over={hop.over}
            cx={hop.at[0]}
            cy={hop.at[1]}
            r={hop.r ?? last?.hopRadius ?? 0}
          />
        )),
      )}
    </g>
  );
});

/** A link key is `from>field>to`: a chip on one card opens the other end. */
const otherEnd = (key: string, node: string): string => {
  const [from = "", , to = ""] = key.split(">");
  return from === node ? to : from;
};

export const ChipSvg = memo(function ChipSvg({ item, u }: { item: PaintChip; u: number }): ReactElement {
  return (
    <g className={`chips-of l-${item.tone}`} data-node={item.node} data-field={item.field}>
      <rect className="lc-pill" x={item.x} y={item.y} width={item.w} height={item.h} rx={item.h / 3} />
      <text className="lc-text" x={item.x + 5 * u} y={item.y + item.h / 2 + 3.8 * u} fontSize={11 * u}>
        {item.word}
      </text>
      {item.dots.map((dot) => (
        <a key={dot.link} href={hrefOf(otherEnd(dot.link, item.node))}>
          <g className="link-chip" data-link={dot.link} data-field={item.field} data-node={item.node}>
            <circle cx={dot.cx} cy={dot.cy} r={item.dotR} />
            <title>{dot.title}</title>
          </g>
        </a>
      ))}
    </g>
  );
});

export const LabelSvg = memo(function LabelSvg({ item, u }: { item: PaintEdge; u: number }): ReactElement | null {
  const l = item.label;
  if (!l) return null;
  return (
    <g className={`label l-${item.tone}`} data-edge={item.id}>
      <rect className="chip" x={l.x - l.w / 2} y={l.y - l.h / 2} width={l.w} height={l.h} rx={l.h / 2} />
      <text className="chip-text" x={l.x} y={l.y + 3.8 * u} fontSize={11 * u} textAnchor="middle">
        {l.text}
      </text>
    </g>
  );
});
