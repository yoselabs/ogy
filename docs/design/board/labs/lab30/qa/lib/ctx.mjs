// Check context: one fresh page per check run, the zoom sweep, finding bookkeeping, DOM-defect re-application.
import path from "node:path";
import { launch, sleep } from "./cdp.mjs";
import { PAGE_LIB } from "./dom.mjs";
import { SWEEP, VIEWPORTS, bandMid, bandOf } from "./geom.mjs";

export class Pending extends Error { constructor(why) { super(why); this.pending = why; } }
class Stop extends Error {}

export function toUrl(file, { defect, extra } = {}) {
  const [base, hash = ""] = file.split("#"); const [p, q = ""] = base.split("?");
  const qs = [q, extra, defect ? "defect=" + encodeURIComponent(defect) : ""].filter(Boolean).join("&");
  return "file://" + path.resolve(p) + (qs ? "?" + qs : "") + (hash ? "#" + hash : "");
}

export async function makeCtx({ url, viewport, injector = null, stopOnFail = false, label = "" }) {
  const page = await launch(viewport);
  const ctx = {
    page, url, viewport, injector, label, findings: [], counts: {}, stats: {}, where: {}, mutated: null, failed: false, notes: [],
    fail(code, subject, detail) {
      ctx.counts[code] = (ctx.counts[code] || 0) + 1; ctx.failed = true;
      if (ctx.counts[code] <= 6) ctx.findings.push({ code, subject, detail, at: { ...ctx.where } });
      if (stopOnFail) throw new Stop();
    },
    vac: [], vacuous(why) { ctx.vac.push(why); },
    stat(k, n = 1) { ctx.stats[k] = (ctx.stats[k] || 0) + n; },
    note(s) { if (!ctx.notes.includes(s)) ctx.notes.push(s); },
    // a check that finds nothing to measure must fail, never pass
    need(k, min, what) { if ((ctx.stats[k] || 0) < min) ctx.fail("nothing-measured", what, `${k}=${ctx.stats[k] || 0}, needed at least ${min}`); },
    ev: (e) => page.ev(e),
    qa: (call) => page.ev(`window.__qa.${call}`),
    async hasHook(fn) { return page.ev(`typeof window.__board==='object'&&typeof window.__board.${fn}==='function'`); },
    async stage() { return page.ev("window.__board.stage"); },
    async inject() { if (ctx.injector?.kind === "dom") { const r = await page.ev(ctx.injector.src); if (r && !ctx.mutated) ctx.mutated = r; } },
    async setScale(s, wx, wy) {
      const band = await page.ev(`(async()=>{window.__board.setScale(${s}${wx !== undefined ? `,${wx},${wy}` : ""});await window.__board.settled();return window.__board.band()})()`);
      await sleep(25); await ctx.inject(); ctx.where = { ...ctx.where, scale: s, band }; return band;
    },
    async camera() { return page.ev("window.__qa.cam()"); },
    async setCamera(c) { await page.ev(`window.__board.setCamera(${JSON.stringify(c)})`); await sleep(40); await ctx.inject(); },
    // enter a band from inside it, then stand on its lo or hi (no hysteresis surprise)
    async enterBand(name, at = "mid") {
      await ctx.setScale(bandMid(name)); const b = bandOf(name);
      if (at === "lo") return ctx.setScale(b.lo); if (at === "hi") return ctx.setScale(Math.min(b.hi, 3)); return ctx.where.band;
    },
    async resize(vp) { await page.setViewport(vp.w, vp.h); await page.ev("window.__board.settled()"); await sleep(250); await ctx.inject(); ctx.where.vp = `${vp.w}x${vp.h}`; },
    // Sweep S up, down, resize, up, down. fn({s, band, phase}) reads the page.
    async sweep(fn, { values = SWEEP, phases = ["up", "down", "resize-up", "resize-down"] } = {}) {
      const alt = VIEWPORTS.find((v) => v.w !== viewport.w) || VIEWPORTS[1];
      for (const ph of phases) {
        if (ph.startsWith("resize") && (ctx.page.viewport.w === viewport.w)) await ctx.resize(alt);
        ctx.where.phase = ph; ctx.where.vp = `${ctx.page.viewport.w}x${ctx.page.viewport.h}`;
        const list = ph.endsWith("down") ? [...values].reverse() : values;
        for (const s of list) { const band = await ctx.setScale(s); await fn({ s, band, phase: ph }); }
      }
      if (ctx.page.viewport.w !== viewport.w) await ctx.resize(viewport);
    },
    async close() { await page.close(); },
  };
  await page.goto(url);
  let ok = false;
  for (let i = 0; i < 50 && !ok; i++) { ok = await page.ev("typeof window.__board==='object'&&!!document.querySelector('#vp')").catch(() => false); if (!ok) await sleep(200); }
  if (!ok) { await ctx.close(); throw new Error("page exposes no window.__board / #vp after 10 s: " + url); }
  await page.ev("window.__board.ready");
  await page.ev(PAGE_LIB);
  return ctx;
}

export async function runGuarded(ctx, fn) {
  try { await fn(); } catch (e) { if (e instanceof Stop) return { stopped: true }; throw e; }
  return {};
}
