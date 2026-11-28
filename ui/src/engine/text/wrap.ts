// Balanced word-wrap, ported from docs/design/board/labs/lab30/wrap/wrap.js (bead ogy-uvd.4). Pure: no DOM; the measure
// function is passed in. Breaks only at spaces and after hyphens; fewest lines first, then least sum of squared slack.

type Measure = (text: string, px: number) => number;

export interface WrapOptions {
  readonly measure: Measure;
  readonly width: number;
  readonly fontPx: number;
  readonly minPx?: number;
  readonly capWidth?: number;
  readonly pad?: number;
}

export interface Wrapped {
  readonly lines: readonly string[];
  readonly fontPx: number;
  readonly width: number;
  readonly truncated: boolean;
  readonly src: string;
  readonly fit: {
    readonly need: "font" | "width" | "ellipsis" | null;
    readonly from?: number;
    readonly to?: number;
    readonly width?: number;
  };
}

interface Piece {
  readonly t: string;
  readonly sp: boolean;
}

const ELLIPSIS = "…";

export const normalise = (text: string): string => String(text).split(/\s+/).filter(Boolean).join(" ");

/** Words to pieces. A piece is a run with no break inside; `sp` says a space precedes it. */
function pieces(src: string): Piece[] {
  const out: Piece[] = [];
  for (const word of src.split(" ")) {
    (word.match(/[^-]*-+|[^-]+/g) ?? []).forEach((t, i) => {
      out.push({ t, sp: i === 0 && out.length > 0 });
    });
  }
  return out;
}

function lineText(ps: readonly Piece[], from: number, to: number, tail: string): string {
  let text = "";
  for (let k = from; k < to; k++) text += (ps[k]?.sp && k > from ? " " : "") + (ps[k]?.t ?? "");
  return text + tail;
}

/** A break at a space right after a piece ending in a hyphen keeps one marker space, so the join stays exact. */
function tailAt(ps: readonly Piece[], at: number): string {
  return at < ps.length && ps[at]?.sp && ps[at - 1]?.t.endsWith("-") ? " " : "";
}

interface Best {
  readonly lines: number;
  readonly cost: number;
  readonly next: number;
}

function layout(ps: readonly Piece[], width: number, measure: Measure, px: number): string[] | null {
  const n = ps.length;
  const memo = new Map<number, number>();
  const wide = (i: number, j: number): number => {
    const key = i * (n + 1) + j;
    let found = memo.get(key);
    if (found === undefined) {
      found = measure(lineText(ps, i, j, ""), px);
      memo.set(key, found);
    }
    return found;
  };
  const best: (Best | null)[] = new Array<Best | null>(n + 1).fill(null);
  best[n] = { lines: 0, cost: 0, next: n };
  for (let i = n - 1; i >= 0; i--) {
    for (let j = i + 1; j <= n; j++) {
      const wd = wide(i, j);
      if (wd > width) break;
      const rest = best[j];
      if (!rest) continue;
      const cand: Best = { lines: rest.lines + 1, cost: rest.cost + (width - wd) ** 2, next: j };
      const current = best[i];
      if (!current || cand.lines < current.lines || (cand.lines === current.lines && cand.cost < current.cost - 1e-9)) {
        best[i] = cand;
      }
    }
  }
  if (!best[0]) return null;
  const lines: string[] = [];
  for (let i = 0; i < n; i = (best[i] as Best).next)
    lines.push(lineText(ps, i, (best[i] as Best).next, tailAt(ps, (best[i] as Best).next)));
  return lines;
}

function truncate(text: string, room: number, measure: Measure, px: number): string {
  const chars = Array.from(text);
  while (chars.length > 1 && measure(chars.join("") + ELLIPSIS, px) > room) chars.pop();
  return chars.join("") + ELLIPSIS;
}

export function wrapText(text: string | undefined, options: WrapOptions): Wrapped {
  const { measure, minPx = 11, capWidth = 480, pad = 0 } = options;
  let { width, fontPx } = options;
  const src = String(text ?? "");
  const norm = normalise(src);
  const done = (lines: readonly string[], truncated: boolean, fit: Wrapped["fit"]): Wrapped => ({
    lines,
    fontPx,
    width,
    truncated,
    src,
    fit,
  });
  if (!norm) return done([], false, { need: null });
  let ps = pieces(norm);
  const longest = (px: number) => Math.max(...ps.map((piece) => measure(piece.t, px)));
  let fit: Wrapped["fit"] = { need: null };
  if (longest(fontPx) > width - pad) {
    const from = fontPx;
    let px = fontPx;
    while (px > minPx && longest(px) > width - pad) px = Math.max(minPx, px - 1);
    fontPx = Math.min(px, from);
    fit = { need: "font", from, to: fontPx };
    if (longest(fontPx) > width - pad) {
      const need = Math.ceil(longest(fontPx)) + pad;
      if (need <= capWidth) {
        width = Math.max(width, need);
        fit = { need: "width", from, to: fontPx, width };
      } else {
        width = Math.max(width, capWidth);
        const room = width - pad;
        ps = ps.map((piece) =>
          measure(piece.t, fontPx) > room ? { ...piece, t: truncate(piece.t, room, measure, fontPx) } : piece,
        );
        fit = { need: "ellipsis", from, to: fontPx, width };
        return done(layout(ps, room, measure, fontPx) ?? [], true, fit);
      }
    }
  }
  return done(layout(ps, width - pad, measure, fontPx) ?? [], false, fit);
}

/** Lines back to one string, whitespace-normalised (check C6: equals `normalise(src)`). */
export function joinLines(lines: readonly string[]): string {
  let text = "";
  lines.forEach((line, i) => {
    text += (i && !text.endsWith("-") ? " " : "") + line;
  });
  return normalise(text);
}
