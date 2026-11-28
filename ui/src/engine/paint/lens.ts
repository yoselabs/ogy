import { nothing, svg, type TemplateResult } from "lit-html";
import type { GeomTable } from "../geometry/types";
import type { LensMark, Measurer, Rect } from "../model/types";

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

export function paintLens(table: GeomTable, marks: readonly LensMark[], measure: Measurer): TemplateResult {
  const [u, px] = [table.u, 11 * table.u];
  return svg`<g class="lens-marks" data-band=${table.band}>${marks.map((mark) => {
    const r = boxOf(table, mark);
    if (!r) return nothing;
    const pillW = mark.pill ? measure(mark.pill, px, true) + 10 * u : 0;
    return svg`
      <rect class=${`lens-mark ${mark.cls}${mark.row ? " m-row" : ""}`} data-node=${mark.node} data-part=${mark.part}
        x=${r.x} y=${r.y} width=${r.w} height=${r.h} rx=${6 * u} vector-effect="non-scaling-stroke">${mark.tip ? svg`<title>${mark.tip}</title>` : nothing}</rect>
      ${
        mark.pill
          ? svg`<g class=${`lens-pill ${mark.cls}`} data-node=${mark.node}>
              <rect x=${r.x + r.w - pillW} y=${r.y - 17 * u - 4 * u} width=${pillW} height=${17 * u} rx=${(17 * u) / 3} />
              <text x=${r.x + r.w - pillW / 2} y=${r.y - 4 * u - 8.5 * u + px * 0.35} text-anchor="middle" font-size=${px}>${mark.pill}</text></g>`
          : nothing
      }
      ${
        mark.badge !== undefined
          ? svg`<g class="lens-badge" data-node=${mark.node}><circle cx=${r.x} cy=${r.y} r=${8 * u} />
              <text x=${r.x} y=${r.y + px * 0.35} text-anchor="middle" font-size=${px}>${mark.badge}</text></g>`
          : nothing
      }`;
  })}</g>`;
}
