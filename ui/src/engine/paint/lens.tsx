import type { ReactElement } from "react";
import type { GeomTable } from "../geometry/types";
import type { LensMark, Measurer, Rect } from "../model/types";
import { mountInto } from "./mount";

// The lens mark layer: rectangles, pills and badges over the cards, from the same tables, in a group of their own. A lens
// recolours; it never moves a card, an arrow or a text. Colours are classes (`m-gap`, `m-ok`, `m-wait`, `m-flow`) that
// app.css maps to board tokens. Pure paint: it reads a list of marks and writes svg, no state.

function boxOf(table: GeomTable, mark: LensMark): Rect | null {
  const at = table.nodes.find((node) => node.id === mark.node)?.rect;
  if (!at) return null;
  const part = mark.part === "card" ? null : table.cards[mark.node]?.parts[mark.part];
  if (mark.part !== "card" && !part) return null;
  return part ? { x: at.x + part.x, y: at.y + part.y, w: part.w, h: part.h } : at;
}

function Mark({ table, mark, measure }: { table: GeomTable; mark: LensMark; measure: Measurer }): ReactElement | null {
  const [u, px] = [table.u, 11 * table.u];
  const r = boxOf(table, mark);
  if (!r) return null;
  const pillW = mark.pill ? measure(mark.pill, px, true) + 10 * u : 0;
  return (
    <>
      <rect
        className={`lens-mark ${mark.cls}${mark.row ? " m-row" : ""}`}
        data-node={mark.node}
        data-part={mark.part}
        x={r.x}
        y={r.y}
        width={r.w}
        height={r.h}
        rx={6 * u}
        vectorEffect="non-scaling-stroke"
      >
        {mark.tip ? <title>{mark.tip}</title> : null}
      </rect>
      {mark.pill ? (
        <g className={`lens-pill ${mark.cls}`} data-node={mark.node}>
          <rect x={r.x + r.w - pillW} y={r.y - 17 * u - 4 * u} width={pillW} height={17 * u} rx={(17 * u) / 3} />
          <text x={r.x + r.w - pillW / 2} y={r.y - 4 * u - 8.5 * u + px * 0.35} textAnchor="middle" fontSize={px}>
            {mark.pill}
          </text>
        </g>
      ) : null}
      {mark.badge !== undefined ? (
        <g className="lens-badge" data-node={mark.node}>
          <circle cx={r.x} cy={r.y} r={8 * u} />
          <text x={r.x} y={r.y + px * 0.35} textAnchor="middle" fontSize={px}>
            {mark.badge}
          </text>
        </g>
      ) : null}
    </>
  );
}

/** A mark is keyed by the card, part and class it sits on (the Nth of the same three gets `#N`), so a repaint keeps its nodes. */
function keysOf(marks: readonly LensMark[]): string[] {
  const seen = new Map<string, number>();
  return marks.map((mark) => {
    const base = `${mark.node}|${mark.part}|${mark.cls}`;
    const n = seen.get(base) ?? 0;
    seen.set(base, n + 1);
    return n === 0 ? base : `${base}#${n}`;
  });
}

export function LensSvg({
  table,
  marks,
  measure,
}: {
  table: GeomTable;
  marks: readonly LensMark[];
  measure: Measurer;
}): ReactElement {
  const keys = keysOf(marks);
  return (
    <g className="lens-marks" data-band={table.band}>
      {marks.map((mark, i) => (
        <Mark key={keys[i]} table={table} mark={mark} measure={measure} />
      ))}
    </g>
  );
}

/** Paint the marks into their group; a second paint reconciles against the first. */
export function paintLensInto(host: Element, table: GeomTable, marks: readonly LensMark[], measure: Measurer): void {
  mountInto(host, <LensSvg table={table} marks={marks} measure={measure} />);
}
