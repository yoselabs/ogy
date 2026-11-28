import { describe, expect, it } from "vitest";
import { areaOf, boardHref, cardOf, homeHref, hrefOf } from "../src/model/links";
import { VIEWS } from "../src/registry/hats";
import { routeOf } from "../src/shell/router";
import { inspection } from "./fixtures";

const BORROW = "product/lending/workflow/borrow";

describe("link construction", () => {
  it("names the area of an address, and none for the constitution or a bare layer", () => {
    expect(areaOf(BORROW)).toBe("lending");
    expect(areaOf("software/library/rule/x")).toBe("library");
    expect(areaOf("product/lending")).toBe("lending");
    expect(areaOf("constitution/principle/graph")).toBeNull();
    expect(areaOf("product")).toBeNull();
  });

  it("builds a hash link to the area board with the address after it, each segment encoded", () => {
    expect(boardHref("lending")).toBe("#/board/lending");
    expect(hrefOf(BORROW)).toBe("#/board/lending/product/lending/workflow/borrow");
    expect(hrefOf("product/lending/term/a b")).toBe("#/board/lending/product/lending/term/a%20b");
    expect(hrefOf("constitution/principle/graph")).toBe(homeHref());
  });

  it("finds the card an address is drawn as: itself, else the nearest ancestor", () => {
    const cards = new Set([BORROW]);
    expect(cardOf(BORROW, (a) => cards.has(a))).toBe(BORROW);
    expect(cardOf(`${BORROW}/step/ask`, (a) => cards.has(a))).toBe(BORROW);
    expect(cardOf("product/lending/actor/member", (a) => cards.has(a))).toBeNull();
  });
});

describe("the route table reads every link back", () => {
  it("round-trips every entry address of the tool library through its link", () => {
    for (const entry of inspection().entries) {
      const area = areaOf(entry.address);
      if (!area) continue;
      expect(routeOf(hrefOf(entry.address), VIEWS)).toEqual({ view: "board", params: [area, entry.address] });
    }
  });

  it("opens the plain board, the flow view and the overview, and says not found for the rest", () => {
    expect(routeOf(boardHref("lending"), VIEWS)).toEqual({ view: "board", params: ["lending"] });
    expect(routeOf(`#/flow/${BORROW}`, VIEWS)).toEqual({ view: "flow", params: [BORROW] });
    expect(routeOf("#/", VIEWS)).toEqual({ view: null, params: [] });
    expect(routeOf("#/nowhere/at/all", VIEWS)).toEqual({ view: null, params: [], unknown: "/nowhere/at/all" });
  });
});
