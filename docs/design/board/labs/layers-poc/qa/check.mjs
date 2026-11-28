// usage: [CHROME=<binary>] [OUT=<folder>] node qa/check.mjs
// Real mouse/keyboard events over CDP at 1600x1000: select, orbit, flatten, pull apart; card-overlap audit; console errors; screenshots.
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
const OUT = process.env.OUT || path.join(here, "../shots");
fs.mkdirSync(OUT, { recursive: true });
const CHROME = process.env.CHROME || "/nix/store/hm4rnivlsid3bqi1zdzlvfbkdvgv9v13-chromium-unwrapped-156.0.8078.47/libexec/chromium/chromium";
const port = 9500 + Math.floor(Math.random() * 400);
const proc = spawn(CHROME, ["--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", `--remote-debugging-port=${port}`, `--user-data-dir=${fs.mkdtempSync(path.join(os.tmpdir(), "layers-poc-"))}`, "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let tabs;
for (let i = 0; i < 50; i++) { try { tabs = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); if (tabs.length) break; } catch {} await sleep(200); }
const ws = new WebSocket(tabs.find((t) => t.type === "page").webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let id = 0; const pend = new Map(); let errs = [];
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id && pend.has(d.id)) { pend.get(d.id)(d.result || d); pend.delete(d.id); }
  else if (d.method === "Runtime.exceptionThrown") errs.push(d.params.exceptionDetails.exception?.description?.split("\n")[0] || d.params.exceptionDetails.text);
  else if (d.method === "Runtime.consoleAPICalled" && d.params.type === "error") errs.push("console: " + d.params.args.map((a) => a.value ?? a.description).join(" "));
  else if (d.method === "Log.entryAdded" && d.params.entry.level === "error") errs.push("log: " + d.params.entry.text); };
const send = (method, params = {}) => new Promise((r) => { pend.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
const ev = async (e) => { const r = await send("Runtime.evaluate", { expression: e, returnByValue: true, awaitPromise: true }); return r.result?.value ?? r.exceptionDetails?.exception?.description; };
const mouse = (type, x, y) => send("Input.dispatchMouseEvent", { type, x, y, button: "left", buttons: type === "mouseReleased" ? 0 : 1, clickCount: 1 });
const click = async (x, y) => { await mouse("mouseMoved", x, y); await mouse("mousePressed", x, y); await mouse("mouseReleased", x, y); await sleep(80); };
const key = async (k) => { await send("Input.dispatchKeyEvent", { type: "keyDown", key: k, text: k }); await send("Input.dispatchKeyEvent", { type: "keyUp", key: k }); };
const shot = async (name) => { const r = await send("Page.captureScreenshot", { format: "png" }); fs.writeFileSync(`${OUT}/${name}.png`, Buffer.from(r.data, "base64")); };
await send("Page.enable"); await send("Runtime.enable"); await send("Log.enable");
await send("Emulation.setDeviceMetricsOverride", { width: 1600, height: 1000, deviceScaleFactor: 1, mobile: false });
const fails = []; const log = console.log; const fail = (m) => { fails.push(m); log("  FAIL", m); };
const ok = (c, m) => { if (!c) fail(m); else log("  ok  ", m); };
const center = (id) => ev(`(()=>{const r=document.querySelector('[data-id="${id}"]').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()`);
const hl = () => ev(`[...document.querySelectorAll('.card.hl')].map(e=>e.dataset.id.split('/').pop()).sort().join(',')`);
const info = () => ev(`document.getElementById('info').innerText`);
// pairs of cards whose boxes intersect by more than 3px both ways (text overlap) in the current view
const overlaps = () => ev(`(()=>{const c=[...document.querySelectorAll('.card')].map(e=>({id:e.dataset.id.split('/').pop(),r:e.getBoundingClientRect()}));const o=[];for(let i=0;i<c.length;i++)for(let j=i+1;j<c.length;j++){const a=c[i].r,b=c[j].r;if(a.left+3<b.right&&a.right-3>b.left&&a.top+3<b.bottom&&a.bottom-3>b.top)o.push(c[i].id+'~'+c[j].id)}return o})()`);
const ASK = "product/lending/workflow/borrow/step/ask", CLOSE = "product/lending/workflow/close-loan/step/close", SEND = "product/lending/workflow/notify/step/send";
const PAGE = "software/lending/interface/borrow-page", MAILER = "software/lending/dependency/mailer";
for (const [file, shotName] of [["a-stacked-planes", "a"], ["b-pull-apart", "b"], ["c-aligned-bands", "c"]]) {
  log("\n== " + file); errs = [];
  await send("Page.navigate", { url: "file://" + path.resolve(here, `../${file}.html`) }); await sleep(900);
  await shot(`${shotName}1-default`);
  const ov = await overlaps(); ok(ov.length === 0, "no card boxes overlap at the default view" + (ov.length ? ": " + ov.join(" ") : ""));
  let [x, y] = await center(ASK); await click(x, y);
  ok((await hl()) === "borrow-cli,borrow-page,leave-button,lend", "click step Ask highlights its 4 carriers (got " + (await hl()) + ")");
  await shot(`${shotName}2-select-ask`);
  [x, y] = await center(CLOSE); await click(x, y);
  ok(/not covered/.test(await info()) && (await hl()) === "", "click step Close says not covered");
  await shot(`${shotName}3-select-uncovered`);
  [x, y] = await center(SEND); await click(x, y);
  ok((await hl()) === "send-reminder", "click step Send highlights send-reminder (got " + (await hl()) + ")");
  [x, y] = await center(PAGE); await click(x, y);
  ok((await hl()).includes("ask"), "click software Borrow page highlights the step it serves (got " + (await hl()) + ")");
  await shot(`${shotName}4-select-software`);
  [x, y] = await center(MAILER); await click(x, y);
  ok((await hl()) === "mail-relay", "click Mailer highlights Mail relay (got " + (await hl()) + ")");
  await click(30, 700); ok((await hl()) === "" && (await ev(`document.querySelectorAll('.card.sel').length`)) === 0, "click on the background clears the selection");
  if (shotName === "a") {
    const t0 = await ev(`document.getElementById('scene').style.transform`);
    await mouse("mouseMoved", 60, 400); await mouse("mousePressed", 60, 400); for (let i = 1; i <= 10; i++) await mouse("mouseMoved", 60 + i * 40, 400 + i * 10); await mouse("mouseReleased", 460, 500); await sleep(100);
    const t1 = await ev(`document.getElementById('scene').style.transform`); ok(t0 !== t1, "dragging the background orbits the scene"); await shot("a5-orbited");
    await mouse("mouseMoved", 60, 400); await mouse("mousePressed", 60, 400); await mouse("mouseMoved", 1500, 900); await mouse("mouseReleased", 1500, 900);
    ok(/rotateX\(42deg\)/.test(await ev(`document.getElementById('scene').style.transform`)) && /rotateZ\(8deg\)/.test(await ev(`document.getElementById('scene').style.transform`)), "orbit is limited (rotateX 42, rotateZ 8 at the stops)");
    await click(...(await ev(`(()=>{const r=document.getElementById('rs').getBoundingClientRect();return [r.x+5,r.y+5]})()`)));
    await click(...(await ev(`(()=>{const r=document.getElementById('fl').getBoundingClientRect();return [r.x+5,r.y+5]})()`))); await sleep(1100);
    await shot("a6-flat"); const o2 = await overlaps(); ok(o2.length === 0, "flat 2D top view: no overlaps" + (o2.length ? ": " + o2.join(" ") : ""));
    [x, y] = await center(ASK); await click(x, y); ok((await hl()) === "borrow-cli,borrow-page,leave-button,lend", "flat view: select still works"); await shot("a7-flat-select");
  }
  if (shotName === "b") {
    await key("p"); await sleep(1400); await shot("b5-pulled");
    const o1 = await overlaps(); ok(o1.length === 0, "pulled apart (max): no overlaps" + (o1.length ? ": " + o1.join(" ") : ""));
    [x, y] = await center(ASK); await click(x, y); ok((await hl()) === "borrow-cli,borrow-page,leave-button,lend", "pulled apart: select Ask"); await shot("b6-pulled-select-ask");
    await click(30, 960); await key("p"); await sleep(1400);
    const mid = []; for (const v of [0.25, 0.5, 0.75]) { await ev(`setPull(${v})`); const o = await overlaps(); mid.push(v + ":" + o.length); if (v === 0.5) await shot("b4-half"); }
    log("  info mid-animation card-box overlaps (pull:count) " + mid.join(" "));
    await ev(`setPull(0)`); ok((await overlaps()).length === 0, "pull 0 again: no overlaps");
  }
  ok(errs.length === 0, "no console errors" + (errs.length ? ": " + errs.join(" | ") : ""));
}
proc.kill(); log(fails.length ? `\n${fails.length} failures` : "\nall ok"); process.exit(fails.length ? 1 : 0);
