// C12 Hat and lens switch: the selection survives (or the nearest shown owner is selected and .ql-note says so), no two
// .outline overlap 500 ms after the switch, and the drawn-geometry checks C1, C2, C3, C6, C7, C8, C9 pass again in the new state.
import * as inj from "./inject/hooks.mjs";
import { sleep } from "./lib/cdp.mjs";
import { Pending } from "./lib/ctx.mjs";
import { overlapArea } from "./lib/geom.mjs";
import { measure as m1 } from "./c01-ports.mjs";
import { measure as m2 } from "./c02-parts.mjs";
import { measure as m3 } from "./c03-last-run.mjs";
import { measure as m6 } from "./c06-text-wrap.mjs";
import { measure as m7 } from "./c07-names.mjs";
import { measure as m8 } from "./c08-hops.mjs";
import { measure as m9 } from "./c09-no-through.mjs";

const HATS = ["business", "design", "build", "operate", "all"], LENSES = [null, "coverage", "waiting"];

export default {
  id: "C12", title: "Hat and lens switch keeps selection, no overlap, C1-C9 hold", stage: "30D", injector: inj.c12,
  async run(ctx) {
    if (!(await ctx.hasHook("hat")) || !(await ctx.hasHook("lens")) || !(await ctx.hasHook("select"))) throw new Pending("__board.hat / lens / select are not exposed yet");
    await ctx.setScale(0.6);
    const outlines = await ctx.qa("outlines()"); const edges = await ctx.qa("edges()");
    const deg = (n) => edges.filter((e) => e.fromNode === n || e.toNode === n).length;
    const node = [...outlines].sort((a, b) => deg(b.node) - deg(a.node))[0]?.node;
    const readSel = () => ctx.ev("({sel:window.__board.state().selection,hat:window.__board.state().hat,lens:window.__board.state().lens,note:!!document.querySelector('.ql-note')})");
    const keep = (st, what) => {
      if (!st.sel) ctx.fail("selection-lost", node, `selection is ${st.sel} after ${what}`);
      else if (st.sel !== node && !st.note) ctx.fail("selection-moved-silently", node, `selection became ${st.sel} after ${what}, no .ql-note says so`);
    };
    for (const hat of HATS) {
      await ctx.ev(`window.__board.select(${JSON.stringify(node)})`); await sleep(100);
      await ctx.ev(`window.__board.hat(${JSON.stringify(hat)})`); await ctx.ev("window.__board.settled()"); await sleep(520);
      const sh = await readSel();
      if (sh.hat !== hat) { ctx.note(`C12: hat ${hat} not built, skipped`); continue; }
      ctx.where.phase = `hat ${hat}`; ctx.stat("switches"); keep(sh, "the hat switch");
      for (const lens of LENSES) {
        ctx.where.phase = `hat ${hat} lens ${lens}`;
        await ctx.ev(`window.__board.select(${JSON.stringify(node)})`); await sleep(100);
        await ctx.ev(`window.__board.lens(${JSON.stringify(lens)})`); await ctx.ev("window.__board.settled()"); await sleep(520);
        ctx.stat("switches");
        const st = await readSel();
        if (st.lens !== lens) { ctx.note(`C12: lens ${lens} not built under ${hat}, skipped`); continue; }
        keep(st, "the lens switch");
        const os = await ctx.qa("outlines()");
        for (let i = 0; i < os.length; i++) for (let j = i + 1; j < os.length; j++) {
          const a = overlapArea(os[i].rect, os[j].rect); if (a > 0) ctx.fail("overlap", `${os[i].node} / ${os[j].node}`, `outlines overlap by ${a.toFixed(0)} square world units`);
        }
        await ctx.ev("window.__board.select(null)"); await sleep(250); // dimmed elements are legitimately faint: measure the unfocused state
        for (const scale of [0.6, 1.0]) { await ctx.setScale(scale); for (const m of [m1, m2, m3, m6, m7, m8, m9]) await m(ctx); }
      }
    }
    ctx.need("switches", 1, "hat x lens switches");
  },
};
