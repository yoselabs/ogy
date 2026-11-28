// Smoke check of the TypeScript front end (ui/) at /app/: loads the page through the one-use exchange URL in real Chromium,
// reads the rendered counts and compares them with what /api/inspection and /api/standing say in the same session.
// usage (from the repository root, after `just ui-build`): OUT=/var/tmp/app-check node docs/design/board/qa/app-check.mjs [repo]
// CHROMIUM=<path> overrides the browser (default: the same nix Chromium as cdp.mjs). Exit 2 when no browser can start.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import { startBoard, stopBoard } from './serve.mjs';

const out = process.env.OUT || '/var/tmp/app-check';
const browser = process.env.CHROMIUM || '/nix/store/sx0yv1as1yxfqkdxwf9khbii0cmkbj8v-chromium-156.0.8078.47/bin/chromium';
const repo = process.argv[2] || '.';
fs.mkdirSync(out, { recursive: true });
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

async function launch() {
  const port = 9400 + Math.floor(Math.random() * 400);
  const proc = spawn(browser, ['--headless=new', '--no-sandbox', '--disable-gpu', `--remote-debugging-port=${port}`,
    `--user-data-dir=${out}/prof${port}`, 'about:blank'], { stdio: 'ignore' });
  const failed = new Promise(resolve => proc.on('error', resolve).on('exit', resolve));
  for (let i = 0; i < 50; i++) {
    try {
      const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      const page = pages.find(item => item.type === 'page');
      if (page) return { proc, url: page.webSocketDebuggerUrl };
    } catch { /* not up yet */ }
    if (await Promise.race([failed, sleep(200).then(() => null)])) break;
  }
  proc.kill();
  return null;
}

const started = await launch();
if (!started) {
  console.error(`app-check: Chromium could not start (${browser}); set CHROMIUM=<path>. Nothing was checked.`);
  process.exit(2);
}
const ws = new WebSocket(started.url);
await new Promise(resolve => { ws.onopen = resolve; });
let seq = 0;
const pending = new Map();
const problems = [];
ws.onmessage = message => {
  const data = JSON.parse(message.data);
  if (data.id && pending.has(data.id)) { pending.get(data.id)(data.result || data); pending.delete(data.id); }
  else if (data.method === 'Runtime.exceptionThrown') problems.push(data.params.exceptionDetails.text);
  else if (data.method === 'Log.entryAdded' && data.params.entry.level === 'error') problems.push(`${data.params.entry.text} ${data.params.entry.url || ''}`.trim());
};
const send = (method, params = {}) => new Promise(resolve => { pending.set(++seq, resolve); ws.send(JSON.stringify({ id: seq, method, params })); });
const evaluate = async expression => (await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result?.value;

const { server, url } = await startBoard(repo);
let failed = false;
const check = (name, ok, detail) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`); failed ||= !ok; };
try {
  await send('Page.enable'); await send('Runtime.enable'); await send('Log.enable');
  await send('Page.navigate', { url }); await sleep(1000); // the exchange URL sets the session cookie and redirects to /
  await send('Page.navigate', { url: new URL('/app/', url).href });
  let state = null;
  for (let i = 0; i < 50 && state !== 'ready'; i++) { await sleep(200); state = await evaluate("document.querySelector('main')?.dataset.state"); }
  check('page reaches the ready state', state === 'ready', state);
  const page = await evaluate(`(() => {
    const areas = [...document.querySelectorAll('[data-area]')];
    const kinds = areas.flatMap(a => [...a.querySelectorAll('[data-kind]')].map(k => Number(k.dataset.count)));
    const main = document.querySelector('main');
    return { nodes: Number(main.dataset.nodes), areas: areas.length, kindSum: kinds.reduce((a, b) => a + b, 0),
      areaSum: areas.reduce((a, e) => a + Number(e.dataset.total), 0),
      totals: Object.fromEntries([...document.querySelectorAll('[data-total-name]')].map(e => [e.dataset.totalName, Number(e.dataset.totalValue)])) };
  })()`);
  const served = await evaluate(`(async () => {
    const i = await (await fetch('/api/inspection')).json(); const s = await (await fetch('/api/standing')).json();
    return { nodes: i.entries.length + i.parts.length, totals: s.totals };
  })()`);
  check('rendered node count equals entries plus parts of /api/inspection', page.nodes === served.nodes, `${page.nodes} vs ${served.nodes}`);
  check('every kind row adds up to its area, every area to the total', page.kindSum === page.areaSum && page.areaSum === page.nodes, JSON.stringify(page));
  check('standing totals equal /api/standing', JSON.stringify(page.totals) === JSON.stringify(served.totals), JSON.stringify(page.totals));
  check('the page threw no error and logged none', problems.length === 0, problems.join(' ;; '));
  fs.writeFileSync(`${out}/app.png`, Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).data, 'base64'));
} finally {
  ws.close(); started.proc.kill(); await stopBoard(server);
}
process.exit(failed ? 1 : 0);
