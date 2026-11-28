import type { Measurer } from "../model/types";
import { wrapText } from "../text/wrap";
import type { PartGeom, TextBlock, TextRole } from "./types";

// Building blocks of every band's recipe: wrapped text and chips. Layout constants are layout pixels times the band unit
// `u` (CONTRACT section 2), so a recipe never names a world length. Text is wrapped here, once, and recorded.

export const even = (n: number): number => Math.round(n / 2) * 2;

export const PAD = 8;
const TITLE_PX = 14;
/** A title at the Areas band is 68 world units (3.4 layout pixels at the band's 20 per pixel): about 9 screen pixels at a 13 % fit. */
const AREAS_TITLE_PX = 3.4;
/** The margin of a card at the Areas band: a mark, not a padded card. */
export const AREAS_PAD = 2;
export const titlePxOf = (band: string): number =>
  band === "names" ? 11 : band === "areas" ? AREAS_TITLE_PX : TITLE_PX;
const BODY_PX = 11;

export interface Counters {
  wrap: number;
}

export interface Env {
  readonly u: number;
  /** Layout pixels of a title in this band: 11 at Names (CONTRACT section 2), else TITLE_PX. */
  readonly titlePx?: number;
  readonly measure: Measurer;
  readonly counters: Counters;
}

/** What a recipe adds to a card: parts and texts (card-local) and the height they take, to be placed by translation. */
export interface Piece {
  readonly parts: Record<string, PartGeom>;
  readonly texts: TextBlock[];
  h: number;
}

export const emptyPiece = (): Piece => ({ parts: {}, texts: [], h: 0 });

export function translate(piece: Piece, dx: number, dy: number, into: Piece): void {
  for (const [id, rect] of Object.entries(piece.parts)) into.parts[id] = { ...rect, x: rect.x + dx, y: rect.y + dy };
  for (const text of piece.texts) into.texts.push({ ...text, x: text.x + dx, y: text.y + dy });
}

const bold = (role: TextRole): boolean => role === "title" || role === "badge" || role === "row";

/** One wrapped text at (x, top) with the given width; returns the block and the height it takes (0 when empty). */
function block(
  env: Env,
  part: string,
  role: TextRole,
  src: string,
  x: number,
  top: number,
  width: number,
): { block: TextBlock | null; h: number; widest: number } {
  const px = (role === "title" ? (env.titlePx ?? TITLE_PX) : BODY_PX) * env.u;
  const strong = bold(role);
  const measure = (text: string, size: number) => env.measure(text, size, strong);
  const wrapped = wrapText(src, { measure, width, fontPx: px, minPx: px, capWidth: width });
  env.counters.wrap += 1;
  if (wrapped.lines.length === 0) return { block: null, h: 0, widest: 0 };
  const lineH = px * (role === "title" ? 1.25 : 1.3);
  return {
    block: {
      part,
      role,
      src,
      lines: wrapped.lines,
      x,
      y: top + lineH / 2 + px * 0.35,
      lineH,
      px,
      trunc: wrapped.truncated,
    },
    h: lineH * wrapped.lines.length,
    widest: Math.max(...wrapped.lines.map((line) => measure(line, px))),
  };
}

/** Adds a block to a piece at its running height `piece.h`, then moves the height on by `gap`. */
export function addText(
  env: Env,
  piece: Piece,
  part: string,
  role: TextRole,
  src: string | null,
  x: number,
  width: number,
  gap: number,
): void {
  if (!src) return;
  const made = block(env, part, role, src, x, piece.h, width);
  if (made.block) piece.texts.push(made.block);
  piece.h += made.h + (made.h > 0 ? gap : 0);
}

/**
 * A line of chips after a small word: `performs [Lend] [Other]`. Chips wrap onto the next line when the width is used up.
 * Each chip is a part `chip/<owner>/<n>` with its text inside; the word is plain text.
 */
export function chipLine(
  env: Env,
  piece: Piece,
  owner: string,
  word: string | null,
  names: readonly string[],
  tone: string,
  x: number,
  width: number,
  gap: number,
): void {
  if (names.length === 0) return;
  const u = env.u;
  const px = BODY_PX * u;
  const lineH = even(px * 1.3 + 6 * u);
  const space = PAD * u;
  let cx = x;
  let top = piece.h;
  if (word) {
    const made = block(env, owner, "chip", word, x, top + 3 * u, width);
    if (made.block) piece.texts.push({ ...made.block, y: top + lineH / 2 + px * 0.35 });
    cx += made.widest + space;
  }
  names.forEach((name, i) => {
    const w = Math.min(width, even(env.measure(name, px, false) * 1.03 + 2 * space + 4 * u));
    if (cx + w > x + width + 0.5 && cx > x) {
      cx = x;
      top += lineH + 3 * u;
    }
    const id = `chip/${owner}/${i}`;
    piece.parts[id] = { x: even(cx), y: even(top), w, h: lineH, kind: "chip", box: owner, tone };
    const made = block(env, id, "chip", name, cx + space, top, w - 2 * space + u);
    if (made.block) piece.texts.push({ ...made.block, y: top + lineH / 2 + px * 0.35 });
    cx += w + 3 * u;
  });
  piece.h = top + lineH + gap;
}
