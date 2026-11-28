import { describe, expect, it } from "vitest";
import { areaOf, boardHref, cardOf, homeHref, hrefOf } from "../src/engine/model/links";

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
