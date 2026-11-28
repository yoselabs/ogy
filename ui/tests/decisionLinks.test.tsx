import { renderToStaticMarkup } from "react-dom/server";
import * as v from "valibot";
import { describe, expect, it } from "vitest";
import { inspectionSchema } from "../src/contracts/inspection";
import type { Snapshot } from "../src/contracts/snapshot";
import { buildNoteCard } from "../src/engine/geometry/recipes/note";
import { toGraph } from "../src/engine/graph/toGraph";
import { AREA_TONES, areaBadgeText, areaTone, areaToneClass, areaToneKey } from "../src/engine/model/areaTone";
import { boardOf } from "../src/engine/projections/cards";
import { RECIPES } from "../src/engine/registry/recipes";
import { registry } from "../src/engine/registry/resolve";
import { AreaBadge } from "../src/features/waiting/AreaBadge";
import { OwnerCardView } from "../src/features/waiting/OwnerCardView";
import { ownerCard } from "../src/features/waiting/ownerCard";
import { inspection, standing } from "./fixtures";

// The decision-to-entry relation (`settles`, an option's `sets`): in the contract, in the graph, as arrows on the board, as
// change chips on the owner card, and the area badge on every decision card.

const doc = inspection();
const graph = toGraph(doc);
const measure = (text: string, px: number, bold: boolean): number => Array.from(text).length * px * (bold ? 0.56 : 0.5);
const DECISION = "product/lending/decision/late-fee";

describe("settles in the contract and the graph", () => {
  it("parses, and a document without it parses to none", () => {
    expect(doc.settles.length).toBeGreaterThan(0);
    const { settles: _drop, ...rest } = structuredClone(doc);
    const parsed = v.safeParse(inspectionSchema, rest);
    expect(parsed.success).toBe(true);
    expect(parsed.success && parsed.output.settles).toEqual([]);
    expect(v.safeParse(inspectionSchema, { ...rest, settles: [{ target: 1 }] }).success).toBe(false);
    expect(toGraph({ ...rest, settles: [] }).settled(DECISION)).toEqual([]);
  });

  it("is one edge per existing target, from the option, and answers settled()", () => {
    const rows = graph.settled(DECISION);
    expect(rows.map((row) => row.option).sort()).toEqual([`${DECISION}/option/one`, `${DECISION}/option/two`]);
    expect(graph.settled(DECISION, `${DECISION}/option/one`)).toHaveLength(1);
    const edge = graph.out(`${DECISION}/option/two`, "sets")[0];
    expect(edge?.to).toBe("product/lending/quantity/late-fee");
    expect(graph.in("product/lending/quantity/late-fee", "sets")).toHaveLength(2);
    expect(graph.edges.length).toBe(doc.relations.length + doc.settles.filter((row) => row.exists).length);
  });

  it("leaves a target that does not exist yet out of the edges", () => {
    const more = structuredClone(doc);
    const first = more.settles[0];
    if (!first) throw new Error("no settles");
    more.settles.push({ ...first, target: "product/lending/rule/not-yet", exists: false });
    expect(toGraph(more).edges.length).toBe(graph.edges.length);
    expect(toGraph(more).in("product/lending/rule/not-yet")).toEqual([]);
  });
});

describe("a decision joins the entries it sets", () => {
  const scene = boardOf(graph, registry, doc.ontology.kinds, RECIPES, "lending", () => null);

  it("is drawn with arrows to them and is no longer unlinked", () => {
    const sets = scene.links.filter((link) => link.field === "sets");
    expect(sets.length).toBeGreaterThan(0);
    expect(sets.every((link) => link.fromCard.includes("/decision/"))).toBe(true);
    expect(sets.some((link) => link.fromCard === DECISION && link.toCard === "product/lending/quantity/late-fee")).toBe(
      true,
    );
    const card = scene.cards.find((item) => item.address === DECISION);
    expect(card?.unlinked).toBe(false);
  });

  it("keeps the dashed mark for a decision nothing touches", () => {
    const alone = structuredClone(doc);
    alone.settles = alone.settles.filter((row) => row.decision !== DECISION);
    alone.relations = alone.relations.filter(
      (rel) => rel.owner !== DECISION && !rel.owner.startsWith(`${DECISION}/`) && rel.target !== DECISION,
    );
    const lone = boardOf(toGraph(alone), registry, alone.ontology.kinds, RECIPES, "lending", () => null);
    const flags = lone.cards.filter((card) => card.kind === "decision").map((card) => [card.address, card.unlinked]);
    expect(flags).toContainEqual([DECISION, true]);
  });

  it("draws a decision's `because` as an arrow only from a decision", () => {
    expect(registry.field("because").arrow).toBe(false);
    expect(registry.field("because").arrowFrom).toEqual(["decision"]);
    const reasons = scene.links.filter((link) => link.field === "because");
    expect(reasons.every((link) => link.fromCard.includes("/decision/"))).toBe(true);
  });
});

describe("the area badge", () => {
  it("is one stable colour per area and says layer / area", () => {
    expect(areaTone("lending")).toBe(areaTone("lending"));
    expect(areaTone("lending")).toBeLessThan(AREA_TONES);
    expect(areaToneKey("lending")).toBe(`area-${areaTone("lending")}`);
    expect(areaToneClass("lending")).toBe(`area-tone-${areaTone("lending")}`);
    expect(new Set(["a", "b", "c", "d", "lending", "reminders"].map(areaTone)).size).toBeGreaterThan(2);
    expect(areaBadgeText("product", "lending")).toBe("product / lending");
  });

  it("links to the area board", () => {
    const markup = renderToStaticMarkup(<AreaBadge layer="software" area="lending" />);
    expect(markup).toContain('href="#/board/lending"');
    expect(markup).toContain("software / lending");
    expect(markup).toContain(areaToneClass("lending"));
  });

  it("is a pill on every band of a decision card but on no other kind", () => {
    const scene = boardOf(graph, registry, doc.ontology.kinds, RECIPES, "lending", () => null);
    const decision = scene.cards.find((card) => card.address === DECISION);
    const other = scene.cards.find((card) => card.kind === "capability");
    if (!decision || !other) throw new Error("fixture lacks a card");
    const built = buildNoteCard(decision, measure, { wrap: 0 });
    for (const band of ["names", "map", "flow", "detail"] as const) {
      const geom = built.geoms[band];
      expect(Object.keys(geom.parts)).toContain("chip/area-badge/0");
      expect(geom.parts["chip/area-badge/0"]?.tone).toBe(areaToneKey("lending"));
      expect(geom.texts.some((text) => text.src === (band === "names" ? "lending" : "product / lending"))).toBe(true);
    }
    expect(Object.keys(built.geoms.areas.parts)).not.toContain("chip/area-badge/0");
    const plain = buildNoteCard(other, measure, { wrap: 0 });
    expect(Object.keys(plain.geoms.map.parts).some((id) => id.startsWith("chip/area-badge"))).toBe(false);
  });
});

describe("the owner card", () => {
  const snapshot: Snapshot = {
    version: doc.snapshot.version,
    inspection: doc,
    standing: { ...standing(), version: doc.snapshot.version },
    standingNote: null,
  };

  it("names the layer and area, and each chip the fields an option gives", () => {
    const card = ownerCard(DECISION, snapshot, graph);
    if (!card) throw new Error("no card");
    expect(card.layer).toBe("product");
    expect(card.options[0]?.makesTrue[0]).toMatchObject({ kind: "quantity", change: "changes", fields: ["is"] });
    const markup = renderToStaticMarkup(<OwnerCardView card={card} link />);
    expect(markup).toContain('data-area-badge="lending"');
    expect(markup).toContain("product / lending");
    expect(markup).toContain("[is]");
  });

  it("reads removal, a new entry and a set the document could not describe", () => {
    const wipe = ownerCard("product/lending/decision/fee-rounding", snapshot, graph);
    expect(wipe?.options.map((option) => option.makesTrue[0]?.change).sort()).toEqual(["changes", "removes"]);
    const added = structuredClone(doc);
    const option = added.entries.find((entry) => entry.address === `${DECISION}/option/one`);
    if (!option) throw new Error("no option");
    option.fields = { ...(option.fields as object), sets: { "product/lending/rule/new-one": { says: "New." } } };
    added.settles = [
      {
        decision: DECISION,
        option: `${DECISION}/option/one`,
        field: "sets",
        target: "product/lending/rule/new-one",
        exists: false,
        kind: "rule",
        fields: ["says"],
        removes: false,
      },
    ];
    const card = ownerCard(DECISION, { ...snapshot, inspection: added }, toGraph(added));
    expect(card?.options.find((item) => item.key === "one")?.makesTrue[0]).toMatchObject({
      change: "adds",
      kind: "rule",
      fields: ["says"],
    });
    const bare = structuredClone(added);
    bare.settles = [];
    const fallback = ownerCard(DECISION, { ...snapshot, inspection: bare }, toGraph(bare));
    expect(fallback?.options.find((item) => item.key === "one")?.makesTrue[0]).toMatchObject({
      change: "adds",
      kind: "rule",
      fields: ["says"],
    });
  });
});
