// ===== shared: cards, derived coverage, selection, info line. Layout and drawing live in a.js / b.js / c.js =====
const $ = (s) => document.querySelector(s);
const CB = Object.fromEntries(CARDS.map((c) => [c.id, c]));
const EL = {}, LE = [];
for (const c of CARDS) { c.out = []; c.in = []; }
LINKS.forEach((l, i) => { l.i = i; CB[l.s].out.push(l); CB[l.t].in.push(l); });
for (const c of CARDS) { c.carriers = c.in.filter((l) => l.cross); c.unc = c.kind === "step" && !c.carriers.length; }
const STEPS = CARDS.filter((c) => c.kind === "step"), UNC = STEPS.filter((c) => c.unc);
const short = (id) => id.split("/").pop();
const svgIcon = (n) => `<svg viewBox="0 0 16 16">${ICON[n] || ICON.arrow}</svg>`;
const titleOf = (c) => (c.kind === "step" ? c.title + " (" + c.wf.toLowerCase() + ")" : c.title);
function meta(c) {
  if (c.kind === "step") return c.unc ? "not covered" : "carried by " + c.carriers.length + " · " + (c.actor || "system");
  const x = c.out.filter((l) => l.cross);
  if (x.length) return [...new Set(x.map((l) => l.verb))].join(", ") + " " + x.map((l) => CB[l.t].title).join(", ");
  const u = c.out.filter((l) => !l.cross);
  if (u.length) return u[0].verb + " " + u.map((l) => CB[l.t].title).join(", ");
  const r = c.in;
  if (r.length) return (r[0].cross ? "carried by " : "used by ") + r.length;
  return c.layer === "software" ? "no product link here" : c.tag || "";
}
function makeCard(c) {
  const e = document.createElement("div");
  e.className = "card " + c.layer + (c.unc ? " unc" : "") + (c.layer === "software" ? " soft" : "");
  e.dataset.id = c.id; e.style.setProperty("--kc", c.color);
  e.innerHTML = `<div class="h">${svgIcon(c.icon || "arrow")}<b>${c.title}</b><i>${c.tag || c.kind}</i></div><div class="s">${c.says}</div><div class="m">${meta(c)}</div>`;
  EL[c.id] = e; return e;
}
let SEL = null;
function related(id) {
  const c = CB[id], strong = new Set(), soft = new Set(), sl = new Set(), sf = new Set();
  for (const l of [...c.out, ...c.in]) if (l.cross) { strong.add(l.s === id ? l.t : l.s); sl.add(l.i); }
  for (const x of [id, ...strong]) for (const l of [...CB[x].out, ...CB[x].in]) { if (l.cross) continue; const o = l.s === x ? l.t : l.s; if (o !== id && !strong.has(o)) soft.add(o); sf.add(l.i); }
  return { strong, soft, sl, sf };
}
const names = (ids) => [...ids].map((i) => "<u>" + CB[i].title + "</u>").join(", ");
function infoHtml(id) {
  if (!id) return `<div>Click a product step to see what carries it, or a software card to see what it serves.</div><div class="lg">${UNC.length ? `<span class="bad">Not covered:</span> ` + UNC.map((c) => c.title + " (" + c.wf.toLowerCase() + ")").join(", ") + " · " : ""}red dashed = no interface serves the step and no handler performs its rows.</div>`;
  const c = CB[id], R = related(id), x = [...c.out, ...c.in].filter((l) => l.cross);
  const via = [...R.soft].length ? `<div class="v">behind it, same layer: ${names(R.soft)}</div>` : "";
  if (c.kind === "step") {
    if (c.unc) return `<div><u>${titleOf(c)}</u> <span class="bad">is not covered</span>: no interface serves it and no handler performs its rows.</div>`;
    return `<div><u>${titleOf(c)}</u> is carried by ` + c.carriers.map((l) => `<u>${CB[l.s].title}</u> <span class="v">${l.verb}</span>`).join(", ") + `.</div>${via}`;
  }
  if (c.layer === "product") return x.length ? `<div><u>${c.title}</u> (${c.kind}) is touched by ` + x.map((l) => `<u>${CB[l.s].title}</u> <span class="v">${l.verb}</span>`).join(", ") + `.</div>${via}` : `<div><u>${c.title}</u> (${c.kind}): nothing in the software layer links to it (not a gap the ontology checks).</div>`;
  return x.length ? `<div><u>${c.title}</u> (${c.kind}) ` + x.map((l) => `<span class="v">${l.verb}</span> <u>${CB[l.t].title}</u>`).join(", ") + `.</div>${via}` : `<div><u>${c.title}</u> (${c.kind}) links to no product entry shown here.${R.soft.size ? " Same layer: " + names(R.soft) + "." : ""}</div>`;
}
function apply() {
  const R = SEL ? related(SEL) : null;
  for (const c of CARDS) { const e = EL[c.id], s = c.id === SEL, h = !!R && R.strong.has(c.id), so = !!R && R.soft.has(c.id);
    e.classList.toggle("sel", s); e.classList.toggle("hl", h); e.classList.toggle("soft2", so); e.classList.toggle("dim", !!R && !s && !h && !so); }
  LINKS.forEach((l, i) => { const e = LE[i]; if (!e) return; const on = !!R && R.sl.has(i), so = !!R && R.sf.has(i);
    e.classList.toggle("on", on); e.classList.toggle("soft", so); e.classList.toggle("dim", !!R && !on && !so);
    if (e.lab) { e.lab.classList.toggle("on", on || so); } });
  $("#info").innerHTML = infoHtml(SEL);
  if (window.onSelect) onSelect(SEL, R);
}
function select(id) { SEL = SEL === id ? null : id; apply(); }
let dragged = false;
function wireClicks(root) {
  root.addEventListener("click", (ev) => { if (dragged) { dragged = false; return; } const c = ev.target.closest(".card"); if (c) select(c.dataset.id); else if (SEL) select(SEL); });
  addEventListener("keydown", (ev) => { if (ev.key === "Escape" && SEL) select(SEL); });
}
function summary() {
  $("#sum").innerHTML = `${STEPS.length} steps · ${STEPS.length - UNC.length} carried · <em>${UNC.length} not covered</em> (${UNC.map((c) => c.title).join(", ")})`;
}
const PLACE_C = { // product: [col,row]; row 0 = context, row 1 = steps and the actors/entities software touches
  "product/lending/goal/tools-reach-members": [2, 0], "product/lending/capability/lend-tools": [3, 0], "product/lending/actor/member": [4, 0], "product/lending/actor/reminder-bot": [5, 0], "product/lending/entity/tool": [0, 0],
  "product/lending/workflow/borrow/step/standing": [0, 1], "product/lending/workflow/borrow/step/ask": [1, 1], "product/lending/workflow/borrow/step/record": [2, 1],
  "product/lending/workflow/close-loan/step/close": [3, 1], "product/lending/workflow/notify/step/send": [4, 1], "product/lending/workflow/remind/step/call": [5, 1],
  "product/lending/actor/mail-relay": [6, 1], "product/lending/actor/owner": [7, 1], "product/lending/entity/loan": [8, 1] };
const SW_COL = { // software column = the product card it is under, and its stack row
  "software/lending/interface/borrow-page": [1, 0], "software/lending/interface/borrow-cli": [1, 1], "software/lending/interface/leave-button": [1, 2],
  "software/lending/handler/lend": [2, 0], "software/lending/handler/send-reminder": [4, 0], "software/lending/dependency/mailer": [6, 0], "software/lending/rule/one-reminder-a-day": [6, 1],
  "software/lending/interface/loans-report": [7, 0], "software/lending/setting/smtp-host": [8, 0], "software/lending/setting/remind-every": [8, 1] };
const SW_KIND = { // software by its own kind: row 0 interfaces, row 1 handler/dependency/rule, row 2 settings
  "software/lending/interface/borrow-page": [1, 0], "software/lending/interface/borrow-cli": [2, 0], "software/lending/interface/leave-button": [3, 0], "software/lending/interface/loans-report": [7, 0],
  "software/lending/handler/lend": [2, 1], "software/lending/handler/send-reminder": [4, 1], "software/lending/dependency/mailer": [6, 1], "software/lending/rule/one-reminder-a-day": [7, 1],
  "software/lending/setting/smtp-host": [0, 2], "software/lending/setting/remind-every": [8, 2] };
