// ===== A: stacked planes in CSS 3D. Cards stand on their plane; links are real 3D lines; drag to orbit; button flattens to a 2D top view =====
const PITCH = 162, X0 = 30, CW = 150, CH = 60, NCOL = 9, W = NCOL * PITCH + 2 * X0 - 12, D = 500, GAP = 400;
const PY = [170, 340], SY = [150, 290, 430]; // foot lines on the plane
const scene = document.createElement("div"); scene.id = "scene"; $("#stage").appendChild(scene);
const mkPlane = (cls, label) => { const p = document.createElement("div"); p.className = "plane " + cls; p.style.cssText = `left:${-W / 2}px;top:${-D / 2}px;width:${W}px;height:${D}px`; p.innerHTML = `<div class="pl" style="color:${cls === "product" ? "#b4590a" : "#2f6f8f"}">${label}</div>`; scene.appendChild(p); return p; };
const planeP = mkPlane("product", "PRODUCT"), planeS = mkPlane("software", "SOFTWARE");
const pos = {};
for (const c of CARDS) {
  const [col, row] = c.layer === "product" ? PLACE_C[c.id] : SW_KIND[c.id];
  const x = X0 + col * PITCH, y = c.layer === "product" ? PY[row] : SY[row]; pos[c.id] = { x, y, p: c.layer === "product" ? planeP : planeS };
  const e = makeCard(c); e.style.left = x + "px"; e.style.top = y - CH + "px"; pos[c.id].p.appendChild(e);
}
const lines = LINKS.map((l, i) => { const e = document.createElement("div"); e.className = "l3" + (l.cross ? "" : " in"); scene.appendChild(e); LE[i] = e; return e; });
let rx = 56, rz = -14, flat = 0, goal = 0, anim = null;
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), lerp = (a, b, t) => a + (b - a) * t, sm = (t) => t * t * (3 - 2 * t);
function anchor(c, top) { // global scene coordinates of a card's foot, or of its top edge
  const q = pos[c.id], prod = c.layer === "product", t = flat;
  const gz = prod ? GAP * (1 - t) : 0, gyOff = prod ? -(D / 2 + 30) * t : (D / 2 + 30) * t;
  return top ? [q.x + CW / 2 - W / 2, q.y - CH * t - D / 2 + gyOff, gz + CH * (1 - t)] : [q.x + CW / 2 - W / 2, q.y - D / 2 + gyOff, gz];
}
function render() {
  const st = $("#stage"), t = flat, s0 = Math.min(st.clientWidth / 1950, st.clientHeight / 900), s1 = Math.min(st.clientWidth / (W + 40), st.clientHeight / (2 * D + 90));
  scene.style.transform = `scale(${lerp(s0, s1, t)}) rotateX(${rx * (1 - t)}deg) rotateZ(${rz * (1 - t)}deg) translate3d(0,0,${-GAP / 2 * (1 - t)}px)`;
  scene.style.top = lerp(47, 50, t) + "%";
  planeP.style.transform = `translate3d(0,${-(D / 2 + 30) * t}px,${GAP * (1 - t)}px)`; planeS.style.transform = `translate3d(0,${(D / 2 + 30) * t}px,0)`;
  for (const c of CARDS) EL[c.id].style.transform = `rotateX(${-90 * (1 - t)}deg)`;
  LINKS.forEach((l, i) => { const A = anchor(CB[l.s], l.cross), B = anchor(CB[l.t], false); const [x1, y1, z1] = l.cross ? B : anchor(CB[l.s], false), [x2, y2, z2] = l.cross ? A : anchor(CB[l.t], false);
    const dx = x2 - x1, dy = y2 - y1, dz = z2 - z1, L = Math.hypot(dx, dy, dz), a = Math.atan2(dy, dx) * 180 / Math.PI, b = -Math.asin(dz / L) * 180 / Math.PI;
    lines[i].style.width = L + "px"; lines[i].style.transform = `translate3d(${x1}px,${y1}px,${z1}px) rotateZ(${a}deg) rotateY(${b}deg)`; });
}
// product foot -> software card top for cross links (product plane is the upper one), foot to foot inside a plane
function animate(to) { cancelAnimationFrame(anim); const from = flat, t0 = performance.now(); const step = (n) => { const k = Math.min(1, (n - t0) / 900); flat = lerp(from, to, sm(k)); render(); if (k < 1) anim = requestAnimationFrame(step); }; anim = requestAnimationFrame(step); }
$("#ctl").innerHTML = `<button id="fl">Flatten to 2D</button><button id="rs">Reset view</button><span class="legend">drag the background to orbit (limited) · click a card</span>`;
$("#fl").onclick = () => { const to = flat < 0.5 ? 1 : 0; $("#fl").textContent = to ? "Back to 3D" : "Flatten to 2D"; animate(to); };
$("#rs").onclick = () => { rx = 56; rz = -14; render(); };
let drag = null;
$("#stage").addEventListener("pointerdown", (e) => { if (e.target.closest(".card")) return; drag = { x: e.clientX, y: e.clientY, rx, rz }; $("#stage").setPointerCapture(e.pointerId); });
$("#stage").addEventListener("pointermove", (e) => { if (!drag) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (Math.abs(dx) + Math.abs(dy) > 4) dragged = true;
  rz = clamp(drag.rz + dx * 0.12, -32, 8); rx = clamp(drag.rx - dy * 0.12, 42, 68); render(); });
$("#stage").addEventListener("pointerup", () => { drag = null; setTimeout(() => (dragged = false), 0); });
addEventListener("resize", render); wireClicks($("#stage")); summary(); render(); apply();
window.setFlat = (v) => { flat = v; render(); };
