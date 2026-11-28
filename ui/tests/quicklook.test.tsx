// @vitest-environment happy-dom
import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { useBoard } from "../src/app/providers/board";
import { EMPTY_VIEW, type QuickView } from "../src/engine/views/area/view";
import { QuickLookPanel } from "../src/features/quick-look/QuickLookPanel";
import { TooltipProvider } from "../src/ui/tooltip";

// happy-dom has no Popover API; the panel only toggles it, so a no-op stands in.
Object.assign(HTMLElement.prototype, { showPopover: () => undefined, hidePopover: () => undefined });

afterEach(() => {
  cleanup();
  useBoard.setState({ view: EMPTY_VIEW, commands: null });
});

const quick = (kind: string): QuickView => ({
  address: "product/lending/workflow/borrow",
  title: "Borrow",
  band: "flow",
  kind,
  status: null,
  says: "A member borrows a tool.",
  lines: [],
  links: [],
  pinned: false,
  picture: null,
});

function open(kind: string) {
  const noop = () => undefined;
  useBoard.setState({
    view: { ...EMPTY_VIEW, quick: quick(kind) },
    commands: { quickStep: noop, quickZoom: noop, quickPin: noop, quickClose: noop } as never,
  });
  return render(
    <TooltipProvider>
      <QuickLookPanel />
    </TooltipProvider>,
  );
}

describe("the quick look", () => {
  it("links to the entry's page with Open details, a real link", () => {
    const { container } = open("workflow");
    const link = container.querySelector("a.ql-details");
    expect(link?.textContent).toBe("Open details");
    expect(link?.getAttribute("href")).toBe("#/entry/product/lending/workflow/borrow");
  });

  it("offers the walk for a workflow and only for a workflow", () => {
    const { container } = open("workflow");
    expect(container.querySelector("a.ql-walk")?.getAttribute("href")).toBe("#/walk/product/lending/workflow/borrow");
    cleanup();
    expect(open("capability").container.querySelector("a.ql-walk")).toBeNull();
  });
});
