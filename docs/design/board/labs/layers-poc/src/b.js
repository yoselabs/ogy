// ===== B: pull apart. One flat picture at 0 (software tucked under what it touches), two clean bands at 1 =====
const PITCH = 162, X0 = 30, CW = 150, CH = 60, NCOL = 9, W = NCOL * PITCH + 2 * X0 - 12, H = 580, RP = 78;
const PROW = [52, 136], MERGE_Y = 214, BAND_Y = 340;
const world = $("#world"); world.style.width = W + "px"; world.style.height = H + "px";
const NS = "http://www.w3.org/2000/svg";
const svg = document.createElementNS(NS, "svg"); svg.setAttribute("width", W); svg.setAttribute("height", H); svg.style.cssText = "position:absolute;left:0;top:0;z-index:1;overflow:visible"; world.appendChild(svg);
const mkS = (t, a) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); svg.appendChild(e); return e; };
const mkBand = (col, label, top, h) => { const d = document.createElement("div"); d.style.cssText = `position:absolute;left:8px;top:${top}px;width:${W - 16}px;height:${h}px;border:1.5px solid ${col}88;background:${col}10;border-radius:10px;opacity:0`; d.innerHTML = `<div style="position:absolute;left:12px;top:7px;font-size:11px;font-weight:700;letter-spacing:.12em;color:${col}">${label}</div>`; world.appendChild(d); return d; };
const bandP = mkBand("#b4590a", "PRODUCT", 6, 206), bandS = mkBand("#2f6f8f", "SOFTWARE", BAND_Y - 46, 290);
const P = {}; // id -> {x0,y0 merged; x1,y1 stack; x2,y2 kind}
for (const c of CARDS) {
  if (c.layer === "product") { const [col, row] = PLACE_C[c.id]; P[c.id] = { x0: X0 + col * PITCH, y0: PROW[row], fixed: true }; continue; }
  const [c1, r1] = SW_COL[c.id], [c2, r2] = SW_KIND[c.id];
  P[c.id] = { x0: X0 + c1 * PITCH, y0: MERGE_Y + RP * r1, x1: X0 + c1 * PITCH, y1: BAND_Y + RP * r1, x2: X0 + c2 * PITCH, y2: BAND_Y + RP * r2 };
}
for (const c of CARDS) world.appendChild(makeCard(c));
const lerp = (a, b, t) => a + (b - a) * t, sm = (t) => t * t * (3 - 2 * t);
let pull = 0, anim = null;
function place() {
  const p = pull, a = sm(Math.min(1, p * 2)), b = sm(Math.max(0, p * 2 - 1));
  for (const c of CARDS) { const q = P[c.id]; let x = q.x0, y = q.y0;
    if (!q.fixed) { x =lerp(q.x1, q.x2, b); y = lerp(lerp(q.y0, q.y1, a), q.y2, b); }
    q.x = x; q.y = y; const e = EL[c.id]; e.style.left = x + "px"; e.style.top = y + "px"; }
  bandP.style.opacity = bandS.style.opacity = sm(p);
  LINKS.forEach((l, i) => { const A = P[l.s], B = P[l.t]; let d;
    if (l.cross) { const sx = A.x + CW / 2, sy = A.y, tx = B.x + CW / 2, ty = B.y + CH, ym = (sy + ty) / 2; d = `M${sx},${sy} C${sx},${ym} ${tx},${ym} ${tx},${ty}`; }
    else d = `M${A.x + CW / 2},${A.y + CH / 2} L${B.x + CW / 2},${B.y + CH / 2}`;
    const e = LE[i] || (LE[i] = mkS("path", { class: "lk" + (l.cross ? "" : " in") })); e.setAttribute("d", d);
    if (l.cross && !e.classList.contains("on")) e.style.strokeWidth = (1.3 + 1.6 * sm(p)) + "px";
    else e.style.strokeWidth = "";
    if (!e.lab) { e.lab = mkS("text", { class: "lab" }); e.lab.textContent = l.verb; }
    e.lab.setAttribute("x", (A.x + B.x) / 2 + CW / 2 + 6); e.lab.setAttribute("y", (A.y + B.y + CH) / 2); });
  $("#rng").value = Math.round(p * 100);
}
function go(to) { cancelAnimationFrame(anim); const from = pull, t0 = performance.now(); const step = (t) => { const k = Math.min(1, (t - t0) / 1100); pull = lerp(from, to, sm(k)); place(); if (k < 1) anim = requestAnimationFrame(step); }; anim = requestAnimationFrame(step); }
$("#ctl").innerHTML = `<button id="pb">Pull apart</button><input id="rng" type="range" min="0" max="100" value="0"><span class="legend">press P · 0 = one picture, 100 = two bands</span>`;
$("#pb").onclick = () => go(pull < 0.5 ? 1 : 0);
$("#rng").oninput = (e) => { cancelAnimationFrame(anim); pull = e.target.value / 100; place(); };
addEventListener("keydown", (e) => { if (e.key === "p" || e.key === "P") $("#pb").click(); });
function fit() { const st = $("#stage"), s = Math.min(st.clientWidth / W, st.clientHeight / H); world.style.transform = `translate(${(st.clientWidth - W * s) / 2}px,${(st.clientHeight - H * s) / 2}px) scale(${s})`; }
addEventListener("resize", fit); fit(); wireClicks($("#stage")); summary(); place(); apply();
window.setPull = (v) => { cancelAnimationFrame(anim); pull = v; place(); };
