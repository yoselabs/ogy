// Shots of one area board at several zoom levels, for the owner's board feedback of 2026-11-28.
// usage: CHROMIUM=<path> OUT=<dir> node docs/design/board/qa/zoom-shots.ts <area> [fit,0.3,0.6,1] [repo]
// KIND=workflow puts the first card of that kind at the corner. A scale puts the first card's corner at the top left; `fit` is the board's own fit camera. Prints the page's errors.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import { startBoard, stopBoard } from './serve.ts';

const out = process.env.OUT || 'docs/design/board/shots/react';
const browser = process.env.CHROMIUM || '/nix/store/hm4rnivlsid3bqi1zdzlvfbkdvgv9v13-chromium-unwrapped-156.0.8078.47/libexec/chromium/chromium';
const [area = 'product/capture', scales = 'fit,0.3,0.6,1', repo = '.'] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const sleep = (ms: number) => new Promise(r => setTimeout(r, ms));
const port = 9400 + Math.floor(Math.random() * 400);
const proc = spawn(browser, ['--headless=new', '--no-sandbox', '--disable-gpu', `--remote-debugging-port=${port}`, `--user-data-dir=/var/tmp/zs${port}`, 'about:blank'], { stdio: 'ignore' });
let page;
for (let i = 0; i < 50 && !page; i++) { await sleep(200); try { page = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find((p: any) => p.type === 'page'); } catch { /* not up */ } }
const ws = new WebSocket(page.webSocketDebuggerUrl); await new Promise(r => { ws.onopen = r; });
let seq = 0; const pending = new Map<number, (value: any) => void>(); const errors: string[] = [];
ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && pending.has(d.id)) { pending.get(d.id)?.(d.result || d); pending.delete(d.id); } else if (d.method === 'Runtime.exceptionThrown') errors.push(d.params.exceptionDetails.text); };
const send = (method: string, params: Record<string, unknown> = {}) => new Promise<any>(r => { pending.set(++seq, r); ws.send(JSON.stringify({ id: seq, method, params })); });
const ev = async (e: string): Promise<any> => { const r = await send('Runtime.evaluate', { expression: e, returnByValue: true, awaitPromise: true }); if (r.exceptionDetails) console.log('eval error', JSON.stringify(r.exceptionDetails.exception?.description)); return r.result?.value; };
const [cx = 0, cy = 0, cw = 0, ch = 0] = (process.env.CLIP ?? '').split(',').map(Number);
const clip = process.env.CLIP ? { clip: { x: cx, y: cy, width: cw, height: ch, scale: 6 } } : {};
const { server, url } = await startBoard(repo);
try {
  await send('Page.enable'); await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 1000, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url: `${url.replace(/\/$/, '')}/#/board/${area}` }); for (let i = 0; i < 60 && !(await ev('!!window.__board && window.__board.nodes().length > 0')); i++) await sleep(250); await sleep(500);
  const tag = area.replace(/\//g, '-');
  for (const s of scales.split(',')) {
    if (s === 'fit') await ev('window.__board.setCamera(window.__board.fit())');
    else await ev(`(()=>{const n=window.__board.nodes().filter(x=>x.kind!=='area'); const k=${s}; const r=(n.find(x=>x.kind===${JSON.stringify(process.env.KIND||'')})||n[0]).rect; window.__board.setCamera({scale:k,tx:60-r.x*k,ty:60-r.y*k});})()`);
    await sleep(1200);
    fs.writeFileSync(`${out}/zoom-${tag}-${s}.png`, Buffer.from((await send('Page.captureScreenshot', { format: 'png', ...clip })).data, 'base64'));
  }
  if (process.env.DOM) console.log(await ev(process.env.DOM)); console.log('errors', errors);
} finally { ws.close(); proc.kill(); await stopBoard(server); }
