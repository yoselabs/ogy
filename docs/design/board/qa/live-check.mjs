// The page follows the server's `version` event: node live-check.mjs (run from the repository root; no browser needed).
// An outside write announces a new version; the page reloads the inspection first, then the standing facts, and the standing
// version the views compare with the inspection's is the same, so the waiting and owed facts never fall off the screen.
import assert from 'node:assert/strict';
import { createLive } from '../../../../src/ogy/web/static/js/shell/live.js';

const server = { version: 'v1' };
const held = { inspection: null };
const calls = [];
const live = createLive(async () => {
  calls.push('inspection');
  held.inspection = server.version; // what main.js does: the inspection document of the version the server has
  calls.push('standing');
  return { version: server.version, totals: { waiting: 2 } };
});

await live.start();
assert.deepEqual(calls, ['inspection', 'standing']);
assert.equal(live.state.data.version, held.inspection, 'standing and inspection are the same version');

await live.notify('v1'); // the version event at connect: nothing moved, nothing is asked
assert.equal(calls.length, 2, 'the same version asks nothing');

server.version = 'v2'; // an outside write
await live.notify('v2');
assert.equal(live.state.data.version, 'v2');
assert.equal(held.inspection, 'v2', 'the inspection was reloaded with the standing facts');
assert.equal(live.state.data.totals.waiting, 2, 'the facts stay');

// A version announced while a load is in flight is not lost.
let release;
const slow = createLive(async () => {
  await new Promise(resolve => { release = resolve; });
  return { version: server.version };
});
const first = slow.start();
server.version = 'v3';
slow.notify('v3'); // lands while the first load is out
release();
await first;
await new Promise(resolve => setTimeout(resolve, 0));
release?.();
await new Promise(resolve => setTimeout(resolve, 0));
assert.equal(slow.state.data.version, 'v3', 'the late version was followed');

// A failed reload keeps the facts on screen and says so.
const failing = createLive(async () => { if (server.version === 'boom') throw new Error('down'); return { version: server.version, totals: {} }; });
await failing.start();
server.version = 'boom';
await failing.notify('boom');
assert.ok(failing.state.error && failing.state.data, 'last facts stay, the error is shown');
console.log('live-check: ok');
