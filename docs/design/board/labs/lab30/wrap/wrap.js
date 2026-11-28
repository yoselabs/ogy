// Balanced word-wrap. Pure: no DOM. measure(str, px) -> width is passed in.
// Breaks only at spaces and after hyphens; fewest lines, then least sum of squared slack.

const ELL = '…';
export const normalise = (s) => String(s).split(/\s+/).filter(Boolean).join(' ');

// Words -> pieces. A piece is a run with no break inside; sp = a space precedes it.
function pieces(src) {
  const out = [];
  for (const word of src.split(' ')) {
    (word.match(/[^-]*-+|[^-]+/g) || []).forEach((t, i) => out.push({ t, sp: i === 0 && out.length > 0 }));
  }
  return out;
}

const lineText = (ps, i, j, tail) => {
  let s = '';
  for (let k = i; k < j; k++) s += (ps[k].sp && k > i ? ' ' : '') + ps[k].t;
  return s + tail;
};

// Break at a space right after a piece ending in '-': keep one marker space so the join stays exact.
const tailAt = (ps, j) => (j < ps.length && ps[j].sp && ps[j - 1].t.endsWith('-') ? ' ' : '');

function layout(ps, width, measure, px) {
  const n = ps.length, memo = new Map();
  const w = (i, j) => {
    const k = i * (n + 1) + j;
    if (!memo.has(k)) memo.set(k, measure(lineText(ps, i, j, ''), px));
    return memo.get(k);
  };
  const best = new Array(n + 1).fill(null);
  best[n] = { lines: 0, cost: 0, next: n };
  for (let i = n - 1; i >= 0; i--) {
    for (let j = i + 1; j <= n; j++) {
      const wd = w(i, j);
      if (wd > width) break;
      const r = best[j];
      if (!r) continue;
      const cand = { lines: r.lines + 1, cost: r.cost + (width - wd) ** 2, next: j };
      const b = best[i];
      if (!b || cand.lines < b.lines || (cand.lines === b.lines && cand.cost < b.cost - 1e-9)) best[i] = cand;
    }
  }
  if (!best[0]) return null;
  const lines = [];
  for (let i = 0; i < n; i = best[i].next) lines.push(lineText(ps, i, best[i].next, tailAt(ps, best[i].next)));
  return lines;
}

function truncate(t, room, measure, px) {
  const cs = Array.from(t);
  while (cs.length > 1 && measure(cs.join('') + ELL, px) > room) cs.pop();
  return cs.join('') + ELL;
}

export function wrapText(text, opts) {
  const { measure, minPx = 11, capWidth = 480, pad = 0 } = opts;
  let { width, fontPx } = opts;
  const src = String(text ?? '');
  const norm = normalise(src);
  const res = (lines, truncated, fit) => ({ lines, fontPx, width, truncated, src, fit });
  if (!norm) return res([], false, { need: null });
  let ps = pieces(norm);
  const longest = (px) => Math.max(...ps.map((p) => measure(p.t, px)));
  let fit = { need: null };
  if (longest(fontPx) > width - pad) {
    // (1) lower the font to the floor
    const from = fontPx;
    let px = fontPx;
    while (px > minPx && longest(px) > width - pad) px = Math.max(minPx, px - 1);
    fontPx = Math.min(px, from);
    fit = { need: 'font', from, to: fontPx };
    // (2) widen the box up to the cap
    if (longest(fontPx) > width - pad) {
      const need = Math.ceil(longest(fontPx)) + pad;
      if (need <= capWidth) {
        width = Math.max(width, need);
        fit = { need: 'width', from, to: fontPx, width };
      } else {
        // (3) last resort: ellipsis
        width = Math.max(width, capWidth);
        ps = ps.map((p) => (measure(p.t, fontPx) > width - pad ? { ...p, t: truncate(p.t, width - pad, measure, fontPx) } : p));
        fit = { need: 'ellipsis', from, to: fontPx, width };
        return res(layout(ps, width - pad, measure, fontPx), true, fit);
      }
    }
  }
  return res(layout(ps, width - pad, measure, fontPx), false, fit);
}

// Lines back to one string, whitespace-normalised (C6: equals normalise(src)).
export function joinLines(lines) {
  let s = '';
  lines.forEach((l, i) => { s += (i && !s.endsWith('-') ? ' ' : '') + l; });
  return normalise(s);
}
