// @ts-nocheck
import { expect, test } from "vitest";
import { checkAllHats, checkC14, linkKey } from "./support/nothingLost";
import model from "./support/perspectiveFixture";
import { FIELDS, HAT_IDS as HATS, KINDS, SPECS } from "../src/engine/registry/perspectives";

const clone = () => structuredClone(SPECS);
const fails = (res, rule, pred = () => true) => res.violations.some((v) => v.rule === rule && pred(v));

test("fixture exercises every field word and every kind", () => {
  expect([...new Set(model.edges.map((x) => x.f))].sort()).toEqual([...FIELDS].sort());
  expect([...new Set(model.nodes.map((x) => x.kind))].sort()).toEqual([...KINDS].sort());
});

test("clean tables pass for every hat, at every band", () => {
  for (const band of ["names", "map", "flow", "detail"]) {
    const res = checkAllHats(model, SPECS, { band });
    expect(res.ok, JSON.stringify(res.violations)).toBeTruthy();
  }
});

test("every link lands exactly once: counts add up to the links", () => {
  for (const r of checkAllHats(model).results) {
    const c = r.counts;
    expect(c.arrow + c.rollup + c.chip + c.quicklook + c.inner + c.exempt).toBe(r.links);
  }
});

test("inner links are exempt below flow and counted at flow and detail", () => {
  const names = checkC14(model, SPECS.business, { band: "names" });
  const flow = checkC14(model, SPECS.business, { band: "flow" });
  expect(names.counts.inner).toBe(0);
  expect(names.counts.exempt).toBe(2);
  expect(flow.counts.inner).toBe(2);
});

test("hats differ: business shows no software arrow, design does", () => {
  expect(SPECS.business.links.performs).toBe("chip");
  expect(SPECS.design.links.performs).toBe("arrow");
  expect(checkC14(model, SPECS.business).counts.arrow).toBeLessThan(checkC14(model, SPECS.design).counts.arrow);
  expect(SPECS.business.layout).toBe("product");
  expect(SPECS.design.layout).toBe("joined");
});

test("injection: dropping a field from each hat fails C14 and names the link", () => {
  for (const hat of HATS) {
    for (const field of ["serves", "then", "chose", "realizes"]) {
      const specs = clone();
      delete specs[hat].links[field];
      const res = checkC14(model, specs[hat], { hat });
      expect(res.ok, `${hat} without ${field}`).toBe(false);
      const hit = model.edges.filter((x) => x.f === field).map(linkKey);
      expect(
        fails(res, "no-landing", (v) => hit.includes(v.key)),
        `${hat}/${field}: ${JSON.stringify(res.violations)}`,
      ).toBeTruthy();
    }
  }
});

test("injection: dropping any one field word of any hat fails", () => {
  for (const hat of HATS)
    for (const field of FIELDS) {
      const specs = clone();
      delete specs[hat].links[field];
      expect(checkC14(model, specs[hat], { hat }).ok, `${hat}/${field}`).toBe(false);
    }
});

test("injection: a link in two modes fails as two landings", () => {
  const specs = clone();
  specs.design.links.serves = ["arrow", "chip"];
  const res = checkC14(model, specs.design);
  expect(fails(res, "two-landings", (v) => v.key.includes(">serves>"))).toBeTruthy();
});

test("injection: an unknown landing word and a null entry fail", () => {
  const specs = clone();
  specs.build.links.uses = "badge";
  specs.build.links.performs = null;
  const res = checkC14(model, specs.build);
  expect(fails(res, "unknown-mode")).toBeTruthy();
  expect(fails(res, "spec-link-mode")).toBeTruthy();
  expect(res.violations.some((v) => v.key?.includes(">performs>") || v.rule === "spec-link-mode")).toBeTruthy();
  expect(res.ok).toBe(false);
});

test("injection: a kind removed from the spec fails for the links that touch it", () => {
  const specs = clone();
  delete specs.design.kinds.handler;
  const res = checkC14(model, specs.design);
  expect(fails(res, "unknown-kind", (v) => v.key.includes("handler/lend"))).toBeTruthy();
});

test("injection: a roll-up inside one card and an inner link across cards fail", () => {
  const specs = clone();
  Reflect.set(specs.design.links, "then", "rollup");
  expect(fails(checkC14(model, specs.design), "rollup-inside-card")).toBeTruthy();
  const s2 = clone();
  s2.design.links.calls = "inner";
  expect(fails(checkC14(model, s2.design), "inner-across-cards")).toBeTruthy();
});

test("injection: a link whose end is missing from the model is reported, not skipped", () => {
  const broken = { nodes: model.nodes.filter((x) => !x.id.endsWith("handler/lend")), edges: model.edges };
  expect(fails(checkC14(broken, SPECS.design), "dangling-end")).toBeTruthy();
});

test("injection: a new field word in the data that no table knows fails every hat", () => {
  const grown = {
    nodes: model.nodes,
    edges: [...model.edges, { s: model.nodes[3].id, f: "ships_with", t: model.nodes[4].id }],
  };
  const res = checkAllHats(grown);
  expect(res.results.filter((r) => !r.ok).length).toBe(HATS.length);
  expect(res.violations.every((v) => v.rule === "no-landing" && v.key.includes("ships_with"))).toBeTruthy();
});

test("injection: a broken spec shell (layout, lens, hat name, missing hat) fails", () => {
  const specs = clone();
  specs.business.layout = "grid";
  specs.design.lenses.push("mood");
  specs.build.hat = "builder";
  delete specs.operate;
  const res = checkAllHats(model, specs);
  for (const rule of ["spec-layout", "spec-lens", "spec-hat", "no-spec"]) expect(fails(res, rule), rule).toBeTruthy();
});
