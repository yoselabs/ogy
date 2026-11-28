// ===== C: aligned bands. Product band above; every software card directly under the product step it serves =====
const PITCH = 162, X0 = 30, CW = 150, CH = 60, NCOL = 9, W = NCOL * PITCH + 2 * X0 - 12;
const PROW = [52, 136], PB = 196, SROW = [286, 364, 442], SB_TOP = 244, H = 540;
const world = $("#world"); world.style.width = W + "px"; world.style.height = H + "px";
const NS = "http://www.w3.org/2000/svg";
const svg = document.createElementNS(NS, "svg"); svg.setAttribute("width", W); svg.setAttribute("height", H); svg.style.cssText = "position:absolute;left:0;top:0;z-index:1;overflow:visible";
world.appendChild(svg);
const mkS = (t, a, p = svg) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); p.appendChild(e); return e; };
const band = (y, h, col, label) => { world.insertAdjacentHTML("beforeend", `<div style="position:absolute;left:8px;top:${y}px;width:${W - 16}px;height:${h}px;border:1.5px solid ${col}66;background:${col}0d;border-radius:10px"></div><div style="position:absolute;left:20px;top:${y + 7}px;font-size:11px;font-weight:700;letter-spacing:.12em;color:${col}">${label}</div>`); };
band(6, 206, "#b4590a", "PRODUCT");
band(SB_TOP, 296, "#2f6f8f", "SOFTWARE");
const pos = {}; // id -> {x,y}
for (const c of CARDS) {
  const [col, row] = c.layer === "product" ? PLACE_C[c.id] : SW_COL[c.id];
  const x = X0 + col * PITCH, y = c.layer === "product" ? PROW[row] : SROW[row];
  pos[c.id] = { x, y, col, row }; const e = makeCard(c); e.style.left = x + "px"; e.style.top = y + "px"; world.appendChild(e);
}
for (const s of UNC) { const p = pos[s.id]; world.insertAdjacentHTML("beforeend", `<div class="gap" style="position:absolute;left:${p.x}px;top:${SROW[0]}px;width:${CW}px;height:${CH}px;border:1.5px dashed #c92a2a;border-radius:6px;background:#fff5f588;color:#c92a2a;font-size:10px;font-weight:600;padding:8px 8px;line-height:1.3">nothing serves or performs<br>${s.title} (${s.wf.toLowerCase()})</div>`); }
// links: cross-layer ones are short and vertical, stacked cards go up a spine in the gutter; same-layer ones run in a lane under the band
const ends = {};
for (const l of LINKS) if (l.cross) (ends[l.t] ??= []).push(l);
let lane = 0;
LINKS.forEach((l, i) => {
  const a = pos[l.s], b = pos[l.t]; let d;
  if (l.cross) {
    const grp = ends[l.t], k = grp.indexOf(l), off = (k - (grp.length - 1) / 2) * 15, px = b.x + CW / 2 + off, py = b.y + CH;
    if (a.row === 0) { const sx = a.x + CW / 2, ym = (a.y + py) / 2; d = `M${sx},${a.y} C${sx},${ym} ${px},${ym} ${px},${py}`; }
    else { const sp = a.x - 7; d = `M${a.x},${a.y + CH / 2} H${sp} V${py + 16} L${px},${py}`; }
  } else if (a.col === b.col) d = `M${a.x + CW / 2},${a.y + CH} V${b.y}`;
  else { const ly = SROW[2] + CH + 12 + (lane++ % 3) * 7, ax = a.x + CW / 2 + 10 * (lane % 3), bx = b.x + CW / 2 - 10 * (lane % 3); d = `M${ax},${a.y + CH} V${ly} H${bx} V${b.y + CH}`; }
  const p = mkS("path", { d, class: "lk" + (l.cross ? "" : " in") }); LE[i] = p;
  const pt = p.getPointAtLength(p.getTotalLength() * 0.5), t = mkS("text", { x: pt.x + 4, y: pt.y, class: "lab" }); t.textContent = l.verb; p.lab = t;
});
function fit() { const st = $("#stage"), s = Math.min(st.clientWidth / W, st.clientHeight / H); world.style.transform = `translate(${(st.clientWidth - W * s) / 2}px,${(st.clientHeight - H * s) / 2}px) scale(${s})`; }
addEventListener("resize", fit); fit(); wireClicks($("#stage")); summary(); apply();
$("#ctl").innerHTML = `<span class="legend">columns = workflow steps · <s></s>= step nothing carries</span>`;
