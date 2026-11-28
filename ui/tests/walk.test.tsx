// @vitest-environment happy-dom
import { cleanup, fireEvent, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { toGraph } from "../src/engine/graph/toGraph";
import { makeWalker } from "../src/features/walk/walker";
import { inspection } from "./fixtures";
import { renderAt } from "./support/app";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const BORROW = "/walk/product/lending/workflow/borrow";
const REMIND = "/walk/product/lending/workflow/remind";
const ready = () => screen.findByRole("heading", { level: 1 });
const press = (name: RegExp | string) => fireEvent.click(screen.getByRole("button", { name }));
const crumbs = (container: HTMLElement) => [...container.querySelectorAll(".crumb")].map((li) => li.textContent);

describe("the walk page", () => {
  it("says loading while the document loads", () => {
    const { container } = renderAt(BORROW);
    expect(container.querySelector("main")?.getAttribute("data-state")).toBe("loading");
  });

  it("opens on the first step: its words, its actor, the interface that serves it and one button per choice", async () => {
    const { container } = renderAt(BORROW);
    expect((await ready()).textContent).toBe("Walk: Borrow");
    const window = container.querySelector("[data-window]");
    expect(window?.getAttribute("data-at")).toBe("product/lending/workflow/borrow/step/ask");
    expect(container.querySelector(".says")?.textContent).toBe("The member asks for a tool.");
    expect(container.querySelector("a.actor")?.getAttribute("href")).toBe("#/entry/product/lending/actor/member");
    expect(container.querySelector(".served a")?.getAttribute("href")).toMatch(
      /^#\/entry\/product\/lending\/interface\//,
    );
    const buttons = [...container.querySelectorAll(".way button")].map((b) => b.textContent);
    expect(buttons).toEqual(expect.arrayContaining(["Borrow a tool", "Leave"]));
    expect(screen.getByRole("button", { name: /back/i }).hasAttribute("disabled")).toBe(true);
  });

  it("walks a choice to the next step, grows the breadcrumb and goes back", async () => {
    const { container } = renderAt(BORROW);
    await ready();
    press("Borrow a tool");
    expect(container.querySelector("[data-window]")?.getAttribute("data-at")).toBe(
      "product/lending/workflow/borrow/step/standing",
    );
    expect(crumbs(container)).toEqual(["Borrow:Ask", "›Standing"]);
    expect(container.querySelector("main")?.getAttribute("data-steps")).toBe("2");
    press(/back/i);
    expect(container.querySelector("[data-window]")?.getAttribute("data-at")).toBe(
      "product/lending/workflow/borrow/step/ask",
    );
    expect(crumbs(container)).toHaveLength(1);
  });

  it("links every crumb to the entry page of its step", async () => {
    const { container } = renderAt(BORROW);
    await ready();
    press("Borrow a tool");
    const hrefs = [...container.querySelectorAll(".crumb a")].map((a) => a.getAttribute("href"));
    expect(hrefs).toEqual([
      "#/entry/product/lending/workflow/borrow/step/ask",
      "#/entry/product/lending/workflow/borrow/step/standing",
    ]);
  });

  it("shows what a way changes and the condition it waits for", async () => {
    const { container } = renderAt(BORROW);
    await ready();
    press("Borrow a tool");
    press(/otherwise/i);
    const text = container.querySelector(".ways")?.textContent ?? "";
    expect(text).toContain("the member holds max-loans tools");
    expect(container.querySelector(".effects")?.textContent).toContain("create");
  });

  it("reaches an end, says how it ended and offers to start again", async () => {
    const { container } = renderAt(BORROW);
    await ready();
    press("Leave");
    const window = container.querySelector("[data-window='end']");
    expect(window?.getAttribute("data-at")).toBe("product/lending/workflow/borrow/end/left");
    expect(container.querySelector("[data-way='restart']")).not.toBeNull();
    press("Start again");
    expect(container.querySelector("[data-window]")?.getAttribute("data-at")).toBe(
      "product/lending/workflow/borrow/step/ask",
    );
    expect(container.querySelector("main")?.getAttribute("data-steps")).toBe("3");
  });

  it("hops into a called workflow, walks it, and returns to the caller by the end it reached", async () => {
    const { container } = renderAt(REMIND);
    await ready();
    expect(container.querySelector(".after")?.textContent).toContain("Sent");
    press(/call notify/i);
    const main = container.querySelector("main");
    expect(main?.getAttribute("data-depth")).toBe("1");
    expect(container.querySelector("[data-window]")?.getAttribute("data-at")).toBe(
      "product/lending/workflow/notify/step/send",
    );
    expect(crumbs(container)[1]).toContain("Notify:");
    press(/otherwise/i);
    expect(container.querySelector("[data-window='end']")?.getAttribute("data-at")).toBe(
      "product/lending/workflow/notify/end/failed",
    );
    press(/return to remind/i);
    expect(main?.getAttribute("data-depth")).toBe("0");
    expect(container.querySelector("[data-window='end']")?.getAttribute("data-at")).toBe(
      "product/lending/workflow/remind/end/done",
    );
    press(/back/i);
    expect(main?.getAttribute("data-depth")).toBe("1");
  });

  it("starts over from the first step", async () => {
    const { container } = renderAt(BORROW);
    await ready();
    press("Borrow a tool");
    press(/start over/i);
    expect(container.querySelector("main")?.getAttribute("data-steps")).toBe("1");
  });

  it("offers the workflow's page and board", async () => {
    const { container } = renderAt(BORROW);
    await ready();
    const hrefs = [...container.querySelectorAll("main > header p a")].map((a) => a.getAttribute("href"));
    expect(hrefs).toEqual([
      "#/entry/product/lending/workflow/borrow",
      "#/board/lending/product/lending/workflow/borrow",
    ]);
  });

  it("says not found, with the way home, for an address nothing has", async () => {
    const { container } = renderAt("/walk/product/lending/workflow/nothing");
    expect((await screen.findByRole("alert")).textContent).toBe("not found: product/lending/workflow/nothing");
    expect(container.querySelector("a.home-link")?.getAttribute("href")).toBe("#/");
  });

  it("says not a workflow for an entry of another kind, with the way home", async () => {
    const { container } = renderAt("/walk/product/lending/capability/lend-tools");
    expect((await screen.findByRole("alert")).textContent).toBe(
      "not a workflow: product/lending/capability/lend-tools",
    );
    expect(container.querySelector("a.home-link")).not.toBeNull();
  });
});

describe("the walker", () => {
  const graph = toGraph(inspection());
  const kinds = inspection().ontology.kinds;
  const walker = makeWalker(graph, (kind) => kinds[kind]?.parts ?? []);

  it("has no start for a workflow that is not in the document", () => {
    expect(walker.start("product/lending/workflow/nothing")).toBeNull();
  });

  it("has no window for an address that is no step or end", () => {
    expect(walker.window({ at: "product/lending/capability/lend-tools", stack: [] })).toBeNull();
  });

  it("leads every way of every workflow somewhere the document declares", () => {
    const workflows = [...graph.nodes.values()].filter((node) => node.kind === "workflow" && !node.part);
    expect(workflows.length).toBeGreaterThan(3);
    for (const workflow of workflows) {
      const begin = walker.start(workflow.id);
      expect(begin, workflow.id).not.toBeNull();
      const seen = new Set<string>();
      const queue = [begin as NonNullable<typeof begin>];
      while (queue.length > 0 && seen.size < 200) {
        const position = queue.shift() as NonNullable<typeof begin>;
        const key = `${position.at}|${position.stack.join(",")}`;
        if (seen.has(key)) continue;
        seen.add(key);
        const window = walker.window(position);
        expect(window, key).not.toBeNull();
        for (const way of window?.ways ?? []) {
          expect(way.problem, `${key} ${way.label}`).toBeNull();
          if (way.to) queue.push(way.to);
        }
      }
    }
  });
});
