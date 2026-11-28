// End-to-end check of the waiting list and the answer form (ui/src/features/waiting, features/answer) in real Chromium:
// serves a COPY of tests/fixtures/tool-library (with a second, two-option question added through `ogy put`), opens
// #/waiting, reads the cards, answers one decision with real mouse and key input, and reads the recorded answer back out of
// the copy's YAML. Screenshots land in SHOTS (default docs/design/board/shots/react).
// usage (from the repository root, after `just ui-build`): CHROMIUM=<path> node docs/design/board/qa/waiting-check.ts
import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { startBoard, stopBoard } from './serve.ts';

const browser = process.env.CHROMIUM || '/nix/store/hm4rnivlsid3bqi1zdzlvfbkdvgv9v13-chromium-unwrapped-156.0.8078.47/libexec/chromium/chromium';
const shots = process.env.SHOTS || 'docs/design/board/shots/react';
const work = fs.mkdtempSync(path.join(process.env.TMPDIR || '/var/tmp', 'waiting-check-'));
const repo = path.join(work, 'repo');
fs.mkdirSync(shots, { recursive: true });
fs.cpSync('tests/fixtures/tool-library', repo, { recursive: true });
const run = (cmd: string, args: string[], cwd = repo) => {
  const done = spawnSync(cmd, args, { cwd, env: { ...process.env, TMPDIR: '/var/tmp' }, encoding: 'utf8' });
  if (done.status !== 0) throw Error(`${cmd} ${args.join(' ')}: ${done.stdout}${done.stderr}`);
  return done.stdout;
};
const root = process.cwd();
const ogy = (...args: string[]) => run('uv', ['--project', root, 'run', '--frozen', 'python', '-I', '-m', 'ogy', '--repo', repo, ...args]);
fs.writeFileSync(path.join(repo, 'ogy.yml'), 'land: main\n');
run('git', ['init', '-q', '-b', 'main']);
run('git', ['add', '-A']);
run('git', ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'fixture']);
ogy('put', JSON.stringify([{
  address: 'product/lending/decision/loan-limit',
  question: 'How many tools may one member hold at once?',
  context: 'Members with a workshop ask for more than three tools at a time; the borrow page refuses the fourth today.',
  options: {
    three: { label: 'Three tools', sets: { 'product/lending/quantity/max-loans': { is: 3 } } },
    five: { label: 'Five tools', sets: { 'product/lending/quantity/max-loans': { is: 5 } } },
  },
  proposal: { chose: 'three', why: 'The stock can bear three today.' },
}]));

const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));
const port = 9400 + Math.floor(Math.random() * 400);
const proc = spawn(browser, ['--headless=new', '--no-sandbox', '--disable-gpu', `--remote-debugging-port=${port}`,
  `--user-data-dir=${work}/prof`, '--window-size=1100,900', 'about:blank'], { stdio: 'ignore' });
let page = null;
for (let i = 0; i < 50 && !page; i++) {
  try { page = (await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find((item: any) => item.type === 'page'); } catch { /* not up yet */ }
  if (!page) await sleep(200);
}
if (!page) { console.error(`waiting-check: Chromium could not start (${browser}); set CHROMIUM=<path>. Nothing was checked.`); process.exit(2); }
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
const key = async (name: string, code: string, vk: number) => { for (const type of ['keyDown', 'keyUp']) await send('Input.dispatchKeyEvent', { type, key: name, code, windowsVirtualKeyCode: vk }); };

const { server, url } = await startBoard(repo);
let failed = false;
const check = (name: string, ok: boolean, detail?: unknown) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`); failed ||= !ok; };
const decision = 'product/lending/decision/loan-limit';
try {
  await send('Page.enable'); await send('Runtime.enable'); await send('Log.enable');
  await send('Page.navigate', { url: new URL('/#/waiting', url).href });
  check('the waiting page is ready', await settle("document.querySelector('main')?.dataset.state === 'ready' && document.querySelector('main')?.dataset.waiting"), '');
  const waiting = Number(await evaluate("document.querySelector('main').dataset.waiting"));
  const served = await evaluate(`fetch('/api/standing').then(r => r.json()).then(s => s.totals.waiting)`);
  check('the list holds every waiting decision of /api/standing', waiting === served && waiting === 2, `${waiting} vs ${served}`);
  check('the header links to the list with the same count', await evaluate("document.querySelector('[data-part=waiting-link]')?.getAttribute('href')") === '#/waiting' && await evaluate("document.querySelector('[data-part=waiting-link]')?.textContent") === `Waiting (${waiting})`, await evaluate("document.querySelector('[data-part=waiting-link]')?.textContent"));
  const card = await evaluate(`(() => { const c = document.querySelector('[data-decision="${decision}"]'); return { options: [...c.querySelectorAll('[data-option]')].map(o => o.dataset.option), why: c.querySelector('[data-part=why]')?.textContent, proposal: c.querySelector('[data-part=proposal]')?.textContent, made: [...c.querySelectorAll('[data-made]')].map(m => m.textContent) }; })()`);
  check('the card shows EVERY option, why it comes up, the proposal and what each makes true', [...card.options].sort().join() === 'five,three' && card.why.includes('Why it comes up') && card.proposal.includes('stock can bear three') && card.made.some((text: string) => text.includes('is 5')), JSON.stringify(card));
  const hrefs = await evaluate(`[...document.querySelectorAll('main a')].map(a => a.getAttribute('href'))`);
  check('every address on the page is a real hash link', hrefs.length > 0 && hrefs.every((href: string) => href.startsWith('#/')), hrefs.length + ' links');
  await shot('waiting');
  await evaluate("document.documentElement.dataset.theme = 'dark'"); await sleep(200); await shot('waiting-dark');
  await evaluate("delete document.documentElement.dataset.theme");

  check('click the decision address: its own page opens', await click(`a[href="#/decision/${decision}"]`) && await settle(`location.hash === '#/decision/${decision}' && !!document.querySelector('[data-part=answer-form]')`), await evaluate('location.hash'));
  const state = await evaluate(`(() => ({ checked: [...document.querySelectorAll('[role=radio]')].filter(r => r.getAttribute('aria-checked') === 'true').length, disabled: document.querySelector('[data-part=answer-form] button[type=submit]').disabled, said: document.querySelector('#said').value }))()`);
  check('nothing is selected, the submit is disabled, the paraphrase is empty', state.checked === 0 && state.disabled && state.said === '', JSON.stringify(state));
  await shot('decision');
  check('a click on an option selects it', await click('#option-five') && await settle("document.querySelector('#option-five').getAttribute('aria-checked') === 'true'"), '');
  const picked = await evaluate(`({ disabled: document.querySelector('[data-part=answer-form] button[type=submit]').disabled, said: document.querySelector('#said').value })`);
  check('the submit is enabled and the paraphrase is the option label', !picked.disabled && picked.said === 'Five tools', JSON.stringify(picked));
  // edit the paraphrase with real keys: click into the field, select all, type
  await click('#said');
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'a', code: 'KeyA', windowsVirtualKeyCode: 65, modifiers: 2 });
  await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'a', code: 'KeyA', windowsVirtualKeyCode: 65, modifiers: 2 });
  await key('Delete', 'Delete', 46);
  await send('Input.insertText', { text: 'Five is right, but only until spring' });
  check('the paraphrase is editable', await evaluate("document.querySelector('#said').value") === 'Five is right, but only until spring', await evaluate("document.querySelector('#said').value"));
  await shot('decision-filled');
  check('click Record: the read-back shows what was recorded', await click('[data-part=answer-form] button[type=submit]') && await settle("!!document.querySelector('[data-part=read-back]')"), '');
  const back = await evaluate("document.querySelector('[data-part=read-back]')?.textContent");
  check('the read-back carries the paraphrase and the option', back.includes('Five is right, but only until spring') && back.includes('Recorded: Five tools'), back);
  await shot('decision-recorded');
  const header = await settle(`document.querySelector('[data-part=waiting-link]')?.textContent === 'Waiting (${waiting - 1})'`);
  check('the header count dropped by one without a reload', header, await evaluate("document.querySelector('[data-part=waiting-link]')?.textContent"));
  const yaml = fs.readFileSync(path.join(repo, 'docs/kb/product/lending/decision/loan-limit.yml'), 'utf8');
  check('the answer is in the copy\'s YAML with said and where ui:board/', yaml.includes('chose: five') && yaml.includes('Five is right, but only until spring') && /where: ui:board\/[0-9a-f]+/.test(yaml), yaml.split('\n').filter(line => /said|where|chose/.test(line)).join(' | '));
  check('the unanswered decision still waits and the answered one left the list', await evaluate(`fetch('/api/standing').then(r => r.json()).then(s => s.totals.waiting)`) === waiting - 1, '');
  await send('Page.navigate', { url: new URL('/#/waiting', url).href });
  await settle(`document.querySelector('main')?.dataset.waiting === '${waiting - 1}'`);
  check('the waiting list no longer shows the answered decision', await evaluate(`!document.querySelector('[data-decision="${decision}"]')`), '');
  await shot('waiting-after');
  check('the page threw no error and logged none', problems.length === 0, problems.join(' ;; '));
  check('a stale page is refused and writes nothing (409)', await (async () => {
    const before = fs.readFileSync(path.join(repo, 'docs/kb/product/lending/decision/reply-wait.yml'), 'utf8');
    const status = await evaluate(`fetch('/api/answer', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ decision: 'product/lending/decision/reply-wait', option: 'two-days', said: 'x', version: '${'0'.repeat(64)}' }) }).then(r => r.status)`);
    return status === 409 && fs.readFileSync(path.join(repo, 'docs/kb/product/lending/decision/reply-wait.yml'), 'utf8') === before;
  })(), '');
} finally {
  ws.close(); proc.kill(); await stopBoard(server);
}
console.log(`copy kept at ${repo}`);
process.exit(failed ? 1 : 0);
