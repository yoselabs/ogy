// @vitest-environment happy-dom
import { describe, expect, it } from "vitest";
import { adoptLegacyHash } from "../src/app/providers";

describe("an old #/path URL", () => {
  it("loads as /path, with no new history entry", () => {
    window.history.replaceState(null, "", "/#/decision/product/lending/decision/x");
    const length = window.history.length;
    adoptLegacyHash();
    expect(window.location.pathname).toBe("/decision/product/lending/decision/x");
    expect(window.location.hash).toBe("");
    expect(window.history.length).toBe(length);
  });

  it("leaves a clean URL alone", () => {
    window.history.replaceState(null, "", "/review");
    adoptLegacyHash();
    expect(window.location.pathname).toBe("/review");
  });
});
