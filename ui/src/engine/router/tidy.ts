import type { Pt } from "../model/types";
import { simplify } from "./polyline";
import { canSlide, type Frame, type Mut, runOf } from "./runs";

// Two clean-ups the channel pass needs: a leg too short to hold two corners (a jog) is removed by sliding the run before
// or after it onto the line beyond; a U-turn spur (out one leg, a short run, back along the next) by sliding the short
// run onto the line it left. Both go through `canSlide`, so nothing meets a box, and keep the stub at both ends.

const length = (a: Mut, b: Mut): number => Math.hypot(b[0] - a[0], b[1] - a[1]);

/** The points without repeats and collinear middles; null when an end run would be shorter than its minimum. */
function cleaned(pts: readonly Mut[], first: number, stub: number): Mut[] | null {
  const out = simplify(pts.map((p): Pt => [p[0], p[1]])).map((p): Mut => [p[0], p[1]]);
  const e = out.length - 1;
  if (out.length < 2 || length(out[0] as Mut, out[1] as Mut) < first - 0.01) return null;
  return length(out[e] as Mut, out[e - 1] as Mut) < stub - 0.01 ? null : out;
}

/** Try the slide; keep it when the ends keep their stub, else put the points back. */
function tryMove(frame: Frame, edge: string, piece: number, m: number, target: number, skip: number): boolean {
  const pts = frame.pieces[piece] as Mut[];
  const run = runOf(frame, edge, piece, m);
  if (!run.movable || !canSlide(frame, run, target, skip)) return false;
  const keep = pts.map((p): Mut => [p[0], p[1]]);
  (pts[m] as Mut)[run.ax] = target;
  (pts[m + 1] as Mut)[run.ax] = target;
  const next = cleaned(pts, frame.first, frame.stub);
  if (next) {
    frame.pieces[piece] = next;
    return true;
  }
  pts.splice(0, pts.length, ...keep);
  return false;
}

function dejogOnce(frame: Frame, edge: string, piece: number): boolean {
  const pts = frame.pieces[piece] as Mut[];
  const n = pts.length - 1;
  for (let j = 1; j < n - 1; j++) {
    if (length(pts[j] as Mut, pts[j + 1] as Mut) >= 2 * frame.corner - 0.01) continue;
    const ax = (axis: number) => (pts[axis] as Mut)[1] === (pts[axis + 1] as Mut)[1];
    const along = (m: number, p: number) => (ax(m) ? (pts[p] as Mut)[1] : (pts[p] as Mut)[0]);
    if (tryMove(frame, edge, piece, j - 1, along(j - 1, j + 1), 2)) return true;
    if (tryMove(frame, edge, piece, j + 1, along(j + 1, j), 1)) return true;
  }
  return false;
}

function despurOnce(frame: Frame, edge: string, piece: number): boolean {
  const pts = frame.pieces[piece] as Mut[];
  const n = pts.length - 1;
  for (let j = 1; j + 2 < n; j++) {
    const m = j + 1;
    const horizontal = (pts[m] as Mut)[1] === (pts[m + 1] as Mut)[1];
    const ax = horizontal ? 1 : 0;
    const [l1, l2] = [
      Math.sign((pts[j + 1] as Mut)[ax] - (pts[j] as Mut)[ax]),
      Math.sign((pts[m + 2] as Mut)[ax] - (pts[m + 1] as Mut)[ax]),
    ];
    const run = length(pts[m] as Mut, pts[m + 1] as Mut);
    const [len1, len2] = [length(pts[j] as Mut, pts[j + 1] as Mut), length(pts[m + 1] as Mut, pts[m + 2] as Mut)];
    if (l1 === 0 || l1 !== -l2 || run >= 12 * frame.corner || Math.min(len1, len2) >= 12 * frame.corner) continue;
    const first: [number, number] = len1 <= len2 ? [(pts[j] as Mut)[ax], 1] : [(pts[m + 2] as Mut)[ax], 2];
    const second: [number, number] = len1 <= len2 ? [(pts[m + 2] as Mut)[ax], 2] : [(pts[j] as Mut)[ax], 1];
    if (tryMove(frame, edge, piece, m, first[0], first[1]) || tryMove(frame, edge, piece, m, second[0], second[1]))
      return true;
  }
  return false;
}

/** Remove every jog and spur of every piece; returns how many were removed. */
export function tidy(frame: Frame, ids: readonly string[]): number {
  let removed = 0;
  for (const step of [despurOnce, dejogOnce]) {
    frame.pieces.forEach((_, piece) => {
      for (let guard = 0; guard < 20 && step(frame, ids[piece] as string, piece); guard++) removed++;
    });
  }
  return removed;
}
