import { describe, expect, it } from "vitest";
import { toGraph } from "../src/engine/graph/toGraph";
import { overview } from "../src/engine/projections/overview";
import { registry } from "../src/engine/registry/resolve";
import { inspection, standing } from "./fixtures";

describe("graph adapter", () => {
  const doc = inspection();
  const graph = toGraph(doc);

  it("keeps every entry and every part as one node", () => {
    expect(graph.nodes.size).toBe(doc.entries.length + doc.parts.length);
    expect(graph.node("constitution/principle/members-first")?.kind).toBe("principle");
  });

  it("resolves each relation once, with both ends indexed", () => {
    expect(graph.edges.length).toBe(doc.relations.length + doc.settles.filter((row) => row.exists).length);
    const edge = graph.out("product/lending/capability/lend-tools", "because")[0];
    expect(edge?.to).toBe("constitution/principle/members-first");
    expect(graph.in("constitution/principle/members-first").map((e) => e.from)).toContain(
      "product/lending/capability/lend-tools",
    );
  });

  it("names a part by its owner, field and index, and links from it", () => {
    const part = [...graph.nodes.values()].find((node) => node.part);
    expect(part?.id).toMatch(/#\w+\[\d+\]$/);
    expect(part && graph.node(part.parent ?? "")).toBeDefined();
  });

  it("reports a target the document could not resolve, with the server's reason", () => {
    const broken = structuredClone(doc);
    const first = broken.relations[0];
    if (!first) throw new Error("fixture has no relation");
    first.target = { "\u0000ogy": { type: "absent", value: "missing-entry" } };
    const dangling = toGraph(broken).dangling();
    expect(dangling).toHaveLength(1);
    expect(dangling[0]).toMatchObject({ to: null, problem: "missing-entry" });
  });

  it("counts kinds per area for the overview, constitution without a layer", () => {
    const summary = overview(
      { version: doc.snapshot.version, inspection: doc, standing: standing(), standingNote: null },
      graph,
      registry,
    );
    expect(summary.areas.map((area) => area.key)).toContain("constitution");
    expect(summary.areas.every((area) => area.total === area.kinds.reduce((sum, row) => sum + row.count, 0))).toBe(
      true,
    );
    expect(summary.areas.reduce((sum, area) => sum + area.total, 0)).toBe(graph.nodes.size);
    expect(summary.undeclared).toEqual([]);
    expect(summary.totals?.waiting).toBe(1);
  });
});
