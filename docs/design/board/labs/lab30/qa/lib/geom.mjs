// Pure helpers on numbers. The band table is copied from CONTRACT section 2 (the harness never reads the lab's own table).
export const BANDS = [
  { name: "areas", lo: 0.05, hi: 0.20 },
  { name: "names", lo: 0.20, hi: 0.45 },
  { name: "map", lo: 0.45, hi: 0.75 },
  { name: "flow", lo: 0.75, hi: 1.35 },
  { name: "detail", lo: 1.35, hi: 3.0 },
];
export const bandOf = (name) => BANDS.find((b) => b.name === name);
export const unit = (name) => 1 / bandOf(name).lo; // u: world units per layout pixel
export const bandMid = (name) => { const b = bandOf(name); return Math.sqrt(b.lo * b.hi) * (name === "areas" ? 0.8 : 1); };
export const SWEEP = [0.12, 0.17, 0.23, 0.26, 0.33, 0.42, 0.48, 0.60, 0.70, 0.80, 1.00, 1.27, 1.43, 1.70];
export const VIEWPORTS = [{ w: 1440, h: 1000 }, { w: 1024, h: 700 }];

export const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
export const round = (x, n = 2) => Math.round(x * 10 ** n) / 10 ** n;

// Parse an SVG path d (absolute and relative M L H V Q C A Z) into segments {cmd, from, to}.
export function parseD(d) {
  const segs = []; let cur = [0, 0], start = [0, 0];
  const re = /([MLHVQCAZmlhvqcaz])([^MLHVQCAZmlhvqcaz]*)/g; let m;
  while ((m = re.exec(d))) {
    const rel = m[1] === m[1].toLowerCase(); const c = m[1].toUpperCase();
    const n = (m[2].match(/-?\d*\.?\d+(?:e[-+]?\d+)?/gi) || []).map(Number);
    const per = { M: 2, L: 2, H: 1, V: 1, Q: 4, C: 6, A: 7, Z: 0 }[c];
    if (c === "Z") { segs.push({ cmd: "Z", from: cur, to: start }); cur = start; continue; }
    for (let i = 0; i + per <= n.length; i += per) {
      const a = n.slice(i, i + per); let to;
      if (c === "H") to = [a[0] + (rel ? cur[0] : 0), cur[1]];
      else if (c === "V") to = [cur[0], a[0] + (rel ? cur[1] : 0)];
      else { const e = a.slice(-2); to = [e[0] + (rel ? cur[0] : 0), e[1] + (rel ? cur[1] : 0)]; }
      const cmd = c === "M" && i > 0 ? "L" : c;
      segs.push({ cmd, from: cur, to, r: c === "A" ? [a[0], a[1]] : null });
      cur = to; if (cmd === "M") start = to;
    }
  }
  return segs;
}

// Last straight run of a path: from the end of the last curve (Q, C, A) to the final point; whole path when it has no curve.
export function lastRun(d) {
  const segs = parseD(d).filter((s) => s.cmd !== "Z");
  if (!segs.length) return { len: 0, from: null, to: null, endsStraight: false };
  const last = segs[segs.length - 1];
  const endsStraight = last.cmd === "L" || last.cmd === "H" || last.cmd === "V";
  let j = segs.length - 2;
  while (j >= 0 && !["Q", "C", "A"].includes(segs[j].cmd)) j--;
  const origin = j >= 0 ? segs[j].to : segs[0].to;
  return { len: endsStraight ? dist(origin, last.to) : 0, from: origin, to: last.to, endsStraight };
}

// Proper interior crossing of two orthogonal-or-general segments; null when parallel, touching at an end or outside.
export function crossing(a1, a2, b1, b2, eps = 1e-6) {
  const d1 = [a2[0] - a1[0], a2[1] - a1[1]], d2 = [b2[0] - b1[0], b2[1] - b1[1]];
  const den = d1[0] * d2[1] - d1[1] * d2[0];
  if (Math.abs(den) < eps) return null;
  const t = ((b1[0] - a1[0]) * d2[1] - (b1[1] - a1[1]) * d2[0]) / den;
  const s = ((b1[0] - a1[0]) * d1[1] - (b1[1] - a1[1]) * d1[0]) / den;
  const lenA = Math.hypot(...d1), lenB = Math.hypot(...d2);
  const m = 1e-3; // strictly interior, 0.001 of a world unit away from the ends
  if (t * lenA <= m || (1 - t) * lenA <= m || s * lenB <= m || (1 - s) * lenB <= m) return null;
  return [a1[0] + t * d1[0], a1[1] + t * d1[1]];
}

export const inside = (p, r, shrink = 0) => p[0] > r.x + shrink && p[0] < r.x + r.w - shrink && p[1] > r.y + shrink && p[1] < r.y + r.h - shrink;
export const rectEq = (a, b, tol) => ["x", "y", "w", "h"].every((k) => Math.abs(a[k] - b[k]) <= tol);
export const overlapArea = (a, b) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
export const parsePts = (s) => (s || "").trim().split(/\s+/).filter(Boolean).map((p) => p.split(",").map(Number));
export const norm = (s) => (s || "").replace(/\s+/g, " ").trim();

// Distance from point p to the side of rect r named N/E/S/W, and whether p's projection lies within the side's extent.
export function sideCheck(p, r, side) {
  if (side === "E") return { off: Math.abs(p[0] - (r.x + r.w)), within: p[1] >= r.y - 1e-6 && p[1] <= r.y + r.h + 1e-6 };
  if (side === "W") return { off: Math.abs(p[0] - r.x), within: p[1] >= r.y - 1e-6 && p[1] <= r.y + r.h + 1e-6 };
  if (side === "N") return { off: Math.abs(p[1] - r.y), within: p[0] >= r.x - 1e-6 && p[0] <= r.x + r.w + 1e-6 };
  return { off: Math.abs(p[1] - (r.y + r.h)), within: p[0] >= r.x - 1e-6 && p[0] <= r.x + r.w + 1e-6 };
}
