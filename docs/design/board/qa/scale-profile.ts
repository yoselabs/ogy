// CPU profile of the area board's boot: top self-time functions of the main thread while an area opens.
// usage: QA_TMP=/var/tmp CHROME=<chromium> node docs/design/board/qa/scale-profile.ts <tool|real|synthetic> <area> [seconds]
import { spawn } from 'node:child_process';
import path from 'node:path';
import { launch, sleep } from '../labs/lab30/qa/lib/cdp.mjs';

const [data, area, seconds = '60'] = process.argv.slice(2);
const server = spawn('node', [path.join(import.meta.dirname, 'lab30-adapter.ts'), `--data=${data}`, '--serve'], { stdio: ['ignore', 'pipe', 'inherit'] });
const base = await new Promise((resolve) => server.stdout.once('data', (chunk) => resolve(String(chunk).trim().replace(/#.*$/, ''))));
const page = await launch({ w: 1440, h: 1000 });
await page.send('Profiler.enable');
await page.send('Profiler.setSamplingInterval', { interval: 1000 });
await page.send('Profiler.start');
await page.goto(`${base}#/board/${area}`);
const t0 = Date.now();
let state = '';
if (process.env.BLIND) await sleep(Number(seconds) * 1000);
while (!process.env.BLIND && Date.now() - t0 < Number(seconds) * 1000) {
  state = await page.ev(`document.querySelector('#stage')?.getAttribute('data-state') + ':' + document.querySelector('#stage')?.getAttribute('data-boot-ms')`).catch(() => '');
  if (state.startsWith('ready')) break;
  await sleep(200);
}
const { profile } = await page.send('Profiler.stop');
const self = new Map<string, number>();
const byId = new Map<number, any>(profile.nodes.map((n: any) => [n.id, n]));
const dt = profile.timeDeltas;
profile.samples.forEach((id: number, i: number) => {
  const n = byId.get(id);
  const key = `${n.callFrame.functionName || '(anon)'} ${n.callFrame.url.split('/').pop()}:${n.callFrame.lineNumber}`;
  self.set(key, (self.get(key) || 0) + (dt[i] || 0));
});
console.log('state', state, 'wall', Date.now() - t0);
[...self.entries()].sort((a, b) => b[1] - a[1]).slice(0, 18).forEach(([k, v]) => console.log(String(Math.round(v / 1000)).padStart(7), 'ms', k));
await page.close();
server.kill();
