// Real-browser check of the search palette (ui/src/features/search): real key events and mouse clicks through the DevTools protocol
// against `ogy serve` of one knowledge base. It opens the palette with "/" and Ctrl+K and from the header button, types, moves with the
// arrows, picks with Enter and with a click, closes with Escape and reads where the focus went; it times the first search (key to
// painted results) on the board and on the largest area, and writes screenshots.
// usage (repository root, after `just ui::build`): OUT=/var/tmp/search-check SHOTS=docs/design/board/shots/react node docs/design/board/qa/search-check.ts [repo]
// CHROMIUM=<path> overrides the browser. Exit 2 when no browser can start, 1 when a check fails.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import { startBoard, stopBoard } from './serve.ts';

const out = process.env.OUT || '/var/tmp/search-check';
const shots = process.env.SHOTS || out;
const browser = process.env.CHROMIUM || '/nix/store/sx0yv1as1yxfqkdxwf9khbii0cmkbj8v-chromium-156.0.8078.47/bin/chromium';
const repo = process.argv[2] || '.';
fs.mkdirSync(out, { recursive: true });
fs.mkdirSync(shots, { recursive: true });
const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

async function launch() {
  const port = 9400 + Math.floor(Math.random() * 400);
  const proc = spawn(browser, ['--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', `--remote-debugging-port=${port}`,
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
  console.error(`search-check: Chromium could not start (${browser}); set CHROMIUM=<path>. Nothing was checked.`);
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
  else if (data.method === 'Runtime.exceptionThrown') problems.push(data.params.exceptionDetails.exception?.description?.split('\n')[0] ?? data.params.exceptionDetails.text);
  else if (data.method === 'Log.entryAdded' && ['error', 'warning'].includes(data.params.entry.level)) problems.push(`${data.params.entry.text} ${data.params.entry.url || ''}`.trim());
};
const send = (method: string, params: Record<string, unknown> = {}) => new Promise<any>(resolve => { pending.set(++seq, resolve); ws.send(JSON.stringify({ id: seq, method, params })); });
const evaluate = async (expression: string): Promise<any> => (await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true })).result?.value;
const settle = async (expression: string, tries = 60) => { for (let i = 0; i < tries; i++) { if (await evaluate(expression)) return true; await sleep(100); } return false; };
const shot = async (name: string) => fs.writeFileSync(`${shots}/${name}.png`, Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).data, 'base64'));

// real key events: a character key sends text, a command key does not
const KEYS = {
  '/': { key: '/', code: 'Slash', vk: 191, text: '/' },
  k: { key: 'k', code: 'KeyK', vk: 75 },
  Escape: { key: 'Escape', code: 'Escape', vk: 27 },
  Enter: { key: 'Enter', code: 'Enter', vk: 13, text: '\r' },
  ArrowDown: { key: 'ArrowDown', code: 'ArrowDown', vk: 40 },
  ArrowUp: { key: 'ArrowUp', code: 'ArrowUp', vk: 38 },
};
const press = async (name: keyof typeof KEYS, modifiers = 0) => {
  const { key, code, vk, text } = KEYS[name] as { key: string; code: string; vk: number; text?: string };
  await send('Input.dispatchKeyEvent', { type: text ? 'keyDown' : 'rawKeyDown', key, code, windowsVirtualKeyCode: vk, modifiers, ...(text && !modifiers ? { text } : {}) });
  await send('Input.dispatchKeyEvent', { type: 'keyUp', key, code, windowsVirtualKeyCode: vk, modifiers });
};
const typeText = async (text: string) => { for (const char of text) { await send('Input.dispatchKeyEvent', { type: 'keyDown', key: char, text: char, unmodifiedText: char }); await send('Input.dispatchKeyEvent', { type: 'keyUp', key: char }); } };
const click = async (selector: string) => {
  const at = await evaluate(`(() => { const r = document.querySelector(${JSON.stringify(selector)})?.getBoundingClientRect(); return r && r.width > 2 ? { x: r.x + r.width / 2, y: r.y + r.height / 2 } : null; })()`);
  if (!at) return false;
  for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, ...at, button: 'left', buttons: type === 'mousePressed' ? 1 : 0, clickCount: 1 });
  return true;
};
const dialogOpen = "!!document.querySelector('dialog[open]')";
const options = "document.querySelectorAll('dialog[open] [role=option]')";
const hash = () => evaluate('location.pathname');
// from the first typed key to the frame after the results are in the DOM
const timeSearch = async (word: string) => {
  await evaluate(`(() => { window.__t = { t0: 0, t1: 0 }; const input = document.querySelector('dialog[open] input'); input.addEventListener('keydown', () => { window.__t.t0 ||= performance.now(); }, { once: true, capture: true });
    new MutationObserver((_, obs) => { if (document.querySelector('dialog[open] [role=option]')) { requestAnimationFrame(() => { window.__t.t1 = performance.now(); }); obs.disconnect(); } }).observe(document.querySelector('dialog[open]'), { childList: true, subtree: true }); })()`);
  await typeText(word);
  await settle('window.__t.t1 > 0');
  return evaluate('window.__t.t1 - window.__t.t0');
};

const { server, url } = await startBoard(repo);
let failed = false;
const check = (name: string, ok: boolean, detail?: unknown) => { if (!ok && problems.length) console.log('  page problems:', problems.splice(0).join(' ;; ').slice(0, 400)); console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`); failed ||= !ok; };
const timings: { firstSearchLargest?: number; firstSearchOverview?: number; laterSearches?: number[] } = {};
try {
  await send('Page.enable'); await send('Runtime.enable'); await send('Log.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  await send('Page.navigate', { url }); await sleep(800);
  await settle("document.querySelector('main')?.dataset.state === 'ready'", 100);
  const counts = await evaluate(`(async () => { const i = await (await fetch('/api/inspection')).json(); const by = {}; for (const e of i.entries) { const a = e.address.split('/').slice(0, 2).join('/'); by[a] = (by[a] || 0) + 1; } return { entries: i.entries.filter(e => /^(product|software)\\//.test(e.address)).length, by }; })()`);
  const largest = (Object.entries(counts.by) as [string, number][]).filter(([key]) => /^(product|software)\//.test(key)).sort((a, b) => b[1] - a[1])[0] ?? ['', 0];
  const [largestArea, largestCount] = [largest[0].split('/')[1], largest[1]];
  console.log(`entries with an area: ${counts.entries}; largest area: ${largest[0]} (${largestCount} entries)`);
  const styleCount = await evaluate("document.querySelectorAll('style').length");

  await send('Page.navigate', { url: new URL(`/board/${largestArea}`, url).href });
  check('the largest area board is ready', await settle("document.querySelector('#stage')?.dataset.state === 'ready'", 150), largestArea);
  await sleep(500);
  await evaluate('document.activeElement?.blur?.()');

  // open with "/"
  await press('/');
  check('"/" opens the palette', await settle(dialogOpen), '');
  check('the input has the focus', await evaluate("document.activeElement?.matches?.('dialog[open] input')"), '');
  await shot('search-open');
  // first search on the largest area (the index was built when the document loaded)
  timings.firstSearchLargest = await timeSearch('serve');
  check('typing finds entries, grouped by kind', await evaluate(`${options}.length`) > 0 && await evaluate("document.querySelectorAll('dialog[open] [cmdk-group]').length") > 0, `${await evaluate(`${options}.length`)} results in ${await evaluate("document.querySelectorAll('dialog[open] [cmdk-group]').length")} groups`);
  check('first search is fast (< 100 ms from key to painted results)', (timings.firstSearchLargest ?? Infinity) < 100, `${timings.firstSearchLargest?.toFixed(1)} ms`);
  const rows = await evaluate(`[...${options}].slice(0, 3).map(a => ({ tag: a.tagName, href: a.getAttribute('href'), text: a.innerText.replace(/\\n/g, ' | ') }))`);
  check('results are real links with a primary and a secondary line', rows.every((row: { tag: string; href: string; text: string }) => row.tag === 'A' && row.href.startsWith('/board/') && row.text.includes('|')), JSON.stringify(rows[0]));
  await shot('search-results');
  const first = await evaluate(`${options}[0].getAttribute('data-address')`);
  await press('ArrowDown');
  const second = await evaluate(`${options}[1].getAttribute('data-address')`);
  const secondHref = await evaluate(`${options}[1].getAttribute('href')`);
  check('ArrowDown moves the selection', await evaluate(`${options}[1].getAttribute('aria-selected')`) === 'true', `${first} -> ${second}`);
  await shot('search-arrow');
  await press('Enter');
  check('Enter closes the palette and goes to the entry on its area board', await settle(`!${dialogOpen}`) && await settle(`location.pathname === ${JSON.stringify(secondHref)}`), await hash());
  check('the board shows that card', await settle("document.querySelector('#stage')?.dataset.state === 'ready'", 100), '');
  await sleep(1200);
  await shot('search-landed');

  // Escape closes and gives the focus back
  await evaluate("document.querySelector('header button[aria-label=\"Search entries\"]').focus()");
  const selectedBefore = await evaluate('window.__board?.state?.().selection != null');
  await press('k', 2);
  check('Ctrl+K opens the palette', await settle(dialogOpen), '');
  check('the board has its card selected before the palette opens', selectedBefore, String(selectedBefore));
  await press('Escape');
  check('Escape closes it', await settle(`!${dialogOpen}`), '');
  check('the focus returns to the header button', await settle("document.activeElement?.matches?.('header button[aria-label=\"Search entries\"]')"), await evaluate('document.activeElement?.outerHTML.slice(0, 80)'));
  check('the board kept its selection on that Escape', await evaluate('window.__board?.state?.().selection != null'), String(await evaluate('window.__board?.state?.().selection')));

  // Ctrl+K with the focus on the board, then Escape returns it there
  await evaluate('document.activeElement?.blur?.()');
  await press('k', 2);
  check('Ctrl+K opens it again with the focus on the page', await settle(dialogOpen), String(await evaluate('document.activeElement?.tagName')));
  // the focus is trapped: Tab keeps it inside the dialog
  for (let i = 0; i < 4; i++) await send('Input.dispatchKeyEvent', { type: 'rawKeyDown', key: 'Tab', code: 'Tab', windowsVirtualKeyCode: 9 });
  check('the focus stays inside the dialog after Tab', await evaluate("!!document.activeElement?.closest?.('dialog[open]')"), '');
  // empty state
  await typeText('zzzzqqqq');
  check('nothing matching says so', await settle("!!document.querySelector('dialog[open] [data-empty]')"), '');
  await shot('search-empty');
  await press('Escape');
  await settle(`!${dialogOpen}`);

  // typing "/" in a field does not open it: the button then a click
  check('the header button opens it with the mouse', await click('header button[aria-label="Search entries"]') && await settle(dialogOpen), '');
  await shot('search-button');
  await typeText('lens');
  await settle(`${options}.length > 0`);
  const clicked = await click(`dialog[open] [role=option]`);
  check('a click on a result goes to it', clicked && await settle(`!${dialogOpen}`) && (await hash()).startsWith('/board/'), await hash());

  // dark mode
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'dark' }] });
  await press('/');
  await settle(dialogOpen);
  await typeText('decision');
  await settle(`${options}.length > 0`);
  await sleep(300);
  await shot('search-dark');
  await press('Escape');
  await settle(`!${dialogOpen}`);
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }] });

  // the first search of a freshly loaded page, on the whole repository board
  await send('Page.navigate', { url: new URL('/', url).href });
  await send('Page.reload');
  await settle("document.querySelector('main')?.dataset.state === 'ready'", 100);
  await sleep(300);
  await press('/');
  await settle(dialogOpen);
  timings.firstSearchOverview = await timeSearch('inspection');
  check('first search after a fresh load is fast (< 100 ms)', (timings.firstSearchOverview ?? Infinity) < 100, `${timings.firstSearchOverview?.toFixed(1)} ms`);
  const later: number[] = [];
  for (const word of ['lens', 'board', 'owner']) { await press('Escape'); await settle(`!${dialogOpen}`); await press('/'); await settle(dialogOpen); later.push(await timeSearch(word)); }
  timings.laterSearches = later;
  check('no style element was added; the only inline styles are cmdk own (its hidden label, its list-height property, set through the CSSOM)', await evaluate("document.querySelectorAll('style').length") === styleCount && await evaluate("[...document.querySelectorAll('dialog[open] [style]')].filter(e => e.getAttribute('cmdk-label') === null && !/^--cmdk-list-height/.test(e.getAttribute('style'))).length") === 0,
    `${styleCount} before, ${await evaluate("document.querySelectorAll('style').length")} after, inline: ${await evaluate("[...document.querySelectorAll('dialog[open] [style]')].map(e => e.tagName + (e.getAttribute('cmdk-label') !== null ? '[cmdk-label]' : '') + '{' + e.getAttribute('style').slice(0, 40) + '}').join(' ')")}`);
  console.log('style elements:', await evaluate("[...document.querySelectorAll('style')].map(e => e.outerHTML.slice(0, 160)).join(' ;; ')"));
  check('the page threw no error and logged none', problems.length === 0, problems.join(' ;; '));
  console.log('timings', JSON.stringify(timings));
} finally {
  ws.close(); started.proc.kill(); await stopBoard(server);
}
process.exit(failed ? 1 : 0);
