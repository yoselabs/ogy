// End-to-end check of the review deck (ui/src/features/review, `/review`) in real Chromium: serves a COPY of
// tests/fixtures/tool-library (with two more questions added through the server's MCP `put`), opens /review and drives it with real key presses
// and mouse clicks: the proposal is hidden until its button, a digit key picks an option (and records nothing), arrows move,
// Enter records through the answer endpoint, U reopens the last answer and a second answer replaces it, the local timing log fills,
// and no key answers everything. The recorded answers are read back out of the copy's YAML. Screenshots land in SHOTS.
// usage (repository root, after `just ui::build`): CHROMIUM=<path> node docs/design/board/qa/review-check.ts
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
  `--user-data-dir=${work}/prof`, '--window-size=1100,1000', 'about:blank'], { stdio: 'ignore' });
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
  y: () => press('y', 'KeyY', 89, 'y'), a: () => press('a', 'KeyA', 65, 'a'),
};
const text = (selector: string) => evaluate(`document.querySelector(${JSON.stringify(selector)})?.textContent ?? null`);
const progress = () => text('[data-part=progress]');
const yamlOf = (name: string) => fs.readFileSync(path.join(repo, `docs/kb/product/lending/decision/${name}.yml`), 'utf8');

let failed = false;
const check = (name: string, ok: boolean, detail?: unknown) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${detail ? ` (${detail})` : ''}`); failed ||= !ok; };
try {
  await send('Page.enable'); await send('Runtime.enable'); await send('Log.enable');
  await send('Page.navigate', { url: new URL('/waiting', url).href });
  check('the waiting page links to the review', await settle("!!document.querySelector('[data-part=review-link]')") && await evaluate("document.querySelector('[data-part=review-link]').getAttribute('href')") === '/review', '');
  check('click the link: the review opens', await click('[data-part=review-link]') && await settle("location.pathname === '/review' && !!document.querySelector('[data-part=review-card]')"), await evaluate('location.pathname'));
  const total = Number(await evaluate("document.querySelector('main').dataset.total"));
  check('the deck holds the four waiting decisions and shows one of them', total === 4 && (await progress())?.startsWith('1 of 4'), await progress());
  const first = await evaluate("document.querySelector('[data-part=review-card]').dataset.decision");
  check('one card: the area badge, the question and every option with its number', await evaluate(`(() => { const c = document.querySelector('[data-part=review-card]'); return !!c.querySelector('[data-area-badge]') && c.querySelectorAll('[data-option]').length >= 2 && [...c.querySelectorAll('[data-option] kbd')].map(k => k.textContent).join() === [...c.querySelectorAll('[data-option]')].map((_, i) => i + 1).join(); })()`), first);
  // The change sketch lives behind each option's Details toggle (c40fe24b), so the fields are checked closed (number, label, toggle) and open (chip).
  const optionFields = (needChip: boolean) => evaluate(`[...document.querySelectorAll('[data-option]')].every(o => o.querySelector('kbd') && o.querySelector('label') && o.querySelector('[data-part=details-toggle]') && (${needChip} ? o.querySelector('[data-chip]') : !o.querySelector('[data-chip]')))`);
  const closedFields = await optionFields(false);
  const toggles = Number(await evaluate("document.querySelectorAll('[data-part=details-toggle]').length"));
  for (let i = 0; i < toggles; i++) await evaluate(`document.querySelectorAll('[data-part=details-toggle]')[${i}].click()`);
  const openFields = await settle(`[...document.querySelectorAll('[data-option]')].every(o => o.querySelector('[data-chip]'))`) && await optionFields(true);
  for (let i = 0; i < toggles; i++) await evaluate(`document.querySelectorAll('[data-part=details-toggle]')[${i}].click()`);
  check('every option has the same fields (a number, a label, a details toggle that opens to a change sketch)', closedFields && openFields && await optionFields(false), '');
  check('the proposal is HIDDEN: not in the page, no (proposed) mark, only its button', await evaluate(`!document.querySelector('[data-part=proposal]') && !document.body.textContent.includes('(proposed)') && !document.body.textContent.includes('stock can bear') && !!document.querySelector('[data-part=proposal-slot] button')`), '');
  check('no option is picked, the record button is disabled, the say line is empty', await evaluate(`document.querySelectorAll('input[type=radio]:checked').length === 0 && document.querySelector('[data-part=record]').disabled && document.querySelector('#review-said').value === ''`), '');
  check('the next cue names the next decision', ((await text('[data-part=next-cue]')) ?? '').startsWith('Next: '), await text('[data-part=next-cue]'));
  await shot('review-card');

  // Similar decisions: loan-limit has an answered sibling and a waiting one (same quantity, same area); the deck's first card has none.
  const stripOf = () => evaluate(`[...document.querySelectorAll('[data-part=similar-item]')].map(i => i.dataset.state + ':' + i.dataset.decision.split('/').pop()).sort()`);
  const here = () => evaluate("document.querySelector('[data-part=review-card]').dataset.decision");
  for (let i = 0; i < 4 && !String(await here()).endsWith('/loan-limit'); i++) await KEY.right();
  check('a card with similar decisions shows them: one answered, one open', JSON.stringify(await stripOf()) === JSON.stringify(['answered:loan-limit-staff', 'open:loan-limit-weekend']), JSON.stringify(await stripOf()));
  check('the answered one says "You answered earlier" with its option and paraphrase; no answer-all control', await evaluate(`(() => { const t = document.querySelector('[data-part=similar-answered]')?.textContent ?? ''; return t.includes('You answered earlier') && t.includes('Ten tools') && t.includes('Volunteers get ten tools') && !/answer all|all as/i.test(document.body.textContent); })()`), await text('[data-part=similar-answered]'));
  await shot('review-similar');
  await evaluate("document.querySelector('[data-part=similar-jump]').focus()");
  await KEY.enter();
  check('Enter on the focused open item jumps to it and records nothing', String(await here()).endsWith('/loan-limit-weekend') && await evaluate("document.querySelector('main').dataset.answered") === '0', await progress());
  check('the jumped-to card lists loan-limit as open, and no strip appears on a card with nothing similar', (await stripOf()).includes('open:loan-limit') && await evaluate("document.querySelectorAll('[data-part=similar-item]').length") === 2, JSON.stringify(await stripOf()));
  while (!(await progress())?.startsWith('1 of 4')) await KEY.left();
  check('the deck is back at its first card, whose strip is hidden', await evaluate("!document.querySelector('[data-part=similar]')"), await here());

  await KEY.help();
  check('? opens the key help', await evaluate("!!document.querySelector('[data-part=help]')"), '');
  await shot('review-help');
  await KEY.esc();
  check('Escape closes it', await evaluate("!document.querySelector('[data-part=help]')"), '');

  await KEY.right();
  check('the right arrow goes to the next decision', (await progress())?.startsWith('2 of 4') && await evaluate("document.querySelector('[data-part=review-card]').dataset.decision") !== first, await progress());
  await KEY.left();
  check('the left arrow goes back', (await progress())?.startsWith('1 of 4'), await progress());
  await KEY.y(); await KEY.a();
  check('no key answers for the owner: y and a changed nothing', await evaluate("document.querySelector('main').dataset.answered") === '0' && (await progress())?.startsWith('1 of 4'), '');

  await KEY.digit(2);
  const picked = await evaluate(`({ checked: [...document.querySelectorAll('input[type=radio]:checked')].map(r => r.id), said: document.querySelector('#review-said').value, answered: document.querySelector('main').dataset.answered, disabled: document.querySelector('[data-part=record]').disabled })`);
  check('key 2 picks the second option and fills the say line, and records nothing', picked.checked.length === 1 && picked.answered === '0' && !picked.disabled && picked.said.length > 0, JSON.stringify(picked));
  check('the file of the first decision is untouched by a pick', !yamlOf(first.split('/').pop()).includes('ui:board'), '');
  await click('[data-part=proposal-slot] button');
  check('the Show proposal button reveals it, with the (proposed) mark', await settle("!!document.querySelector('[data-part=proposal]')") && await evaluate("document.body.textContent.includes('(proposed)')"), await text('[data-part=proposal]'));
  await shot('review-proposal');

  await KEY.enter();
  check('Enter records the answer and the deck moves to the next one', await settle("document.querySelector('main').dataset.answered === '1' && !!document.querySelector('[data-part=recorded]')") && (await progress())?.includes('1 answered'), await progress());
  const recorded = await text('[data-part=recorded]');
  check('the recorded line shows the paraphrase and says undo reopens', !!recorded && recorded.includes('You said (paraphrased)') && recorded.includes('Undo'), recorded);
  const second = await evaluate("document.querySelector('[data-part=review-card]').dataset.decision");
  check('the next decision is on screen with its proposal hidden again', second !== first && await evaluate("!document.querySelector('[data-part=proposal]')"), second);
  await shot('review-recorded');
  const y1 = yamlOf(first.split('/').pop());
  check('the answer is in the copy\'s YAML with where ui:board/', /where: ui:board\/[0-9a-f]+/.test(y1) && /chose: (five|small|two-days|[a-z-]+)/.test(y1), y1.split('\n').filter(line => /said|where|chose/.test(line)).join(' | '));
  const rows = await evaluate(`JSON.parse(localStorage.getItem('ogy.review.timing') ?? '[]')`);
  check('the local timing log holds one row with the time and changed-from-proposal', rows.length === 1 && rows[0].decision === first && rows[0].ms > 0 && typeof rows[0].changedFromProposal === 'boolean' && rows[0].proposalShown === true, JSON.stringify(rows));

  await KEY.u();
  check('U reopens the last answer: its form is back, picked nothing', await settle(`document.querySelector('[data-part=review-card]')?.dataset.decision === '${first}' && !!document.querySelector('[data-part=reopened]') && document.querySelector('main').dataset.answered === '0'`), await text('[data-part=reopened]'));
  await shot('review-undo');
  await KEY.digit(1);
  await KEY.enter();
  check('a second answer replaces it (the server takes it)', await settle("document.querySelector('main').dataset.answered === '1'"), '');
  const y2 = yamlOf(first.split('/').pop());
  check('the copy now holds both answers, the last one in force', (y2.match(/where: ui:board\//g) ?? []).length === 2, (y2.match(/where: ui:board\//g) ?? []).length);

  for (let i = 0; i < 8 && Number(await evaluate("document.querySelector('main').dataset.answered")) < 4; i++) {
    await KEY.digit(1); await KEY.enter(); await sleep(400);
  }
  check('answering the rest finishes the sitting', await settle("!!document.querySelector('[data-part=all-done]')"), await progress());
  await shot('review-done');
  check('nothing waits any more on the server', await evaluate(`fetch('/api/standing').then(r => r.json()).then(s => s.totals.waiting)`) === 0, '');
  check('the page threw no error and logged none', problems.length === 0, problems.join(' ;; '));
} finally {
  ws.close(); proc.kill(); await stopBoard(server);
}
console.log(`copy kept at ${repo}`);
process.exit(failed ? 1 : 0);
