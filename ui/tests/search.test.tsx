// @vitest-environment happy-dom
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeAll, describe, expect, it } from "vitest";
import { toGraph } from "../src/engine/graph/toGraph";
import { hrefOf } from "../src/engine/model/links";
import { SearchView } from "../src/features/search/SearchPalette";
import { buildIndex, groupByKind } from "../src/features/search/searchIndex";
import { inspection } from "./fixtures";

// The palette in a DOM (happy-dom): it opens on a key, filters the loaded document, says when nothing matches and a keyboard
// choice navigates to the entry's card. The index tests need no DOM.

const graph = toGraph(inspection());
// a closed native <dialog> stays in the DOM (happy-dom does not hide it): the open one is the palette
const shown = (): Element | null => document.querySelector("dialog[open]");

beforeAll(() => {
  // cmdk reads sizes and scrolls the active row into view; happy-dom has neither
  globalThis.ResizeObserver ??= class {
    observe(): void {}
    unobserve(): void {}
    disconnect(): void {}
  };
  Element.prototype.scrollIntoView ??= () => {};
});

afterEach(() => {
  cleanup();
  window.history.replaceState(null, "", "/");
});

describe("the index", () => {
  const index = buildIndex(graph);

  it("holds the entries with an area, never a part", () => {
    expect(index.size).toBeGreaterThan(0);
    expect(index.size).toBeLessThan(graph.nodes.size);
    expect(index.search("tool").every((hit) => !hit.address.includes("#"))).toBe(true);
  });

  it("needs every word, in the address, the kind or the sentence", () => {
    const loose = index.search("tool");
    const tight = index.search("tool entity");
    expect(tight.length).toBeGreaterThan(0);
    expect(tight.length).toBeLessThanOrEqual(loose.length);
    expect(tight.every((hit) => hit.kind === "entity" || /tool/i.test(hit.address + hit.says))).toBe(true);
    expect(index.search("zzzzqqqq")).toEqual([]);
    expect(index.search("   ")).toEqual([]);
  });

  it("matches the beginning of a word and one slip in a long one", () => {
    expect(index.search("lend").length).toBeGreaterThan(0);
    expect(index.search("lendng").length).toBeGreaterThan(0);
  });

  it("groups by kind with the registry's icon and tone, best group first", () => {
    const groups = groupByKind(index.search("tool"));
    expect(new Set(groups.map((group) => group.kind)).size).toBe(groups.length);
    expect(groups[0]?.hits[0]).toEqual(index.search("tool")[0]);
    expect(groups.every((group) => group.icon !== "" && group.tone !== "")).toBe(true);
    // one big kind never hides the others: a group shows its best few and says how many matched
    expect(groups.every((group) => group.hits.length <= 6 && group.total >= group.hits.length)).toBe(true);
    expect(groups.reduce((sum, group) => sum + group.total, 0)).toBe(index.search("tool").length);
  });
});

describe("the palette", () => {
  it("opens on / and on Ctrl+K, and says what to do before a word is typed", async () => {
    const user = userEvent.setup();
    render(<SearchView graph={graph} />);
    expect(shown()).toBeNull();
    await user.keyboard("/");
    await waitFor(() => expect(shown()).not.toBeNull());
    expect(screen.getByText("Type to search every entry.")).toBeTruthy();
    await user.keyboard("{Escape}");
    await waitFor(() => expect(shown()).toBeNull());
    await user.keyboard("{Control>}k{/Control}");
    await waitFor(() => expect(shown()).not.toBeNull());
  });

  it("opens from the header button and closes on Escape (the focus return is the browser's and is read in the real-browser check)", async () => {
    const user = userEvent.setup();
    render(<SearchView graph={graph} />);
    const button = screen.getByRole("button", { name: "Search entries" });
    await user.click(button);
    await waitFor(() => expect(shown()).not.toBeNull());
    await user.keyboard("{Escape}");
    await waitFor(() => expect(shown()).toBeNull());
  });

  it("opens again at once after it closed (a late close event does not undo the reopen)", async () => {
    const user = userEvent.setup();
    render(<SearchView graph={graph} />);
    for (let round = 0; round < 3; round++) {
      await user.keyboard("{Control>}k{/Control}");
      await waitFor(() => expect(shown()).not.toBeNull());
      await user.keyboard("{Escape}");
    }
    await user.keyboard("/");
    await waitFor(() => expect(shown()).not.toBeNull());
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(shown()).not.toBeNull();
  });

  it("does not open on / while the person types in a field", async () => {
    const user = userEvent.setup();
    render(
      <>
        <input aria-label="elsewhere" />
        <SearchView graph={graph} />
      </>,
    );
    await user.click(screen.getByLabelText("elsewhere"));
    await user.keyboard("/");
    expect(shown()).toBeNull();
  });

  it("filters the document by kind groups, each result a real link with its sentence", async () => {
    const user = userEvent.setup();
    render(<SearchView graph={graph} />);
    await user.keyboard("/");
    await user.type(await screen.findByRole("combobox"), "tool");
    const links = await screen.findAllByRole("option");
    expect(links.length).toBeGreaterThan(0);
    for (const link of links) {
      const address = link.getAttribute("data-address") ?? "";
      expect(link.tagName).toBe("A");
      expect(link.getAttribute("href")).toBe(hrefOf(address));
    }
    expect(document.querySelectorAll("[cmdk-group]").length).toBeGreaterThan(0);
    expect(within(links[0] as HTMLElement).getAllByText(/./).length).toBeGreaterThanOrEqual(2);
  });

  it("says when nothing matches", async () => {
    const user = userEvent.setup();
    render(<SearchView graph={graph} />);
    await user.keyboard("/");
    await user.type(await screen.findByRole("combobox"), "zzzzqqqq");
    expect(await screen.findByText(/Nothing matches/)).toBeTruthy();
    expect(screen.queryAllByRole("option")).toHaveLength(0);
  });

  it("moves with the arrow keys and Enter opens the card of the entry on its area's board", async () => {
    const user = userEvent.setup();
    render(<SearchView graph={graph} />);
    await user.keyboard("/");
    await user.type(await screen.findByRole("combobox"), "tool");
    const options = await screen.findAllByRole("option");
    expect(options.length).toBeGreaterThan(1);
    await user.keyboard("{ArrowDown}");
    const chosen = options.find((option) => option.getAttribute("aria-selected") === "true");
    expect(chosen).toBe(options[1]);
    await user.keyboard("{Enter}");
    expect(window.location.pathname).toBe(hrefOf(chosen?.getAttribute("data-address") ?? ""));
    expect(window.location.pathname).toMatch(/^\/board\/[^/]+\/.+/);
    await waitFor(() => expect(shown()).toBeNull());
  });
});
