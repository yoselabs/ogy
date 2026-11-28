// Tracks on one line: items in order, each with the range it may take and a test for which pairs must keep apart.
// `pack` is exact for a fixed order: the leftmost packing and the rightmost packing bound every item, the pitch is
// possible exactly when the left bound stays under the right one, and each item then sits as near its wish as the bounds allow.

export interface Track {
  readonly k: number;
  readonly min: number;
  readonly max: number;
}

export type Clash = (a: number, b: number) => boolean;

/** Positions (parallel to `items`, ascending order) that keep `pitch` between clashing items, or null. */
function pack(items: readonly Track[], clash: Clash, pitch: number): number[] | null {
  const n = items.length;
  const left: number[] = [];
  for (let i = 0; i < n; i++) {
    let at = (items[i] as Track).min;
    for (let j = 0; j < i; j++) if (clash(i, j)) at = Math.max(at, (left[j] as number) + pitch);
    if (at > (items[i] as Track).max + 0.01) return null;
    left.push(at);
  }
  const right: number[] = new Array(n).fill(0);
  for (let i = n - 1; i >= 0; i--) {
    let at = (items[i] as Track).max;
    for (let j = i + 1; j < n; j++) if (clash(i, j)) at = Math.min(at, (right[j] as number) - pitch);
    if (at < (left[i] as number) - 0.01) return null;
    right[i] = at;
  }
  const pos: number[] = [];
  for (let i = 0; i < n; i++) {
    let low = left[i] as number;
    for (let j = 0; j < i; j++) if (clash(i, j)) low = Math.max(low, (pos[j] as number) + pitch);
    pos.push(Math.min(right[i] as number, Math.max(low, (items[i] as Track).k)));
  }
  return pos;
}

/** The first of `pitches` (widest first) that `pack` can hold, else null. */
export function widest(items: readonly Track[], clash: Clash, pitches: readonly number[]): number[] | null {
  for (const pitch of pitches) {
    const got = pack(items, clash, pitch);
    if (got) return got;
  }
  return null;
}

/** No pitch holds: each item takes the free spot farthest from the ones placed before it (distance capped at `cap`). */
export function loosest(items: readonly Track[], clash: Clash, cap: number, step: number): number[] {
  const pos: number[] = [];
  items.forEach((item, i) => {
    const taken = pos.filter((_, j) => clash(i, j));
    let best = item.k;
    let bestScore = -1;
    for (let k = item.min; k <= item.max + 0.01; k += step) {
      const score = Math.min(cap, ...taken.map((v) => Math.abs(k - v)));
      const nearer = Math.abs(k - item.k) < Math.abs(best - item.k);
      if (score > bestScore + 0.5 || (Math.abs(score - bestScore) <= 0.5 && nearer)) {
        best = k;
        bestScore = score;
      }
    }
    pos.push(best);
  });
  return pos;
}
