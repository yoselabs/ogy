#!/usr/bin/env node
// usage: node qa/run.mjs <lab.html[?query]> [--data tool|ogy|synthetic|all] [--checks C1,C2] [--viewport 1440x1000|1024x700|all]
//        [--out report.json] [--no-defects] [--expect-hooks] [--fail-fast]
// Exit: 0 all green; 1 a check failed or an injected defect was NOT caught; 2 harness or setup error; 3 no failure but not green
// (pending stage, vacuous, defect unproven because a builder switch is absent, data set file missing).
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { Pending, makeCtx, runGuarded, toUrl } from "./lib/ctx.mjs";
import { VIEWPORTS } from "./lib/geom.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const FILES = ["c01-ports", "c02-parts", "c03-last-run", "c04-layout-stability", "c05-route-stability", "c06-text-wrap", "c07-names", "c08-hops", "c09-no-through", "c10-hover", "c11-focus", "c12-hat-lens", "c13-quicklook", "c14-nothing-lost", "c15-no-zoom-work"];

const args = process.argv.slice(2); const opt = {}; let file;
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a.startsWith("--")) { const k = a.slice(2); if (["no-defects", "expect-hooks", "fail-fast"].includes(k)) opt[k] = true; else opt[k] = args[++i]; } else file = a;
}
if (!file) { console.error("usage: node qa/run.mjs <lab.html> [--data tool|ogy|synthetic|all] [--checks C1,C2] [--viewport WxH|all] [--out file.json] [--no-defects] [--expect-hooks]"); process.exit(2); }

const checks = []; for (const f of FILES) checks.push((await import(pathToFileURL(path.join(here, f + ".mjs")))).default);
const wanted = opt.checks ? opt.checks.toUpperCase().split(",") : null;
const selected = checks.filter((c) => !wanted || wanted.includes(c.id));
if (wanted && wanted.some((w) => !checks.find((c) => c.id === w))) { console.error("unknown check in --checks: " + opt.checks); process.exit(2); }
const vps = !opt.viewport || opt.viewport === "all" ? VIEWPORTS : [{ w: +opt.viewport.split("x")[0], h: +opt.viewport.split("x")[1] }];
const dataKinds = !opt.data ? ["tool"] : opt.data === "all" ? ["tool", "ogy", "synthetic"] : [opt.data];

const base = file.split("?")[0].split("#")[0];
const sibling = (kind) => kind === "tool" ? file : /-standalone\.html/.test(base) ? file.replace("-standalone.html", kind === "ogy" ? "-ogy-kb.html" : "-synthetic.html") : null;

async function once(url, viewport, check, injector, stopOnFail) {
  let ctx;
  try { ctx = await makeCtx({ url, viewport, injector, stopOnFail }); } catch (e) { return { status: "error", why: String(e.message || e).slice(0, 300) }; }
  try {
    const stage = await ctx.stage();
    if (!injector && !wanted && stage && check.stage > stage) return { status: "pending", why: `needs stage ${check.stage}, page is ${stage}` };
    await runGuarded(ctx, () => check.run(ctx));
    const status = ctx.failed ? "fail" : ctx.vac.length ? "vacuous" : "pass";
    return { status, findings: ctx.findings, counts: ctx.counts, stats: ctx.stats, notes: ctx.notes, vacuous: ctx.vac, mutated: ctx.mutated, errors: ctx.page.errors.slice(0, 3) };
  } catch (e) {
    if (e instanceof Pending || e.pending) return { status: "pending", why: e.pending || e.message };
    return { status: "error", why: String(e.message || e).slice(0, 300), stack: String(e.stack || "").split("\n").slice(1, 3).join(" | ") };
  } finally { await ctx.close(); }
}

const report = { harness: "lab30 qa v1", page: file, args: opt, started: new Date().toISOString(), runs: [] };
const rows = new Map(selected.map((c) => [c.id, { id: c.id, title: c.title, clean: [], defect: null }]));
let anyFail = false, anyError = false, anyNotGreen = false;

for (const kind of dataKinds) {
  const f = sibling(kind);
  if (!f || !fs.existsSync(path.resolve(f.split("?")[0].split("#")[0]))) {
    report.runs.push({ data: kind, status: "skipped", why: "data set file not found: " + (f || "page name has no -standalone to derive it from") }); anyNotGreen = true;
    for (const r of rows.values()) r.clean.push(`${kind}: skipped (no file)`); continue;
  }
  for (const [vi, vp] of vps.entries()) for (const c of selected) {
    const t0 = Date.now(); const res = await once(toUrl(f), vp, c, null, false);
    const run = { data: kind, viewport: `${vp.w}x${vp.h}`, check: c.id, ...res, ms: Date.now() - t0 };
    report.runs.push(run); rows.get(c.id).clean.push(`${kind}@${vp.w}: ${res.status}`);
    if (res.status === "fail") anyFail = true; else if (res.status === "error") anyError = true; else if (res.status !== "pass") anyNotGreen = true;
    process.stderr.write(`${c.id} ${kind} ${vp.w}x${vp.h} ${res.status} (${((Date.now() - t0) / 1000).toFixed(1)} s)\n`);
    if (opt["fail-fast"] && res.status === "fail") break;
    // defect injection: once per data set, at the first viewport, only when the clean run could run
    if (vi === 0 && !opt["no-defects"] && !["pending", "error"].includes(res.status)) {
      let d;
      if (!c.injector) d = { status: "n/a", why: "contract defines no defect for " + c.id };
      else {
        const inj = c.injector; const url = toUrl(f, { defect: inj.kind === "hook" ? inj.name : undefined });
        const r = await once(url, vp, c, inj, true);
        if (r.status === "pending") d = { status: "pending", why: r.why };
        else if (r.status === "error") d = { status: "error", why: r.why };
        else if (r.status === "fail") d = { status: "caught", defect: inj.name, kind: inj.kind, mutated: r.mutated, first: r.findings[0] };
        else if (inj.kind === "hook") d = opt["expect-hooks"] ? { status: "MISSED", defect: inj.name, kind: "hook", why: "check passed with ?defect=" + inj.name } : { status: "unproven", defect: inj.name, kind: "hook", why: "needs builder switch ?defect=" + inj.name + " (or the check is too weak): the check passed with it" };
        else if (!r.mutated) d = { status: "inconclusive", defect: inj.name, kind: "dom", why: "injector found nothing to mutate in this data set / band" };
        else d = { status: "MISSED", defect: inj.name, kind: "dom", mutated: r.mutated, why: "check passed on an injected defect" };
      }
      d.data = kind; d.check = c.id; report.runs.push({ data: kind, viewport: `${vp.w}x${vp.h}`, check: c.id, defectRun: d });
      rows.get(c.id).defect = (rows.get(c.id).defect ? rows.get(c.id).defect + " " : "") + `${kind}: ${d.status}`;
      if (d.status === "MISSED") anyFail = true; else if (d.status === "error") anyError = true; else if (!["caught", "n/a"].includes(d.status)) anyNotGreen = true;
    }
  }
}

const exit = anyFail ? 1 : anyError ? 2 : anyNotGreen ? 3 : 0;
report.exit = exit; report.finished = new Date().toISOString();
const out = opt.out || path.join(here, "results", "last.json"); fs.mkdirSync(path.dirname(out), { recursive: true }); fs.writeFileSync(out, JSON.stringify(report, null, 1));

const pad = (s, n) => String(s).padEnd(n).slice(0, n);
console.log(`\nlab30 qa  ${file}  data=${dataKinds.join(",")}  viewports=${vps.map((v) => v.w + "x" + v.h).join(",")}`);
console.log(pad("check", 6) + pad("clean run(s)", 46) + "injected defect");
for (const r of rows.values()) console.log(pad(r.id, 6) + pad(r.clean.join(" "), 46) + (r.defect || "-"));
for (const run of report.runs) {
  if (run.status === "fail" || run.status === "error" || run.status === "pending" || run.status === "vacuous") {
    console.log(`\n${run.check} ${run.data}@${run.viewport}: ${run.status.toUpperCase()}${run.why ? " - " + run.why : ""}${run.vacuous?.length ? " - " + run.vacuous.join("; ") : ""}`);
    for (const [code, n] of Object.entries(run.counts || {})) console.log(`  ${code}: ${n}`);
    for (const f of (run.findings || []).slice(0, 5)) console.log(`  - [${f.code}] ${f.subject}: ${f.detail}  @ scale ${f.at.scale} ${f.at.vp || ""} ${f.at.phase || ""} ${f.at.band || ""}`);
  }
  if (run.defectRun && !["caught", "n/a", "pending"].includes(run.defectRun.status)) console.log(`\n${run.check} defect ${run.defectRun.defect}: ${run.defectRun.status.toUpperCase()} - ${run.defectRun.why}`);
}
console.log(`\nreport: ${out}\nexit ${exit} (${["green", "failed or defect not caught", "harness error", "not green: pending/vacuous/unproven/skipped"][exit]})`);
process.exit(exit);
