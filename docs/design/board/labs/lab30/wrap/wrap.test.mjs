import test from 'node:test';
import assert from 'node:assert/strict';
import { wrapText, joinLines, normalise } from './wrap.js';

const measure = (s, px) => Array.from(s).length * px * 0.5; // monospace: 0.5em
const base = { measure, width: 100, fontPx: 10, pad: 0 }; // 20 chars per line
const w = (t, o = {}) => wrapText(t, { ...base, ...o });

test('empty and blank strings', () => {
  for (const t of ['', '   ', undefined]) {
    const r = w(t);
    assert.deepEqual(r.lines, []);
    assert.equal(r.truncated, false);
  }
});

test('one word', () => {
  const r = w('Tool');
  assert.deepEqual(r.lines, ['Tool']);
  assert.equal(r.fontPx, 10);
  assert.equal(r.width, 100);
});

test('fewest lines, then balanced (not greedy)', () => {
  const r = w('aaa bbb ccc ddd eee fff ggg hhh');
  assert.equal(r.lines.length, 2);
  assert.ok(Math.abs(r.lines[0].length - r.lines[1].length) <= 4, r.lines.join('|'));
  // greedy would give "aaaa bbbb cccc dddd" / "e ..." ragged; balanced evens it
  const g = w('aaaa bbbb cccc dddd e');
  assert.equal(g.lines.length, 2);
  assert.ok(g.lines[1].length >= 5, g.lines.join('|'));
});

test('one-word title wider than box: font first', () => {
  const r = w('Extraordinarily', { width: 60, minPx: 8 }); // 15 chars at 8px = 60
  assert.equal(r.fontPx, 8);
  assert.equal(r.fit.need, 'font');
  assert.deepEqual(r.lines, ['Extraordinarily']);
  assert.equal(r.truncated, false);
});

test('one-word title wider than box: widen at the floor', () => {
  const r = w('Extraordinarilyuncomfortable', { width: 60, pad: 10, fontPx: 14 }); // 28ch at 11px = 154
  assert.equal(r.fontPx, 11);
  assert.equal(r.fit.need, 'width');
  assert.equal(r.width, 154 + 10);
  assert.deepEqual(r.lines, ['Extraordinarilyuncomfortable']);
});

test('30-letter word and neighbours', () => {
  const big = 'a'.repeat(30);
  const r = w(`${big} x ${big}`, { width: 100, pad: 10 });
  assert.equal(r.truncated, false);
  assert.ok(r.lines.includes(big));
  assert.equal(joinLines(r.lines), normalise(r.src));
});

test('past the cap: ellipsis, truncated, src intact', () => {
  const huge = 'z'.repeat(200); // 200*5.5 = 1100 > 480
  const r = w(`hi ${huge}`, { pad: 10 });
  assert.equal(r.truncated, true);
  assert.equal(r.fit.need, 'ellipsis');
  assert.equal(r.src, `hi ${huge}`);
  assert.equal(r.width, 480);
  assert.ok(r.lines.some((l) => l.endsWith('…')));
  assert.ok(r.lines.every((l) => measure(l.trim(), r.fontPx) <= 470));
});

test('hyphenated words break only after the hyphen', () => {
  const r = w('state-of-the-art-machine-learning', { width: 90 }); // 18 chars
  assert.ok(r.lines.length >= 2);
  assert.ok(r.lines.slice(0, -1).every((l) => l.endsWith('-')));
  assert.equal(joinLines(r.lines), 'state-of-the-art-machine-learning');
  assert.equal(r.fontPx, 10);
});

test('hyphen then space stays exact', () => {
  const t = 'aaaaaaaaaaaaaaaaaa- bbbbbbbbbbbbbbbbbb';
  const r = w(t);
  assert.equal(r.lines.length, 2);
  assert.equal(joinLines(r.lines), t);
});

test('double spaces and tabs collapse', () => {
  const r = w('one  two\t\tthree   four');
  assert.equal(joinLines(r.lines), 'one two three four');
  assert.ok(r.lines.every((l) => !/\s\s/.test(l) && !/^\s/.test(l)));
});

test('very long text: balanced, no stubby last line', () => {
  const cycle = ['alpha', 'be', 'gamma', 'delta-ray', 'xi', 'omega'];
  const text = Array.from({ length: 120 }, (_, i) => cycle[i % 6]).join(' ');
  const r = w(text, { width: 200 }); // 40 chars
  assert.ok(r.lines.length > 10);
  const lens = r.lines.map((l) => l.trim().length);
  assert.ok(Math.min(...lens) >= 0.4 * Math.max(...lens), lens.join(','));
  assert.equal(joinLines(r.lines), normalise(text));
});

test('accented and CJK text', () => {
  const t = 'Évolution réseau über straße crème brûlée naïve';
  const a = w(t, { width: 120 });
  assert.equal(joinLines(a.lines), t);
  assert.ok(a.lines.every((l) => measure(l.trim(), 10) <= 120));
  const c = w('知識グラフの可視化 ボード', { width: 60 });
  assert.equal(joinLines(c.lines), '知識グラフの可視化 ボード');
  assert.equal(c.lines.length, 2); // the CJK run is never split
});

test('idempotent', () => {
  for (const t of ['a bb ccc dddd eeeee ffffff ggggggg', 'state-of-the-art thing', 'Extraordinarily', '']) {
    const r = w(t, { width: 80 });
    const again = wrapText(joinLines(r.lines), { ...base, width: r.width, fontPx: r.fontPx });
    assert.deepEqual(again.lines, r.lines);
    assert.equal(again.fontPx, r.fontPx);
  }
});

test('property: 500 random strings never split a word', () => {
  let seed = 12345;
  const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 2 ** 32);
  const alpha = ['a', 'b', 'é', '知', 'Z', '-', ' ', ' ', 'x'];
  for (let n = 0; n < 500; n++) {
    const len = Math.floor(rnd() * 120);
    let t = '';
    for (let i = 0; i < len; i++) t += alpha[Math.floor(rnd() * alpha.length)];
    const r = wrapText(t, { measure, width: 40 + Math.floor(rnd() * 200), fontPx: 14, pad: 8 });
    const ctx = JSON.stringify(t);
    assert.equal(r.src, t);
    if (r.truncated) continue;
    assert.equal(joinLines(r.lines), normalise(t), ctx);
    // every break sits at a space of the source or right after a hyphen, never inside a piece
    const ns = normalise(t);
    let off = 0;
    r.lines.forEach((l, i) => {
      assert.ok(measure(l.trim(), r.fontPx) <= r.width - 8 + 1e-9, ctx);
      off += l.trim().length;
      assert.equal(ns.slice(off - l.trim().length, off), l.trim(), ctx);
      if (i === r.lines.length - 1) return;
      assert.ok(ns[off] === ' ' || ns[off - 1] === '-', ctx);
      if (ns[off] === ' ') off++;
    });
    assert.equal(off, ns.length, ctx);
  }
});
