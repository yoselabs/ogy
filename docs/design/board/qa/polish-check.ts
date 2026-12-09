// Layout check of the owner pages (/review, /waiting, /decision/<address>) and the area badge, in real Chromium on a COPY of
// tests/fixtures/tool-library (two more questions added through the server's MCP `put`): light and dark (prefers-color-scheme), desktop 1440x800 and
// phone 390x844. Per page: no horizontal scroll, every control at least 40px high on the phone, the question, options and Record button
// inside the 1440x800 viewport on the review card (details collapsed), text contrast of at least 4.5:1. Screenshots land in SHOTS/polish.
// usage (repository root, after `just ui::build`): CHROMIUM=<path> node docs/design/board/qa/polish-check.ts
import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { put, seedRelated } from './seed.ts';
import { startBoard, stopBoard } from './serve.ts';

const browser = process.env.CHROMIUM || '/nix/store/hm4rnivlsid3bqi1zdzlvfbkdvgv9v13-chromium-unwrapped-156.0.8078.47/libexec/chromium/chromium';
const shots = process.env.SHOTS || 'docs/design/board/shots/react';
const work = fs.mkdtempSync(path.join(process.env.TMPDIR || '/var/tmp', 'review-check-'));
const repo = path.join(work, 'repo');
fs.mkdirSync(shots, { recursive: true });
fs.cpSync('tests/fixtures/tool-library', repo, { recursive: true });
const run = (cmd: string, args: string[], cwd = repo) => {
  const done = spawnSync(cmd, args, { cwd, env: { ...process.env, TMPDIR: '/var/tmp' }, encoding: 'utf8' });
  if (done.status !== 0) throw Error(`${cmd} ${args.join(' ')}: ${done.stdout}${done.stderr}`);
  return done.stdout;
};
fs.writeFileSync(path.join(repo, 'ogy.yml'), 'land: main\n');
run('git', ['init', '-q', '-b', 'main']);
run('git', ['add', '-A']);
run('git', ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'fixture']);
const { server, url } = await startBoard(repo);
await put(url, [
  {
    address: 'product/lending/decision/loan-limit',
    question: 'How many tools may one member hold at once?',
    context: 'Lending review, 2026-11-28 (L1). Members with a workshop ask for more than three tools at a time; the borrow page refuses the fourth today.',
    options: {
      three: { label: 'Three tools', sets: { 'product/lending/quantity/max-loans': { is: 3 } } },
      five: { label: 'Five tools', sets: { 'product/lending/quantity/max-loans': { is: 5 } } },
    },
    proposal: { chose: 'three', why: 'The stock can bear three today.' },
  },
  {
    address: 'product/lending/decision/late-return',
    question: 'How often do reminders for a late tool go out?',
    context: 'Tools come back late about once in ten loans and the next member waits for them.',
    options: {
      nothing: { label: "Every day", sets: { "product/lending/quantity/remind-every": { is: 1 } } },
      small: { label: 'Every two days', sets: { 'product/lending/quantity/remind-every': { is: 2 } } },
      block: { label: 'Every three days', sets: { 'product/lending/quantity/remind-every': { is: 3 } } },
    },
    proposal: { chose: 'nothing', why: 'Daily reminders keep tools moving; nobody has complained.' },
  },
]);
await seedRelated(url);

const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));
const port = 9400 + Math.floor(Math.random() * 400);
const proc = spawn(browser, ['--headless=new', '--no-sandbox', '--disable-gpu', `--remote-debugging-port=${port}`,
  `--user-data-dir=${work}/prof`, '--window-size=1440,900', 'about:blank'], { stdio: 'ignore' });
let page = null;
for (let i = 0; i < 50 && !page; i++) {
  try { page = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find((item: any) => item.type === 'page'); } catch { /* not up yet */ }
  if (!page) await sleep(200);
}
if (!page) { console.error(`review-check: Chromium could not start (${browser}); set CHROMIUM=<path>. Nothing was checked.`); process.exit(2); }
const ws = new WebSocket(page.webSocketDebuggerUrl);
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
const settle = async (expression: string, tries = 60) => { for (let i = 0; i < tries; i++) { if (await evaluate(expression)) return true; await sleep(200); } return false; };
const shot = async (name: string) => fs.writeFileSync(`${shots}/${name}.png`, Buffer.from((await send('Page.captureScreenshot', { format: 'png' })).data, 'base64'));
const click = async (selector: string) => {
  const at = await evaluate(`(() => { const e = document.querySelector(${JSON.stringify(selector)}); e?.scrollIntoView?.({ block: 'center' }); const r = e?.getBoundingClientRect(); return r && r.width > 2 ? { x: r.x + r.width / 2, y: r.y + r.height / 2 } : null; })()`);
  if (!at) return false;
  for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', { type, ...at, button: 'left', buttons: type === 'mousePressed' ? 1 : 0, clickCount: 1 });
  return true;
};
// a real key press: a character key carries its text, a command key does not
const press = async (name: string, code: string, vk: number, text?: string) => {
  await send('Input.dispatchKeyEvent', { type: text ? 'keyDown' : 'rawKeyDown', key: name, code, windowsVirtualKeyCode: vk, ...(text ? { text } : {}) });
  await send('Input.dispatchKeyEvent', { type: 'keyUp', key: name, code, windowsVirtualKeyCode: vk });
  await sleep(150);
};
const KEY = {
  right: () => press('ArrowRight', 'ArrowRight', 39), left: () => press('ArrowLeft', 'ArrowLeft', 37),
  enter: () => press('Enter', 'Enter', 13, '\r'), esc: () => press('Escape', 'Escape', 27),
  help: () => press('?', 'Slash', 191, '?'), u: () => press('u', 'KeyU', 85, 'u'), digit: (n: number) => press(String(n), `Digit${n}`, 48 + n, String(n)),
  y: () => press('y', 'KeyY', 89, 'y'), d: () => press('d', 'KeyD', 68, 'd'), a: () => press('a', 'KeyA', 65, 'a'),
};
const text = (selector: string) => evaluate(`document.querySelector(${JSON.stringify(selector)})?.textContent ?? null`);
const progress = () => text('[data-part=progress]');
const yamlOf = (name: string) => fs.readFileSync(path.join(repo, `docs/kb/product/lending/decision/${name}.yml`), 'utf8');

let failed = false;
const check = (name: string, ok: boolean, detail?: unknown) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`); failed ||= !ok; };
fs.mkdirSync(`${shots}/polish`, { recursive: true });
// contrast of every visible text node against its composited background; controls shorter than 40px; page overflow
const MEASURE = `(() => {
  const parse = c => { const m = c.match(/[\\d.]+/g)?.map(Number); return m ? { r: m[0], g: m[1], b: m[2], a: m[3] ?? 1 } : null; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const bgOf = el => { const stack = []; for (let e = el; e; e = e.parentElement) { const c = parse(getComputedStyle(e).backgroundColor); if (c && c.a > 0) { stack.push(c); if (c.a >= 1) break; } } let base = stack.pop() ?? { r: 255, g: 255, b: 255, a: 1 }; while (stack.length) { const c = stack.pop(); base = { r: c.r * c.a + base.r * (1 - c.a), g: c.g * c.a + base.g * (1 - c.a), b: c.b * c.a + base.b * (1 - c.a), a: 1 }; } return base; };
  const low = []; const seen = new Set();
  for (const el of document.querySelectorAll('body *')) {
    if (![...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1) continue;
    const s = getComputedStyle(el); if (s.visibility === 'hidden' || +s.opacity === 0) continue;
    const fg = parse(s.color), bg = bgOf(el); if (!fg) continue;
    const mix = { r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a), b: fg.b * fg.a + bg.b * (1 - fg.a) };
    const [a, b] = [lum(mix), lum(bg)]; const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const key = el.tagName + s.color + s.backgroundColor;
    if (ratio < 4.5 && !seen.has(key) && !el.closest('button:disabled')) { seen.add(key); low.push(el.tagName.toLowerCase() + ':' + el.textContent.trim().slice(0, 30) + ' ' + ratio.toFixed(2)); }
  }
  const small = [...document.querySelectorAll('button:not([role=radio]), a[href], textarea, summary, label[for^=review-option]')].filter(e => {
    const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) return false;
    if (e.matches('a:not([data-area-badge])') && getComputedStyle(e).display === 'inline') return false; // a link inside a line of text
    return r.height < 39.5;
  }).map(e => e.tagName.toLowerCase() + ':' + (e.textContent.trim().slice(0, 24) || e.id) + ' ' + Math.round(e.getBoundingClientRect().height));
  return { overflow: document.documentElement.scrollWidth - innerWidth, low, small };
})()`;
const emulate = async (width: number, height: number, mobile: boolean, scheme: 'light' | 'dark') => {
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: mobile ? 2 : 1, mobile });
  await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: scheme }] });
};
try {
  await send('Page.enable'); await send('Runtime.enable'); await send('Log.enable');
  await send('Page.navigate', { url: new URL('/waiting', url).href });
  await settle("!!document.querySelector('[data-decision]')");
  const address = await evaluate("document.querySelector('[data-decision]').dataset.decision");
  const pages = [['review', 'review', '[data-part=review-card]'], ['waiting', 'waiting', '[data-decision]'], ['decision', `decision/${address}`, '[data-decision]']] as const;
  for (const [device, width, height, mobile] of [['desktop', 1440, 800, false], ['phone', 390, 844, true]] as const) {
    for (const scheme of ['light', 'dark'] as const) {
      await emulate(width, height, mobile, scheme);
      for (const [name, hash, ready] of pages) {
        const label = `${name} ${device} ${scheme}`;
        await send('Page.navigate', { url: new URL('/' + hash, url).href });
        await evaluate('location.reload()');
        await settle(`!!document.querySelector(${JSON.stringify(ready)})`); await sleep(500);
        check(`${label}: the scheme is applied`, await evaluate("matchMedia('(prefers-color-scheme: dark)').matches") === (scheme === 'dark'));
        if (name === 'review') {
          // the deck's cards are in address order: step to loan-limit, which has an answered and an open sibling
          for (let i = 0; i < 6 && !String(await evaluate("document.querySelector('[data-part=review-card]').dataset.decision")).endsWith('/loan-limit'); i++) await KEY.right();
          await sleep(200);
          const items = await evaluate("document.querySelectorAll('[data-part=similar-item]').length");
          check(`${label}: the similar strip shows its two items`, items === 2, items);
          const placed = await evaluate(`(() => { const s = document.querySelector('[data-part=similar]').getBoundingClientRect(), c = document.querySelector('[data-part=review-card]').getBoundingClientRect(); return ${mobile} ? s.top >= c.bottom - 1 : s.left >= c.right - 1; })()`);
          check(`${label}: the strip ${mobile ? 'stacks below' : 'sits beside'} the card`, placed === true);
        }
        const found = await evaluate(MEASURE);
        check(`${label}: no horizontal scroll`, found.overflow <= 0, found.overflow);
        check(`${label}: text contrast at least 4.5:1`, found.low.length === 0, found.low.join(' | '));
        if (mobile) check(`${label}: controls at least 40px high`, found.small.length === 0, found.small.join(' | '));
        if (name === 'review' && !mobile) {
          const bottom = await evaluate("Math.round(document.querySelector('[data-part=record]').getBoundingClientRect().bottom)");
          check(`${label}: the Record button is inside the 800px viewport`, bottom <= 800, bottom);
        }
        await shot(`polish/${name}-${device}-${scheme}`);
        if (name === 'review') {
          await KEY.d();
          const open = await evaluate("document.querySelectorAll('[data-part=details]').length");
          check(`${label}: D opens every option's details`, open >= 2, open);
          const wide = await evaluate('document.documentElement.scrollWidth - innerWidth');
          check(`${label}: still no horizontal scroll with details open`, wide <= 0, wide);
          await shot(`polish/${name}-${device}-${scheme}-details`);
          await KEY.d();
          check(`${label}: D again closes them`, await evaluate("document.querySelectorAll('[data-part=details]').length") === 0);
        }
      }
    }
  }
  check('the page threw no error and logged none', problems.length === 0, problems.join(' ;; '));
} finally {
  ws.close(); proc.kill(); await stopBoard(server);
}
console.log(`copy kept at ${repo}`);
process.exit(failed ? 1 : 0);
