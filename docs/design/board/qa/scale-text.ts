// What the page says after opening a route (for a board that does not draw): QA_TMP=/var/tmp CHROME=<chromium> node scale-text.ts <data> <route, e.g. board/lending> [seconds]
import { spawn } from 'node:child_process';
import path from 'node:path';
import { launch, sleep } from '../labs/lab30/qa/lib/cdp.mjs';

const [data, route, seconds = '5'] = process.argv.slice(2);
const server = spawn('node', [path.join(import.meta.dirname, 'lab30-adapter.ts'), `--data=${data}`, '--serve'], { stdio: ['ignore', 'pipe', 'inherit'] });
const base = await new Promise((resolve) => server.stdout.once('data', (chunk) => resolve(String(chunk).trim().replace(/#.*$/, ''))));
const page = await launch({ w: 1440, h: 1000 });
await page.goto(`${base}#${route}`);
await sleep(Number(seconds) * 1000);
console.log(await page.ev('document.body.innerText.slice(0, 1500)'), page.errors);
await page.close();
server.kill();
