// Shared readers on top of window.__qa (drawn geometry, world units).
export async function snapshot(ctx, want = {}) {
  const s = { cam: await ctx.qa("cam()"), band: await ctx.qa("band()") };
  s.scale = s.cam.scale;
  if (want.edges) s.edges = await ctx.qa("edges()");
  if (want.outlines || want.rects) s.outlines = await ctx.qa("outlines()");
  if (want.partRects || want.rects) s.partRects = await ctx.qa("partRects()");
  if (want.texts) s.texts = await ctx.qa("texts()");
  if (want.cards) s.cards = await ctx.qa("cards()");
  if (want.areas) s.areas = await ctx.qa("areas()");
  if (s.outlines || s.partRects) {
    s.rect = new Map();
    for (const o of s.outlines || []) s.rect.set(`${o.node}|card`, o.rect);
    for (const p of s.partRects || []) s.rect.set(`${p.node}|${p.part}`, p.rect);
  }
  return s;
}

export const partDepth = (part) => (part === "card" || part === "head" ? 1 : part.split("/").length);
// Arbitrated 2026-11-27: a row is any part below a step slot: step/x/case/y or step/x/timeout.
export const isRow = (part) => { const a = part.split("/"); return a[0] === "step" && a.length >= 3; };
export const parentOf = (part) => { const a = part.split("/"); return a.length === 3 && a[0] === "step" ? a.slice(0, 2).join("/") : a.length > 2 ? a.slice(0, -2).join("/") : "card"; };

// The drawn rectangle that carries the border for (node, part, side), and the rectangle that gives the extent along the side.
// Rows have W and E ports only, at the SLOT's side x (CONTRACT section 1) and the row's vertical span.
export function borderOf(s, node, part, side) {
  const own = s.rect.get(`${node}|${part}`);
  if (!own) return null;
  if (isRow(part)) {
    const slot = s.rect.get(`${node}|${parentOf(part)}`);
    if (!slot) return null;
    return { border: slot, extent: own, row: true };
  }
  return { border: own, extent: own, row: false };
}

// Expected (node, part) by the fallback chain on the band's table: true end, its row, its step slot, then the card.
export function resolveEnd(geomBand, node, trueAddr) {
  const g = geomBand?.[node]; if (!g) return null;
  let part = trueAddr === node ? "card" : trueAddr.startsWith(node + "/") ? trueAddr.slice(node.length + 1) : "card";
  while (part !== "card") { if (g.parts?.[part]) return { node, part }; part = parentOf(part); }
  return { node, part: "card" };
}

// Arbitrated 2026-11-27: pieces are in travel order (from end first, to end last); the DOM order is kept.
export const orderPieces = (e) => [...e.bodies];

export async function tables(ctx, band) {
  const nodes = await ctx.ev("window.__board.nodes()");
  const geom = await ctx.ev(`window.__board.geom(${JSON.stringify(band)})`);
  return { nodes: new Map(nodes.map((n) => [n.id, n])), geom };
}
