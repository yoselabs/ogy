// Real-input helpers built on the CDP driver.
import { sleep } from "./cdp.mjs";

export async function stageCenter(ctx) { const g = await ctx.qa("stage()"); return [g.x + g.w / 2, g.y + g.h / 2]; }

// A viewport point where the topmost element is the bare stage (no card, edge, label, text).
export async function emptyPoint(ctx) {
  return ctx.ev(`(()=>{const g=window.__qa.stage();for(let fy=0.92;fy>0.05;fy-=0.07)for(let fx=0.05;fx<0.95;fx+=0.07){const x=g.x+g.w*fx,y=g.y+g.h*fy;
    const e=document.elementFromPoint(x,y);if(e&&!e.closest('.card,.edge,.label,.area text,#quicklook,.link-chip')&&(e.id==='stage-svg'||e.id==='vp'||e.id==='stage'||e.tagName==='svg'||e.classList.contains('bg')||e.closest('g.area')||e===document.body))return [x,y]}return null})()`);
}

export async function wheelTicks(ctx, n, dy, at) {
  const [x, y] = at || (await stageCenter(ctx));
  for (let i = 0; i < n; i++) { await ctx.page.wheel(x, y, dy); await sleep(25); }
  await ctx.ev("window.__board.settled()"); await sleep(120); await ctx.inject();
}

export async function pan(ctx, dx = -140, dy = -90) {
  const p = await emptyPoint(ctx); if (!p) return false;
  await ctx.page.drag(p[0], p[1], dx, dy); await ctx.ev("window.__board.settled()"); await sleep(120); await ctx.inject(); return true;
}

// Move the camera so world point (wx, wy) is under the stage centre, scale unchanged.
export async function centerOn(ctx, wx, wy) {
  const g = await ctx.qa("stage()"); const c = await ctx.camera();
  await ctx.setCamera({ scale: c.scale, tx: g.w / 2 - wx * c.scale, ty: g.h / 2 - wy * c.scale });
}

// Viewport position of a world point.
export async function screenOf(ctx, wx, wy) {
  const g = await ctx.qa("stage()"); const c = await ctx.camera();
  return [g.x + c.tx + wx * c.scale, g.y + c.ty + wy * c.scale];
}
