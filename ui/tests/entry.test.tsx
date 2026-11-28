// @vitest-environment happy-dom
import { cleanup, screen, within } from "@testing-library/react";
import * as v from "valibot";
import { afterEach, describe, expect, it, vi } from "vitest";
import { entrySchema } from "../src/contracts/entry";
import { renderAt } from "./support/app";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const BORROW = "/entry/product/lending/workflow/borrow";
const section = (container: HTMLElement, name: string) => {
  const found = container.querySelector<HTMLElement>(`[data-section="${name}"]`);
  if (!found) throw new Error(`no section ${name}`);
  return found;
};
const ready = () => screen.findByRole("heading", { level: 1 });

describe("the entry page", () => {
  it("says loading while the entry and the document load", () => {
    const { container } = renderAt(BORROW);
    expect(container.querySelector("main")?.getAttribute("data-state")).toBe("loading");
  });

  it("shows what the entry says, its kind and its address", async () => {
    const { container } = renderAt(BORROW);
    expect((await ready()).textContent).toBe("Borrow");
    expect(container.querySelector("main")?.getAttribute("data-address")).toBe("product/lending/workflow/borrow");
    expect(container.querySelector(".says")?.textContent).toBe("A member borrows a tool.");
  });

  it("lists every field with its meaning, and the fields it has not set", async () => {
    const { container } = renderAt(BORROW);
    await ready();
    const fields = section(container, "fields");
    const row = (name: string) => fields.querySelector<HTMLElement>(`[data-field="${name}"]`);
    expect(row("start")?.querySelector(".meaning")?.textContent).toBe("A link to step, required");
    expect(row("realizes")?.querySelector(".meaning")?.textContent).toMatch(/^Links to capability/);
    expect(row("satisfies")?.getAttribute("data-set")).toBe("true");
    expect(row("proof")?.getAttribute("data-set")).toBe("false");
    expect(row("proof")?.textContent).toContain("not set");
  });

  it("makes every address a real link to that entry's page, in fields and in mentions", async () => {
    const { container } = renderAt(BORROW);
    await ready();
    const out = section(container, "links-out");
    const realizes = within(out).getByRole("link", { name: /lend tools/i });
    expect(realizes.getAttribute("href")).toBe("#/entry/product/lending/capability/lend-tools");
    const hrefs = [...container.querySelectorAll("a")].map((a) => a.getAttribute("href") ?? "");
    expect(hrefs.length).toBeGreaterThan(5);
    expect(hrefs.every((href) => href.startsWith("#/"))).toBe(true);
    expect(container.querySelector('[data-section="fields"] a.mention')).not.toBeNull();
  });

  it("shows what links to the entry, with the field word", async () => {
    const { container } = renderAt("/entry/product/lending/capability/lend-tools");
    await ready();
    const into = section(container, "links-in");
    expect(into.querySelector('[data-field="realizes"]')?.textContent).toMatch(/Borrow/);
    expect(into.querySelector("a")?.getAttribute("href")).toMatch(/^#\/entry\/product\/lending\//);
  });

  it("follows the reasons up: what it realizes comes first", async () => {
    const { container } = renderAt(BORROW);
    await ready();
    const why = section(container, "why");
    const first = why.querySelector("li");
    expect([first?.getAttribute("data-field"), first?.getAttribute("data-depth")]).toEqual(["realizes", "1"]);
    expect(why.querySelector("a")?.getAttribute("href")).toBe("#/entry/product/lending/capability/lend-tools");
  });

  it("says where it stands: agreed with the owner's words, and not agreed with where it came from", async () => {
    const agreed = renderAt("/entry/product/lending/workflow/borrow/step/record");
    await ready();
    const standing = section(agreed.container, "standing");
    expect(standing.querySelector('[data-status="agreed"]')).not.toBeNull();
    expect(standing.textContent).toContain("Yes to the cards but the borrow step");
    cleanup();
    const plain = renderAt(BORROW);
    await ready();
    expect(section(plain.container, "standing").querySelector('[data-status="not agreed"]')).not.toBeNull();
  });

  it("says a decision is answered, with the option chosen", async () => {
    const { container } = renderAt("/entry/product/lending/decision/fee-details");
    await ready();
    const answered = section(container, "standing").querySelector('[data-status="answered"]');
    expect(answered?.textContent).toContain("option yes");
    expect(section(container, "standing").querySelector('[data-status="not agreed"]')).toBeNull();
  });

  it("names the decisions that set it, and which option was chosen", async () => {
    const { container } = renderAt("/entry/product/lending/rule/agent-decides-fee-details");
    await ready();
    const settled = section(container, "settled");
    expect([...settled.querySelectorAll("li")].map((li) => li.getAttribute("data-chosen"))).toContain("true");
    expect(settled.querySelector("a")?.getAttribute("href")).toBe("#/entry/product/lending/decision/fee-details");
  });

  it("shows proof, where it comes from and the file it is stored in", async () => {
    const { container } = renderAt(BORROW);
    await ready();
    const where = section(container, "where");
    expect(where.querySelector('[data-part="src"]')?.textContent).toContain("code:src/library/loans.py#lend");
    expect(where.querySelector('[data-part="proof"]')?.textContent).toContain("No proof recorded.");
    expect(where.querySelector('[data-part="file"] code')?.textContent).toBe("product/lending/workflow/borrow.yml");
  });

  it("offers the board and, for a workflow, the walk", async () => {
    const { container } = renderAt(BORROW);
    await ready();
    expect(container.querySelector("a.board-link")?.getAttribute("href")).toBe(
      "#/board/lending/product/lending/workflow/borrow",
    );
    expect(container.querySelector("a.walk-link")?.getAttribute("href")).toBe("#/walk/product/lending/workflow/borrow");
  });

  it("says not found, with the way home, for an address nothing has", async () => {
    const { container } = renderAt("/entry/product/lending/workflow/nothing");
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toBe("not found: product/lending/workflow/nothing");
    expect(container.querySelector("main")?.getAttribute("data-state")).toBe("not-found");
    expect(container.querySelector("a.home-link")?.getAttribute("href")).toBe("#/");
  });

  it("says what broke when the server sends an entry the contract refuses", async () => {
    renderAt(BORROW, { entry: "broken" });
    expect((await screen.findByRole("alert")).textContent).toContain("/api/entry/");
  });
});

describe("the entry contract", () => {
  it("refuses an entry with no source file", () => {
    const bad = {
      address: "a/b/c/d",
      kind: "x",
      layer: "a",
      area: "b",
      key: "d",
      sentence: null,
      title: null,
      fields: {},
      absent_fields: {},
    };
    expect(v.safeParse(entrySchema, bad).success).toBe(false);
  });
});
