// One screenshot of a route: QA_TMP=/var/tmp CHROME=<chromium> node scale-shot.ts <tool|real|synthetic> <route after #> <out.png> [seconds] [WxH]
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { launch, sleep } from '../labs/lab30/qa/lib/cdp.mjs';

const [data, route, out, seconds = '4', size = '1440x1000'] = process.argv.slice(2);
const [w = 1440, h = 1000] = size.split('x').map(Number);
const server = spawn('node', [path.join(import.meta.dirname, 'lab30-adapter.ts'), `--data=${data}`, '--serve'], { stdio: ['ignore', 'pipe', 'inherit'] });
const base = await new Promise((resolve) => server.stdout.once('data', (chunk) => resolve(String(chunk).trim().replace(/#.*$/, ''))));
const page = await launch({ w, h });
await page.goto(`${base}#${route}`);
await sleep(Number(seconds) * 1000);
const png = await page.send('Page.captureScreenshot', { format: 'png' });
fs.writeFileSync(out as string, Buffer.from(png.data, 'base64'));
console.log(page.errors);
await page.close();
server.kill();
