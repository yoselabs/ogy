// Points the independent lab30 harness (docs/design/board/labs/lab30/qa/run.mjs, bead ogy-uvd.5) at the TypeScript app in ui/.
// The harness only opens `file://` pages; the app needs /api/inspection, so this adapter (outside qa/, no check is edited):
//   1. serves the committed build (src/ogy/web/static) at / (and the page at any clean route, /board/<area>), and the tool-library test documents at
//      /api/inspection and /api/standing, with the same Content-Security-Policy `ogy serve` sends (default-src 'self');
//   2. writes a one-line redirect page (file://) to the area board (default `lending`), which is the "file" the harness opens (its ?defect= query is forwarded);
//   3. runs the harness with the arguments after `--` and passes its exit code on.
// usage (repo root, after `just ui::build`): QA_TMP=/var/tmp CHROME=<chromium> node docs/design/board/qa/lab30-adapter.ts [area] -- --checks C1,C2 [--viewport 1440x1000] [--no-defects] [--out file]
//        node docs/design/board/qa/lab30-adapter.ts --serve   (only serve and print the URL, for a screenshot or a look)
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import type { AddressInfo } from 'node:net';
import path from 'node:path';
import { realDocuments, syntheticDocuments, toolDocuments } from './kb-docs.ts';

const root = path.resolve(import.meta.dirname, '../../../..');
const app = process.env.APP_DIR || path.join(root, 'src/ogy/web/static'); // APP_DIR: serve another build (a baseline) instead of the committed one
const fixtures = path.join(root, 'ui/tests/fixtures');
const lab = path.join(root, 'docs/design/board/labs/lab30');
const argv = process.argv.slice(2);
const split = argv.indexOf('--');
const mine = split < 0 ? argv : argv.slice(0, split);
const harness = split < 0 ? [] : argv.slice(split + 1);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json' };

// `--data tool|real|synthetic` (default tool): the documents behind /api/inspection and /api/standing, see kb-docs.ts
const dataName = (mine.find((item) => item.startsWith('--data=')) || '--data=tool').slice(7);
const tmp = process.env.QA_TMP || '/var/tmp';
const documents = { tool: toolDocuments, real: () => realDocuments(tmp), synthetic: syntheticDocuments }[dataName as 'tool' | 'real' | 'synthetic']();
const area = mine.find((item) => !item.startsWith('--')) || { tool: 'lending', real: 'inspection', synthetic: 'lending' }[dataName];
const inspection = documents.inspection;
const standing = documents.standing;
const version = JSON.parse(String(inspection)).snapshot.version;

function send(res: http.ServerResponse, status: number, body: string | Buffer, type: string) {
  res.writeHead(status, {
    'content-type': type, 'content-security-policy': "default-src 'self'; frame-ancestors 'none'",
    'x-content-type-options': 'nosniff', 'referrer-policy': 'no-referrer',
  });
  res.end(body);
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url ?? '/', 'http://x');
  if (url.pathname === '/api/inspection') return send(res, 200, inspection, 'application/json');
  if (url.pathname === '/api/standing') return send(res, 200, standing, 'application/json');
  if (url.pathname === '/api/events') {
    res.writeHead(200, { 'content-type': 'text/event-stream', 'content-security-policy': "default-src 'self'" });
    res.write(`event: version\ndata: ${JSON.stringify({ version })}\n\n`);
    return;
  }
  const file = path.join(app, url.pathname === '/' ? 'index.html' : url.pathname.slice(1));
  if (file.startsWith(app) && fs.existsSync(file) && fs.statSync(file).isFile()) return send(res, 200, fs.readFileSync(file), (types as Record<string, string>)[path.extname(file)] || 'application/octet-stream');
  if (/^\/(api|assets)\//.test(url.pathname)) return send(res, 404, 'not found', 'text/plain');
  return send(res, 200, fs.readFileSync(path.join(app, 'index.html')), 'text/html'); // a clean URL (/board/lending) is the page, as `ogy serve` answers it
});

await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve));
const base = `http://127.0.0.1:${(server.address() as AddressInfo).port}/`;
const target = `${base}board/${area}`;
if (mine.includes('--serve')) { console.log(target); await new Promise(() => {}); }

const dir = fs.mkdtempSync(path.join(process.env.QA_TMP || '/var/tmp', 'lab30-adapter-'));
const page = path.join(dir, 'borrow-flow.html');
// the harness adds ?defect=<name> to this file's URL for its hook defects: the redirect carries the query to the app
fs.writeFileSync(page, `<!doctype html><meta charset="utf-8"><title>redirect</title><script>location.replace(${JSON.stringify(`${base}board/${area}`)} + location.search)</script>`);
const child = spawn('node', ['qa/run.mjs', page, ...harness], { cwd: lab, stdio: 'inherit', env: process.env });
child.on('exit', (code) => { server.close(); fs.rmSync(dir, { recursive: true, force: true }); process.exit(code ?? 2); });
