import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Router } from "wouter";
import { Routes } from "../src/app/routes";
import type { Snapshot } from "../src/contracts/snapshot";
import { toGraph } from "../src/engine/graph/toGraph";
import { hrefOf } from "../src/engine/model/links";
import { NotFound } from "../src/features/links/NotFound";
import { OverviewView } from "../src/features/overview/OverviewPage";
import { inspection, standing } from "./fixtures";

// The pages as static markup (react-dom/server in node): what a check in the browser reads is in the markup, the way it is
// read there (data attributes, real links, the words of the not-found line).

const document = inspection();
const snapshot = (withStanding: boolean): Snapshot => ({
  version: document.snapshot.version,
  inspection: document,
  standing: withStanding ? { ...standing(), version: document.snapshot.version } : null,
  standingNote: withStanding ? null : "standing unavailable: HTTP 400",
});
const attribute = (markup: string, name: string): string[] =>
  [...markup.matchAll(new RegExp(`${name}="([^"]*)"`, "g"))].map((found) => found[1] ?? "");

describe("overview", () => {
  const graph = toGraph(document);
  const markup = renderToStaticMarkup(<OverviewView snapshot={snapshot(true)} graph={graph} error={null} />);

  it("says the node count of the document and every area adds up to it", () => {
    expect(attribute(markup, "data-nodes")).toEqual([String(document.entries.length + document.parts.length)]);
    const total = attribute(markup, "data-total").map(Number);
    const kinds = attribute(markup, "data-count").map(Number);
    const sum = (rows: number[]) => rows.reduce((a, b) => a + b, 0);
    expect(sum(total)).toBe(sum(kinds));
    expect(sum(total)).toBe(document.entries.length + document.parts.length);
    expect(markup).toContain('data-state="ready"');
  });

  it("shows the standing totals and each area's waiting and owed counts", () => {
    expect(attribute(markup, "data-total-name")).toEqual(Object.keys(standing().totals));
    expect(markup).toContain("data-waiting=");
    expect(markup).toContain("data-owed=");
  });

  it("links only inside the app, never to a board that has no card", () => {
    const hrefs = attribute(markup, "href");
    expect(hrefs.length).toBeGreaterThan(0);
    expect(hrefs.every((href) => href.startsWith("#/"))).toBe(true);
    expect(hrefs.some((href) => href.includes("/shared"))).toBe(false);
    expect(hrefs).toContain("#/board/%2A");
  });

  it("says why the standing facts are missing instead of showing zeroes", () => {
    const without = renderToStaticMarkup(<OverviewView snapshot={snapshot(false)} graph={graph} error={null} />);
    expect(without).toContain('data-standing="unavailable"');
    expect(without).toContain("standing unavailable: HTTP 400");
    expect(without).not.toContain("data-total-name");
  });
});

describe("routes", () => {
  const at = (path: string) =>
    renderToStaticMarkup(
      <Router ssrPath={path}>
        <Routes />
      </Router>,
    );

  it("says not found with the way home for an address or route nothing opens", () => {
    const markup = at("/garbage/route");
    expect(markup).toContain("not found: /garbage/route");
    expect(markup).toMatch(/class="[^"]*\bhome-link"/);
    expect(markup).toContain('href="#/"');
  });

  it("opens the overview, a board and a flow while the document loads", () => {
    for (const path of ["/", "/board/lending", `/board/lending/${document.entries[0]?.address}`, "/flow/x/y"]) {
      expect(at(path)).toContain('data-state="loading"');
    }
  });

  it("builds the link of an entry from the area that owns it", () => {
    const entry = document.entries.find((item) => item.address.startsWith("product/lending/workflow/"));
    expect(hrefOf(entry?.address ?? "")).toMatch(/^#\/board\/lending\/product\/lending\/workflow\//);
  });

  it("names the thing that was not found", () => {
    const markup = renderToStaticMarkup(<NotFound what="not found: product/x/y" />);
    expect(markup).toContain('role="alert"');
    expect(markup).toContain("not found: product/x/y");
  });
});
