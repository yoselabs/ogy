// Smoke check of the TypeScript front end (ui/) at /: loads the page at the plain URL in real Chromium,
// reads the rendered counts and compares them with what /api/inspection and /api/standing say in the same session.
// usage (from the repository root, after `just ui::build`): OUT=/var/tmp/app-check node docs/design/board/qa/app-check.ts [repo]
// CHROMIUM=<path> overrides the browser (default: the same nix Chromium as cdp.ts). Exit 2 when no browser can start.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import { startBoard, stopBoard } from './serve.ts';

const out = process.env.OUT || '/var/tmp/app-check';
const browser = process.env.CHROMIUM || '/nix/store/sx0yv1as1yxfqkdxwf9khbii0cmkbj8v-chromium-156.0.8078.47/bin/chromium';
const repo = process.argv[2] || '.';
fs.mkdirSync(out, { recursive: true });
const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

async function launch() {
  const port = 9400 + Math.floor(Math.random() * 400);
  const proc = spawn(browser, ['--headless=new', '--no-sandbox', '--disable-gpu', `--remote-debugging-port=${port}`,
    `--user-data-dir=${out}/prof${port}`, 'about:blank'], { stdio: 'ignore' });
  const failed = new Promise(resolve => proc.on('error', resolve).on('exit', resolve));
  for (let i = 0; i < 50; i++) {
    try {
      const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
      const page = pages.find((item: any) => item.type === 'page');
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
const pending = new Map<number, (value: any) => void>();
const problems: string[] = [];
ws.onmessage = message => {
  const data = JSON.parse(message.data);
  if (data.id && pending.has(data.id)) { pending.get(data.id)?.(data.result || data); pending.delete(data.id); }
  else if (data.method === 'Runtime.exceptionThrown') problems.push(data.params.exceptionDetails.text);
  else if (data.method === 'Log.entryAdded' && data.params.entry.level === 'error') problems.push(`${data.params.entry.text} ${data.params.entry.url || ''}`.trim());
};
const send = (method: string, params: Record<string, unknown> = {}) => new Promise<any>(resolve => { pending.set(++seq, resolve); ws.send(JSON.stringify({ id: seq, method, params })); });
const evaluate = async (expression: string): Promise<any> => (await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result?.value;

const { server, url } = await startBoard(repo);
let failed = false;
const check = (name: string, ok: boolean, detail?: unknown) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`); failed ||= !ok; };
try {
  await send('Page.enable'); await send('Runtime.enable'); await send('Log.enable');
  await send('Page.navigate', { url }); await sleep(1000);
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
  check('standing totals equal /api/standing', JSON.stringify(page.totals) === JSON.stringify(served.totals), `${JSON.stringify(page.totals)} vs ${JSON.stringify(served.totals)}`);
  // --- links, with real input (mouse events at the element's own coordinates; back is the browser's history entry) ---
  const hash = () => evaluate('location.pathname');
  const settle = async (expression: string, tries = 60) => { for (let i = 0; i < tries; i++) { if (await evaluate(expression)) return true; await sleep(200); } return false; };
  const click = async (selector: string) => {
    const at = await evaluate(`(() => { document.querySelector(${JSON.stringify(selector)})?.scrollIntoView?.({ block: 'center' }); const seen = [...document.querySelectorAll(${JSON.stringify(selector)})].map(e => e.getBoundingClientRect()).filter(r => r.width > 2 && r.x > 4 && r.y > 4 && r.x + r.width < innerWidth - 4 && r.y + r.height < innerHeight - 4); const r = seen[0]; return r ? { x: r.x + r.width / 2, y: r.y + r.height / 2 } : null; })()`);
    if (!at) return false;
    for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, ...at, button: 'left', buttons: type === 'mousePressed' ? 1 : 0, clickCount: 1 });
    return true;
  };
  const history = async (delta: number) => { const h = await send('Page.getNavigationHistory'); const entry = h.entries?.[h.currentIndex + delta]; if (entry) await send('Page.navigateToHistoryEntry', { entryId: entry.id }); };
  const links = await evaluate(`[...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'))`);
  check('every link on the overview is a clean path inside the app', links.length > 0 && links.every((href: string) => href.startsWith('/')), links.join(' '));
  check('no link points at the empty shared board', !links.some((href: string) => href.includes('/shared')), '');
  const overviewHash = await hash();
  check('click an overview area: its board opens', await click('a.area-link') && await settle("document.querySelector('#stage')?.dataset.state === 'ready'"), await hash());
  const areaHash = await hash();
  check('the area link put the board in the path', areaHash.startsWith('/board/'), areaHash);
  await evaluate(`(() => { const n = window.__board.nodes().find(x => x.kind !== 'area'); const k = 0.9; window.__board.setCamera({ scale: k, tx: 40 - n.rect.x * k, ty: 70 - n.rect.y * k }); })()`); await sleep(800);
  const names = await evaluate(`document.querySelectorAll('a.name-link').length`);
  check('card names are links', names > 0, String(names));
  const nameHref = await evaluate(`document.querySelector('a.name-link')?.getAttribute('href')`); // the first one may be off screen; the click takes the first visible one
  check('click a card name: the path names the card', await click('a.name-link text') && await settle(`location.pathname !== ${JSON.stringify(areaHash)}`), `${await hash()}`);
  const focused = await settle(`window.__board.state().selection != null`);
  check('the card is selected and its quick look is open', focused && await evaluate(`document.querySelector('#quicklook')?.matches(':popover-open')`), String(await evaluate('window.__board.state().selection')));
  const cardHash = await hash();
  await evaluate(`window.__board.select(window.D.edges.find(e => e.s !== window.__board.state().selection).s)`); await sleep(500); // a card that has links
  const qlHref = await evaluate(`document.querySelector('#quicklook a.ql-name')?.getAttribute('href')`);
  check('click a quick-look link: it goes to the other end', qlHref != null && await click('#quicklook a.ql-name') && await settle(`location.pathname === ${JSON.stringify(qlHref)}`), `${qlHref} -> ${await hash()}`);
  await history(-1);
  check('back returns to the card before the quick-look link', await settle(`location.pathname === ${JSON.stringify(cardHash)}`), await hash());
  await history(-1);
  await history(-1);
  check('back again returns to the overview', await settle(`location.pathname === ${JSON.stringify(overviewHash)}`), await hash());
  await send('Page.navigate', { url: new URL('/board/nowhere/product/nowhere/workflow/x', url).href });
  check('an unknown address says not found with a way home', await settle(`document.body.innerText.includes('not found:')`) && await evaluate(`!!document.querySelector('a.home-link')`), '');
  await send('Page.navigate', { url: new URL('/garbage/route', url).href });
  check('an unknown route says not found', await settle(`document.body.innerText.includes('not found: /garbage/route')`), '');
  await send('Page.navigate', { url: new URL('/#/waiting', url).href });
  check('an old #/waiting URL loads as /waiting', await settle(`location.pathname === '/waiting' && location.hash === '' && document.querySelector('main')?.dataset.state === 'ready'`), await hash());
  check('the page threw no error and logged none', problems.length === 0, problems.join(' ;; '));
  fs.writeFileSync(`${out}/app.png`, Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).data, 'base64'));
} finally {
  ws.close(); started.proc.kill(); await stopBoard(server);
}
process.exit(failed ? 1 : 0);
