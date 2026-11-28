import { describe, expect, it } from "vitest";
import { joinLines, normalise, type WrapOptions, wrapText } from "../src/engine/text/wrap";

// Ported from docs/design/board/labs/lab30/wrap/wrap.test.mjs (the 14 tests of bead ogy-uvd.4), node:test to vitest.
const measure = (s: string, px: number): number => Array.from(s).length * px * 0.5; // monospace: 0.5em
const base = { measure, width: 100, fontPx: 10, pad: 0 }; // 20 chars per line
const w = (text: string | undefined, over: Partial<WrapOptions> = {}) => wrapText(text, { ...base, ...over });

describe("wrapText", () => {
  it("handles empty and blank strings", () => {
    for (const text of ["", "   ", undefined]) {
      const r = w(text);
      expect(r.lines).toEqual([]);
      expect(r.truncated).toBe(false);
    }
  });

  it("keeps one word", () => {
    const r = w("Tool");
    expect(r.lines).toEqual(["Tool"]);
    expect(r.fontPx).toBe(10);
    expect(r.width).toBe(100);
  });

  it("uses the fewest lines, then balances (not greedy)", () => {
    const r = w("aaa bbb ccc ddd eee fff ggg hhh");
    expect(r.lines).toHaveLength(2);
    expect(Math.abs((r.lines[0] ?? "").length - (r.lines[1] ?? "").length)).toBeLessThanOrEqual(4);
    const g = w("aaaa bbbb cccc dddd e");
    expect(g.lines).toHaveLength(2);
    expect((g.lines[1] ?? "").length).toBeGreaterThanOrEqual(5);
  });

  it("lowers the font first for a one-word title wider than the box", () => {
    const r = w("Extraordinarily", { width: 60, minPx: 8 });
    expect(r.fontPx).toBe(8);
    expect(r.fit.need).toBe("font");
    expect(r.lines).toEqual(["Extraordinarily"]);
    expect(r.truncated).toBe(false);
  });

  it("widens at the floor when the font cannot go lower", () => {
    const r = w("Extraordinarilyuncomfortable", { width: 60, pad: 10, fontPx: 14 });
    expect(r.fontPx).toBe(11);
    expect(r.fit.need).toBe("width");
    expect(r.width).toBe(154 + 10);
    expect(r.lines).toEqual(["Extraordinarilyuncomfortable"]);
  });

  it("keeps a 30-letter word whole next to its neighbours", () => {
    const big = "a".repeat(30);
    const r = w(`${big} x ${big}`, { width: 100, pad: 10 });
    expect(r.truncated).toBe(false);
    expect(r.lines).toContain(big);
    expect(joinLines(r.lines)).toBe(normalise(r.src));
  });

  it("truncates past the cap and keeps the source intact", () => {
    const huge = "z".repeat(200);
    const r = w(`hi ${huge}`, { pad: 10 });
    expect(r.truncated).toBe(true);
    expect(r.fit.need).toBe("ellipsis");
    expect(r.src).toBe(`hi ${huge}`);
    expect(r.width).toBe(480);
    expect(r.lines.some((line) => line.endsWith("…"))).toBe(true);
    expect(r.lines.every((line) => measure(line.trim(), r.fontPx) <= 470)).toBe(true);
  });

  it("breaks hyphenated words only after the hyphen", () => {
    const r = w("state-of-the-art-machine-learning", { width: 90 });
    expect(r.lines.length).toBeGreaterThanOrEqual(2);
    expect(r.lines.slice(0, -1).every((line) => line.endsWith("-"))).toBe(true);
    expect(joinLines(r.lines)).toBe("state-of-the-art-machine-learning");
    expect(r.fontPx).toBe(10);
  });

  it("keeps a hyphen then space exact", () => {
    const text = "aaaaaaaaaaaaaaaaaa- bbbbbbbbbbbbbbbbbb";
    const r = w(text);
    expect(r.lines).toHaveLength(2);
    expect(joinLines(r.lines)).toBe(text);
  });

  it("collapses double spaces and tabs", () => {
    const r = w("one  two\t\tthree   four");
    expect(joinLines(r.lines)).toBe("one two three four");
    expect(r.lines.every((line) => !/\s\s/.test(line) && !/^\s/.test(line))).toBe(true);
  });

  it("balances very long text without a stubby last line", () => {
    const cycle = ["alpha", "be", "gamma", "delta-ray", "xi", "omega"];
    const text = Array.from({ length: 120 }, (_, i) => cycle[i % 6]).join(" ");
    const r = w(text, { width: 200 });
    expect(r.lines.length).toBeGreaterThan(10);
    const lens = r.lines.map((line) => line.trim().length);
    expect(Math.min(...lens)).toBeGreaterThanOrEqual(0.4 * Math.max(...lens));
    expect(joinLines(r.lines)).toBe(normalise(text));
  });

  it("wraps accented and CJK text", () => {
    const text = "Évolution réseau über straße crème brûlée naïve";
    const a = w(text, { width: 120 });
    expect(joinLines(a.lines)).toBe(text);
    expect(a.lines.every((line) => measure(line.trim(), 10) <= 120)).toBe(true);
    const c = w("知識グラフの可視化 ボード", { width: 60 });
    expect(joinLines(c.lines)).toBe("知識グラフの可視化 ボード");
    expect(c.lines).toHaveLength(2);
  });

  it("is idempotent", () => {
    for (const text of ["a bb ccc dddd eeeee ffffff ggggggg", "state-of-the-art thing", "Extraordinarily", ""]) {
      const r = w(text, { width: 80 });
      const again = wrapText(joinLines(r.lines), { ...base, width: r.width, fontPx: r.fontPx });
      expect(again.lines).toEqual(r.lines);
      expect(again.fontPx).toBe(r.fontPx);
    }
  });

  it("never splits a word, over 500 random strings", () => {
    let seed = 12345;
    const rnd = () => {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      return seed / 2 ** 32;
    };
    const alpha = ["a", "b", "é", "知", "Z", "-", " ", " ", "x"];
    for (let n = 0; n < 500; n++) {
      const len = Math.floor(rnd() * 120);
      let text = "";
      for (let i = 0; i < len; i++) text += alpha[Math.floor(rnd() * alpha.length)];
      const r = wrapText(text, { measure, width: 40 + Math.floor(rnd() * 200), fontPx: 14, pad: 8 });
      expect(r.src).toBe(text);
      if (r.truncated) continue;
      expect(joinLines(r.lines)).toBe(normalise(text));
      const ns = normalise(text);
      let off = 0;
      r.lines.forEach((line, i) => {
        expect(measure(line.trim(), r.fontPx)).toBeLessThanOrEqual(r.width - 8 + 1e-9);
        off += line.trim().length;
        expect(ns.slice(off - line.trim().length, off)).toBe(line.trim());
        if (i === r.lines.length - 1) return;
        expect(ns[off] === " " || ns[off - 1] === "-").toBe(true);
        if (ns[off] === " ") off++;
      });
      expect(off).toBe(ns.length);
    }
  });
});
