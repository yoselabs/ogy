// node build.mjs : reads the lab 29C tool-library snapshot + icons, derives cards and cross-layer links,
// and writes the three standalone pages (a-stacked-planes, b-pull-apart, c-aligned-bands).
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const L29 = path.join(here, "../lab29c/src");
const src = (n) => fs.readFileSync(path.join(here, "src", n), "utf8");
const D = new Function(fs.readFileSync(path.join(L29, "data.js"), "utf8") + ";return D")();
const ICON = new Function(fs.readFileSync(path.join(L29, "icons.js"), "utf8") + ";return ICON")();
const KC = new Function(fs.readFileSync(path.join(L29, "core.js"), "utf8").match(/const KC=\{[^}]*\}/s)[0] + ";return KC")();
const N = Object.fromEntries(D.nodes.map((n) => [n.id, n]));
const human = (k) => String(k ?? "").replace(/[-_]/g, " ").replace(/^./, (c) => c.toUpperCase());
const PROD = ["goal", "capability", "step", "actor", "entity"], SOFT = ["interface", "handler", "dependency", "rule", "setting"];
const keep = (n) => (n.layer === "product" && PROD.includes(n.kind) && n.area !== "product/shared") || (n.layer === "software" && SOFT.includes(n.kind));
const stepOf = (id) => { let n = N[id]; while (n && n.kind !== "step") n = N[n.parent]; return n; };
const NATURE = { human: "person", ai: "star", program: "server" }, FORM = { web: "web", cli: "cli", file: "file" };
const ICOFOR = { goal: "goal", capability: "cap", entity: "table", handler: "code", dependency: "plug", rule: "shield", setting: "sliders", step: "call" };
const cards = D.nodes.filter(keep).map((n) => {
  const wf = n.kind === "step" ? N[n.parent] : null;
  const act = n.kind === "step" ? D.edges.find((e) => e.s === n.id && e.f === "actor") : null;
  return { id: n.id, kind: n.kind, layer: n.layer, title: human(n.key), says: n.says || "",
    icon: n.kind === "actor" ? NATURE[n.nature] : n.kind === "interface" ? FORM[n.form] || "web" : ICOFOR[n.kind],
    tag: n.kind === "actor" ? n.nature : n.kind === "interface" ? n.form : "", wf: wf ? human(wf.key) : null,
    wfKey: wf ? wf.key : null, actor: act ? human(N[act.t].key) : null, color: KC[n.kind] };
});
const have = new Set(cards.map((c) => c.id));
const links = [], seen = new Set();
const add = (a, b, verb, extra = {}) => { if (!have.has(a) || !have.has(b)) return; const k = a + b + verb; if (seen.has(k)) return; seen.add(k);
  links.push({ s: a, t: b, verb, cross: N[a].layer !== N[b].layer, ...extra }); };
for (const e of D.edges) {
  if (e.f === "serves") add(e.s, e.t, "serves");
  else if (e.f === "performs") { const st = stepOf(e.t); if (st) add(e.s, st.id, "performs"); }
  else if (["realizes", "shows", "allows"].includes(e.f) && N[e.s].layer === "software") add(e.s, e.t, e.f);
  else if (e.f === "uses" || (e.f === "satisfies" && N[e.s].layer === "software")) add(e.s, e.t, e.f);
}
const css = src("common.css"), common = src("common.js");
const data = `const CARDS=${JSON.stringify(cards)};const LINKS=${JSON.stringify(links)};const ICON=${JSON.stringify(Object.fromEntries(Object.keys(ICON).map((k) => [k, ICON[k]])))};`;
const PAGES = { "a-stacked-planes": ["A  Stacked planes", "a.js", "a.css"], "b-pull-apart": ["B  Pull apart", "b.js", "b.css"], "c-aligned-bands": ["C  Aligned bands", "c.js", "c.css"] };
for (const [file, [title, js, extra]] of Object.entries(PAGES)) {
  const html = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>Layers POC ${title}</title>\n<style>${css}\n${src(extra)}</style></head><body>\n${src("body.html").replace("{{TITLE}}", title)}\n<script>\n${data}\n${common}\n${src(js)}\n</script></body></html>\n`;
  fs.writeFileSync(path.join(here, file + ".html"), html);
  console.log(file, html.length);
}
console.log(cards.length, "cards", links.length, "links", links.filter((l) => l.cross).length, "cross");
