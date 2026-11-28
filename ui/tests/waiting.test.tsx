import { renderToStaticMarkup } from "react-dom/server";
import * as v from "valibot";
import { describe, expect, it } from "vitest";
import { answerRequestSchema, answerResponseSchema } from "../src/contracts/answer";
import type { Snapshot } from "../src/contracts/snapshot";
import { toGraph } from "../src/engine/graph/toGraph";
import { OwnerCardView } from "../src/features/waiting/OwnerCardView";
import { ownerCard, waitingCards } from "../src/features/waiting/ownerCard";
import { WaitingView } from "../src/features/waiting/WaitingPage";
import { inspection, standing } from "./fixtures";

// The owner's card: it reads alone (why, question, every option with what it makes true, the proposal) and every address
// is a real link. The answer contract refuses a blank paraphrase before anything is sent.

const document = inspection();
const snapshot: Snapshot = {
  version: document.snapshot.version,
  inspection: document,
  standing: { ...standing(), version: document.snapshot.version },
  standingNote: null,
};
const graph = toGraph(document);
const ADDRESS = "product/lending/decision/reply-wait";

describe("owner card", () => {
  it("lists every waiting decision and only those", () => {
    const cards = waitingCards(snapshot, graph);
    const rows = Object.entries(snapshot.standing?.decisions ?? {}).filter(([, row]) => row.status === "waiting");
    expect(cards.map((card) => card.address)).toEqual(rows.map(([address]) => address).sort());
    expect(cards.every((card) => card.waiting)).toBe(true);
  });

  it("carries every option with what it makes true, and the proposal", () => {
    const card = ownerCard(ADDRESS, snapshot, graph);
    expect(card?.options.map((option) => option.key)).toEqual(["two-days"]);
    expect(card?.options[0]?.makesTrue).toMatchObject([
      {
        address: "product/lending/quantity/reply-wait",
        sentence: "How long the borrow page waits for the member.",
        says: "is 2",
      },
    ]);
    expect(card?.options[0]?.reachCount).toBeGreaterThan(0);
    expect(card?.proposal).toEqual({ chose: "two-days", why: "Two days fit a weekend.", heard: null });
  });

  it("is no card for an address that is not a decision", () => {
    expect(ownerCard("product/lending/quantity/reply-wait", snapshot, graph)).toBeNull();
    expect(ownerCard("nope", snapshot, graph)).toBeNull();
  });

  it("reads alone as markup, with real links for every address", () => {
    const card = ownerCard(ADDRESS, snapshot, graph);
    if (!card) throw new Error("no card");
    const markup = renderToStaticMarkup(<OwnerCardView card={card} link />);
    expect(markup).toContain("How long does the borrow page wait for the member?");
    expect(markup).toContain('data-option="two-days"');
    expect(markup).toContain("Two days");
    expect(markup).toContain("(proposed)");
    expect(markup).toContain("Two days fit a weekend.");
    expect(markup).toContain('href="#/decision/product/lending/decision/reply-wait"');
    expect(markup).toContain('href="#/board/lending/product/lending/quantity/reply-wait"');
  });

  it("sketches what each option changes: a chip per entry and its before and after", () => {
    const card = ownerCard(ADDRESS, snapshot, graph);
    const item = card?.options[0]?.makesTrue[0];
    expect(item).toMatchObject({ change: "changes", kind: "quantity" });
    expect(item?.diff).toContainEqual({ field: "is", before: "2", after: "2" });
    if (!card) throw new Error("no card");
    const markup = renderToStaticMarkup(<OwnerCardView card={card} />);
    expect(markup).toContain('data-chip="product/lending/quantity/reply-wait"');
    expect(markup).toContain('data-change="changes"');
    expect(markup).toContain('data-part="before-after"');
  });

  it("says nothing waits when nothing does", () => {
    const none: Snapshot = {
      ...snapshot,
      standing: snapshot.standing && {
        ...snapshot.standing,
        decisions: Object.fromEntries(
          Object.entries(snapshot.standing.decisions).map(([a, r]) => [a, { ...r, status: "answered" as const }]),
        ),
      },
    };
    expect(renderToStaticMarkup(<WaitingView snapshot={none} graph={graph} error={null} />)).toContain(
      "nothing waits for you",
    );
  });
});

describe("answer contract", () => {
  const base = { decision: ADDRESS, option: "two-days", version: "v1" };

  it("refuses a blank paraphrase", () => {
    expect(v.safeParse(answerRequestSchema, { ...base, said: "   " }).success).toBe(false);
    expect(v.safeParse(answerRequestSchema, { ...base, said: " Two days " })).toMatchObject({
      output: { said: "Two days" },
    });
  });

  it("parses the server's reply", () => {
    const reply = {
      version: "v2",
      recorded: { decision: ADDRESS, option: "two-days", said: "ok", note: null },
      changed: [],
      removed: [],
    };
    expect(v.safeParse(answerResponseSchema, reply).success).toBe(true);
    expect(v.safeParse(answerResponseSchema, { ...reply, recorded: { said: "x" } }).success).toBe(false);
  });
});
