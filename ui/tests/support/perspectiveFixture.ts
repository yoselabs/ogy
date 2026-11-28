// @ts-nocheck
// Small hand-written model in the KB shape ({nodes, edges}): every kind in the spec and every field word.
const P = "product/lending/";
const S = "software/lending/";
const n = (id, kind, layer, parent = null, top = parent === null) => ({ id, kind, layer, parent, top });
const WF = `${P}workflow/borrow`;
const WF2 = `${P}workflow/return`;
const EN = `${P}entity/loan`;
const nodes = [
  n(`${P}goal/share`, "goal", "product"),
  n(`${P}capability/lend`, "capability", "product"),
  n(`${P}actor/member`, "actor", "product"),
  n(WF, "workflow", "product"),
  n(`${WF}/step/ask`, "step", "product", WF),
  n(`${WF}/step/record`, "step", "product", WF),
  n(`${WF}/step/record/case/otherwise`, "case", "product", WF),
  n(`${WF}/end/done`, "end", "product", WF),
  n(WF2, "workflow", "product"),
  n(EN, "entity", "product"),
  n(`${EN}/attribute/due`, "attribute", "product", EN),
  n(`${EN}/attribute/late`, "attribute", "product", EN),
  n(`${EN}/state/open`, "state", "product", EN),
  n(`${EN}/state/closed`, "state", "product", EN),
  n(`${EN}/transition/close`, "transition", "product", EN),
  n(`${P}quantity/days`, "quantity", "product"),
  n(`${P}enum/status`, "enum", "product"),
  n(`${P}rule/one-loan`, "rule", "product"),
  n(`${P}decision/fee`, "decision", "product"),
  n(`${P}decision/fee/option/flat`, "option", "product", `${P}decision/fee`),
  n(`${P}decision/fee/proposal/free`, "proposal", "product", `${P}decision/fee`),
  n(`${P}term/tool`, "term", "product"),
  n("product/lending", "area", "product"),
  n("product/billing", "area", "product"),
  n(`${S}interface/cli`, "interface", "software"),
  n(`${S}handler/lend`, "handler", "software"),
  n(`${S}dependency/db`, "dependency", "software"),
  n(`${S}setting/limit`, "setting", "software"),
  n(`${S}timeout/remind`, "timeout", "software"),
  n(`${S}choice/store`, "choice", "software"),
  n(`${S}workaround/retry`, "workaround", "software"),
  n(`${S}rule/idempotent`, "rule", "software"),
  n(`${S}decision/engine`, "decision", "software"),
];
const e = (s, f, t) => ({ s, f, t });
const ask = `${WF}/step/ask`;
const rec = `${WF}/step/record`;
const oth = `${WF}/step/record/case/otherwise`;
const edges = [
  e(WF, "realizes", `${P}capability/lend`),
  e(`${P}capability/lend`, "for", `${P}actor/member`),
  e(WF, "calls", WF2),
  e(WF, "event", WF2),
  e(rec, "sets", `${EN}/attribute/due`),
  e(oth, "on", EN),
  e(`${EN}/transition/close`, "from", `${EN}/state/open`),
  e(`${EN}/transition/close`, "to", `${EN}/state/closed`),
  e(rec, "covers_ends", `${WF}/end/done`),
  e(ask, "then", rec),
  e(WF, "start", ask),
  e(ask, "actor", `${P}actor/member`),
  e(`${P}rule/one-loan`, "constrains", rec),
  e(oth, "when", `${P}rule/one-loan`),
  e(`${S}setting/limit`, "default", `${P}enum/status`),
  e(`${S}timeout/remind`, "after", rec),
  e(`${S}timeout/remind`, "max", `${P}quantity/days`),
  e(`${S}timeout/remind`, "schedule", `${S}handler/lend`),
  e(`${P}enum/status`, "allows", `${P}term/tool`),
  e(`${P}enum/status`, "includes", `${P}term/tool`),
  e("product/lending", "offers", `${P}capability/lend`),
  e(`${P}term/tool`, "names", EN),
  e(`${EN}/attribute/late`, "derived", `${EN}/attribute/due`),
  e(`${S}handler/lend`, "serves", rec),
  e(`${S}handler/lend`, "performs", oth),
  e(`${S}handler/lend`, "uses", `${S}dependency/db`),
  e(`${S}interface/cli`, "shows", rec),
  e(`${S}interface/cli`, "accepts", EN),
  e(`${S}rule/idempotent`, "satisfies", `${P}rule/one-loan`),
  e(`${P}decision/fee`, "because", `${P}goal/share`),
  e(`${P}decision/fee`, "chose", `${P}decision/fee/option/flat`),
  e(`${S}decision/engine`, "delegated", `${P}actor/member`),
  e("product/lending", "unlike", "product/billing"),
  // a second software link into a hidden-in-business pair, to exercise demotion
  e(`${S}handler/lend`, "uses", `${S}setting/limit`),
];
const model = { nodes, edges };
export default model;
