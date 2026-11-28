// usage: node sheet/build-sheet.mjs [--page=lab30a-standalone.html] [--scene=name,name]
// Screenshots each scene of scenes.json (1440x1000, real Chromium) into sheet/out/<scene>.png and writes out/contact-sheet.html.
// A scene whose __board.scene() answers {pending} gets a placeholder tile and no png (a stale picture would be a lie).
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { launch } from "../shots/cdp.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const args = Object.fromEntries(process.argv.slice(2).map((a) => a.replace(/^--/, "").split("=")).map(([k, v]) => [k, v ?? ""]));
const page = path.resolve(here, "..", args.page || "lab30a-standalone.html");
const only = args.scene ? args.scene.split(",") : null;
const scenes = JSON.parse(fs.readFileSync(path.join(here, "scenes.json"), "utf8")).filter((s) => !only || only.includes(s.name));
const out = path.join(here, "out");
fs.mkdirSync(out, { recursive: true });
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

const b = await launch({ width: 1440, height: 1000 });
const rows = [];
for (const s of scenes) {
  await b.open("file://" + page); // fresh page per scene: no state leaks between scenes
  const res = await b.ev(`JSON.stringify(__board.scene(${JSON.stringify(s.name)}))`);
  const r = { ...s, file: null, png: null };
  const parsed = res && !String(res).startsWith("EXC") ? JSON.parse(res) : { error: res };
  if (parsed.pending || parsed.error) r.pending = parsed.pending || parsed.error;
  else {
    await b.ev("__board.settled()");
    await b.sleep(250);
    r.state = JSON.parse(await b.ev("JSON.stringify(__board.state())"));
    r.file = path.join(out, s.name + ".png");
    await b.shot(r.file);
    r.png = fs.readFileSync(r.file).toString("base64");
  }
  rows.push(r);
  console.log(s.name, r.pending ? "pending " + r.pending : `${r.state.band} scale ${r.state.camera.scale.toFixed(3)}`);
}
const errs = b.errs.slice(0, 5);
b.close();
if (errs.length) console.log("page errors:", errs);

const fmt = (c) => `scale ${c.scale.toFixed(3)}, tx ${c.tx.toFixed(0)}, ty ${c.ty.toFixed(0)}`;
const tiles = rows.map((r) => `<figure id="${esc(r.name)}"><figcaption><a href="#${esc(r.name)}"><b>${esc(r.title)}</b></a>
<span>${esc(r.note)}</span>${r.state ? `<code>band ${esc(r.state.band)} / ${esc(fmt(r.state.camera))} / hat ${esc(r.state.hat)}</code>` : `<code>pending ${esc(r.pending)}</code>`}
<a href="${esc(path.basename(page))}#scene=${esc(r.name)}">open live: #scene=${esc(r.name)}</a></figcaption>
${r.png ? `<img alt="${esc(r.name)}" src="data:image/png;base64,${r.png}">` : `<div class="pend">not built yet (${esc(r.pending)})</div>`}</figure>`).join("\n");
fs.writeFileSync(path.join(out, "contact-sheet.html"), `<!doctype html><meta charset="utf-8"><title>Lab 30 contact sheet</title>
<style>body{font:14px system-ui;margin:16px;background:#f4f4f2;color:#222}h1{font-size:18px}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(640px,1fr));gap:16px}
figure{margin:0;background:#fff;border:1px solid #ccc;padding:8px}figcaption{display:flex;flex-direction:column;gap:2px;margin-bottom:6px}code{color:#666}
img{width:100%;border:1px solid #ddd}.pend{aspect-ratio:1.44;display:grid;place-items:center;background:#eee;color:#888}</style>
<h1>Lab 30 contact sheet: ${esc(path.basename(page))}, built ${new Date().toISOString().slice(0, 10)}</h1><div class="g">${tiles}</div>`);
console.log("wrote", path.join(out, "contact-sheet.html"));
