import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { FIELDS } from "../src/engine/registry/fields";
import { HATS } from "../src/engine/registry/hats";
import { KINDS } from "../src/engine/registry/kinds";
import { TONES } from "../src/engine/registry/theme";
import { createRegistry, registry } from "../src/engine/registry/resolve";
import { inspection } from "./fixtures";

const data = { kinds: KINDS, fields: FIELDS, hats: HATS };

describe("registry", () => {
  it("declares a view for every kind the tool library's ontology exports", () => {
    const doc = inspection();
    expect(registry.undeclared(Object.keys(doc.ontology.kinds))).toEqual([]);
    expect(registry.undeclared(doc.entries.map((entry) => entry.kind))).toEqual([]);
  });

  it("renders an unknown kind with the default view and the no-hint mark", () => {
    const view = registry.kind("metric", { parts: [] });
    expect(view).toMatchObject({ family: "note", tone: "neutral", hint: "default" });
    expect(registry.kind("metric", { parts: ["step"] }).family).toBe("frame");
    expect(registry.kind("workflow").hint).toBe("declared");
    expect(registry.kind("constructor").hint).toBe("default");
  });

  it("adds a kind, a field role, and a hat by data only", () => {
    const extended = createRegistry({
      kinds: { ...KINDS, metric: { icon: "number", tone: "data", family: "note", rank: 37 } },
      fields: { ...FIELDS, measures: { role: "reference", arrow: true } },
      hats: [...HATS, { id: "numbers", label: "Numbers", key: "4", kinds: { metric: "card" } }],
    });
    expect(extended.kind("metric")).toMatchObject({ icon: "number", hint: "declared" });
    expect(extended.field("measures")).toMatchObject({ arrow: true, hint: "declared" });
    expect(extended.hatMode("numbers", "metric")).toBe("card");
    expect(extended.undeclared(["metric", "workflow"])).toEqual([]);
    expect(createRegistry(data).undeclared(["metric"])).toEqual(["metric"]);
  });

  it("opens a kind a hat does not list as a quick look", () => {
    expect(registry.hatMode("business", "goal")).toBe("card");
    expect(registry.hatMode("business", "handler")).toBe("hidden");
    expect(registry.hatMode("business", "metric")).toBe("quicklook");
    expect(registry.hatMode("build", "handler")).toBe("card");
    expect(registry.hats().map((hat) => hat.key)).toEqual(["1", "2", "3", "4", "5"]);
    expect(registry.hatMode("no-such-hat", "goal")).toBe("quicklook");
  });

  it("gives an undeclared link field a labelled reference", () => {
    expect(registry.field("then")).toMatchObject({ role: "flow.next", hint: "declared" });
    expect(registry.field("measures")).toEqual({ role: "reference", arrow: false, hint: "default" });
  });

  it("gives every tone a colour in the theme, a variable of its own and no literal beside it", () => {
    const css = readFileSync(new URL("../src/ui/theme.css", import.meta.url), "utf8");
    for (const tone of TONES) expect(css).toMatch(new RegExp(`--color-tone-${tone}: var\\(--[a-z-]+\\);`));
    expect(Object.values(KINDS).filter((view) => !(TONES as readonly string[]).includes(view.tone))).toEqual([]);
  });

  it("keeps the registry to presentation keys", () => {
    for (const view of Object.values(KINDS)) {
      expect(Object.keys(view).sort()).toEqual(["family", "icon", "rank", "tone"]);
    }
  });
});
