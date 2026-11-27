// usage: node sheet/compare.mjs [--accept] [--limit=0.5] [--tol=24]
// Compares sheet/out/*.png with sheet/accepted/*.png. A pixel differs when any channel differs by more than --tol (0..255).
// A scene fails above --limit percent differing pixels; failure writes out/<scene>.diff.png (red = differs). Exit 1 on any failure.
// --accept copies out/*.png to accepted/.
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const args = Object.fromEntries(process.argv.slice(2).map((a) => a.replace(/^--/, "").split("=")).map(([k, v]) => [k, v ?? ""]));
const limit = parseFloat(args.limit ?? "0.5"), tol = parseInt(args.tol ?? "24", 10);
const out = path.join(here, "out"), acc = path.join(here, "accepted");
const pngs = (d) => (fs.existsSync(d) ? fs.readdirSync(d).filter((f) => f.endsWith(".png") && !f.endsWith(".diff.png")).sort() : []);

if (args.accept !== undefined) {
  fs.mkdirSync(acc, { recursive: true });
  for (const f of pngs(out)) fs.copyFileSync(path.join(out, f), path.join(acc, f));
  console.log("accepted", pngs(out).join(" "));
  process.exit(0);
}

function decode(buf) { // 8-bit, non-interlaced, colour type 2 or 6 (what Chromium writes) -> {w,h,px RGBA}
  let p = 8, w, h, ct, idat = [];
  while (p < buf.length) {
    const len = buf.readUInt32BE(p), type = buf.toString("latin1", p + 4, p + 8), d = buf.subarray(p + 8, p + 8 + len);
    if (type === "IHDR") { w = d.readUInt32BE(0); h = d.readUInt32BE(4); ct = d[9]; if (d[8] !== 8 || d[12] !== 0 || (ct !== 2 && ct !== 6)) throw new Error("unsupported PNG"); }
    if (type === "IDAT") idat.push(d);
    p += 12 + len;
  }
  const bpp = ct === 6 ? 4 : 3, raw = zlib.inflateSync(Buffer.concat(idat)), stride = w * bpp, img = Buffer.alloc(h * stride);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (stride + 1)], src = raw.subarray(y * (stride + 1) + 1, (y + 1) * (stride + 1));
    for (let x = 0; x < stride; x++) {
      const a = x >= bpp ? img[y * stride + x - bpp] : 0, up = y ? img[(y - 1) * stride + x] : 0, c = x >= bpp && y ? img[(y - 1) * stride + x - bpp] : 0;
      let v = src[x];
      if (f === 1) v += a; else if (f === 2) v += up; else if (f === 3) v += (a + up) >> 1;
      else if (f === 4) { const pp = a + up - c, pa = Math.abs(pp - a), pb = Math.abs(pp - up), pc = Math.abs(pp - c); v += pa <= pb && pa <= pc ? a : pb <= pc ? up : c; }
      img[y * stride + x] = v & 255;
    }
  }
  const px = Buffer.alloc(w * h * 4);
  for (let i = 0; i < w * h; i++) { px[i * 4] = img[i * bpp]; px[i * 4 + 1] = img[i * bpp + 1]; px[i * 4 + 2] = img[i * bpp + 2]; px[i * 4 + 3] = bpp === 4 ? img[i * 4 + 3] : 255; }
  return { w, h, px };
}
const crcT = Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
const crc = (b) => { let c = ~0; for (const x of b) c = crcT[(c ^ x) & 255] ^ (c >>> 8); return ~c >>> 0; };
function encode({ w, h, px }) {
  const chunk = (t, d) => { const b = Buffer.concat([Buffer.from(t), d]), o = Buffer.alloc(12 + d.length); o.writeUInt32BE(d.length, 0); b.copy(o, 4); o.writeUInt32BE(crc(b), 8 + d.length); return o; };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6;
  const raw = Buffer.alloc(h * (w * 4 + 1)); for (let y = 0; y < h; y++) px.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ihdr), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);
}

const names = [...new Set([...pngs(acc), ...pngs(out)])];
let failed = 0;
for (const f of names) {
  const scene = f.replace(/\.png$/, "");
  if (!fs.existsSync(path.join(acc, f))) { console.log(`NEW   ${scene}: no accepted image (run --accept)`); failed++; continue; }
  if (!fs.existsSync(path.join(out, f))) { console.log(`MISS  ${scene}: accepted but not in out/`); failed++; continue; }
  const A = decode(fs.readFileSync(path.join(acc, f))), B = decode(fs.readFileSync(path.join(out, f)));
  const diffFile = path.join(out, scene + ".diff.png");
  if (A.w !== B.w || A.h !== B.h) { console.log(`FAIL  ${scene}: size ${A.w}x${A.h} vs ${B.w}x${B.h}`); failed++; continue; }
  const d = Buffer.alloc(A.px.length); let n = 0;
  for (let i = 0; i < A.w * A.h; i++) {
    const o = i * 4, bad = Math.max(...[0, 1, 2].map((k) => Math.abs(A.px[o + k] - B.px[o + k]))) > tol;
    if (bad) { n++; d[o] = 255; d[o + 1] = 0; d[o + 2] = 0; } else { const g = 255 - ((255 - B.px[o]) >> 2); d[o] = d[o + 1] = d[o + 2] = g; }
    d[o + 3] = 255;
  }
  const pct = (100 * n) / (A.w * A.h), ok = pct <= limit;
  console.log(`${ok ? "ok   " : "FAIL "} ${scene}: ${pct.toFixed(3)}% differ (limit ${limit}%, tol ${tol})`);
  if (ok) fs.rmSync(diffFile, { force: true }); else { fs.writeFileSync(diffFile, encode({ w: A.w, h: A.h, px: d })); console.log(`      diff image: ${diffFile}`); failed++; }
}
console.log(failed ? `${failed} failed` : "all scenes within limit");
process.exit(failed ? 1 : 0);
