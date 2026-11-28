// Uniform grid over rectangles so point-in-any-rect tests stay cheap on 300-card boards.
export class Grid {
  constructor(cell = 200) { this.cell = cell; this.m = new Map(); }
  add(r, tag) {
    const c = this.cell, it = { r, tag };
    for (let x = Math.floor(r.x / c); x <= Math.floor((r.x + r.w) / c); x++) for (let y = Math.floor(r.y / c); y <= Math.floor((r.y + r.h) / c); y++) {
      const k = x + "," + y; (this.m.get(k) || this.m.set(k, []).get(k)).push(it);
    }
  }
  at(p) { return this.m.get(Math.floor(p[0] / this.cell) + "," + Math.floor(p[1] / this.cell)) || []; }
}
