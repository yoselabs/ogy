// Scale measurement of the area board (bead ogy-uvd.14): boot, route and first paint per area and data set, per-zoom frame cost.
// usage: QA_TMP=/var/tmp CHROME=<chromium> node docs/design/board/qa/scale-measure.ts <tool|real|synthetic> <area> [area...] [--shots DIR]
// It starts lab30-adapter.ts --serve for the data set, opens each area in a fresh page, and prints one JSON line per area.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { launch, sleep } from '../labs/lab30/qa/lib/cdp.mjs';

const args = process.argv.slice(2);
const shotAt = args.indexOf('--shots');
const shots = shotAt >= 0 ? args.splice(shotAt, 2)[1] : null;
const [data, ...areas] = args;
if (shots) fs.mkdirSync(shots, { recursive: true });

const adapter = path.join(import.meta.dirname, 'lab30-adapter.ts');
const server = spawn('node', [adapter, `--data=${data}`, '--serve'], { stdio: ['ignore', 'pipe', 'inherit'] });
const base = await new Promise((resolve) => server.stdout.once('data', (chunk) => resolve(String(chunk).trim().replace(/#.*$/, ''))));

const page = await launch({ w: 1440, h: 1000 });
const rows = [];
for (const area of areas) {
  const t0 = Date.now();
  await page.goto('about:blank');
  await page.goto(`${base}#/board/${area}`);
  let ready = null;
  while (Date.now() - t0 < 400000) {
    ready = await page.ev(`window.__board && window.__board.ready ? 'api' : 'no'`).catch(() => 'no');
    if (ready === 'api') break;
    await sleep(100);
  }
  const apiAt = Date.now() - t0;
  const readyAt = await page.ev('window.__board.ready.then(() => Math.round(performance.now()))').catch(() => -1);
  const fp = await page.ev(`JSON.stringify(performance.getEntriesByType('paint').map(p => [p.name, Math.round(p.startTime)]))`);
  const cards = await page.ev(`window.__board.nodes().filter((n) => n.kind !== 'area').length`);
  const bootMs = await page.ev(`Number(document.querySelector('#stage').getAttribute('data-boot-ms'))`);
  const routeMs = await page.ev(`Number(document.querySelector('#stage').getAttribute('data-route-ms'))`);
  const failed = await page.ev(`window.__board.counters ? JSON.stringify(window.__board.counters) : ''`);
  const stats = await page.ev(`(() => { const s = window.__board.stats ? window.__board.stats() : null; return s ? JSON.stringify({ routes: s.routes, edges: s.edges, fallbacks: s.fallbacks, failed: s.failed.length }) : ''; })()`);
  const row: Record<string, any> = { data, area, bootMs, routeMs, warmMs: readyAt, counters: failed, stats, paints: fp, cards, errors: page.errors.slice(0, 3) };
  const frames = await page.ev(`(async () => {
    const out = {};
    const root = document.querySelector('svg') || document.body;
    const rect = root.getBoundingClientRect();
    const cx = rect.left + rect.width / 2, cy = rect.top + rect.height / 2;
    return JSON.stringify({ cx, cy });
  })()`);
  row.centre = JSON.parse(frames);
  // per-zoom frame cost: a wheel step, then the time until two animation frames have passed
  const costs: Record<string, number[]> = {};
  for (const [name, dy] of [['out', 240], ['in', -240]] as [string, number][]) {
    const times: number[] = [];
    for (let i = 0; i < 6; i++) {
      const t = Date.now();
      await page.wheel(row.centre.cx, row.centre.cy, dy);
      await page.ev('new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))');
      times.push(Date.now() - t);
    }
    costs[name] = times;
  }
  row.frameMs = costs;
  if (shots) {
    for (const zoom of (process.env.ZOOMS ? process.env.ZOOMS.split(',').map(Number) : [0.12, 0.25, 0.5, 1])) {
      // centred on the first workflow card (else the first card), at the given zoom
      await page.ev(`(() => { const n = window.__board.nodes().find((x) => x.kind === 'workflow') || window.__board.nodes().find((x) => x.kind !== 'area'); const c = [n.rect.x + n.rect.w / 2, n.rect.y + n.rect.h / 2]; window.__board.setCamera({ scale: ${zoom}, tx: innerWidth / 2 - c[0] * ${zoom}, ty: innerHeight / 2 - c[1] * ${zoom} }); })()`).catch(() => {});
      await sleep(600);
      const png = await page.send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(path.join(shots, `${data}-${area}-${Math.round(zoom * 100)}.png`), Buffer.from(png.data, 'base64'));
    }
  }
  console.log(JSON.stringify(row));
  rows.push(row);
}
await page.close();
server.kill();
