import { renderToStaticMarkup } from "react-dom/server";
import { beforeEach, describe, expect, it } from "vitest";
import { reviewHref } from "../src/engine/model/links";
import {
  answered,
  cueOf,
  currentOf,
  later,
  move,
  nextOpen,
  progressOf,
  startDeck,
  syncDeck,
  undo,
} from "../src/features/review/deck";
import { Help } from "../src/features/review/Help";
import { type KeyPress, keyAction } from "../src/features/review/keys";
import { logTiming, timingRow, timingRows } from "../src/features/review/timing";
import { CardView, emptyForm } from "../src/features/review/CardView";
import type { ReviewCard } from "../src/features/review/types";

// The review deck: its steps, its keys, its local timing log and the card it draws. None of it writes anything.

const press = (key: string, more: Partial<KeyPress> = {}): KeyPress => ({
  key,
  ctrl: false,
  meta: false,
  alt: false,
  typing: false,
  control: false,
  ...more,
});

describe("deck", () => {
  const deck = startDeck(["a", "b", "c"]);

  it("moves within its bounds and counts", () => {
    expect(move(deck, -1)).toBe(deck);
    const second = move(deck, 1);
    expect(currentOf(second)).toBe("b");
    expect(currentOf(move(move(second, 1), 1))).toBe("c");
    expect(progressOf(second)).toEqual({ position: 2, total: 3, answered: 0, open: 3 });
  });

  it("steps to the next open decision after an answer, and undo reopens the last one", () => {
    const one = answered(deck, "a", { option: "x", said: "x" }, true);
    expect(currentOf(one)).toBe("b");
    expect(progressOf(one).answered).toBe(1);
    expect(cueOf(one)).toBe("c");
    const back = undo(one);
    expect(currentOf(back)).toBe("a");
    expect(progressOf(back).answered).toBe(0);
    expect(undo(back)).toBe(back);
  });

  it("stays put after an answer when told not to advance, and says no cue when nothing else is open", () => {
    const stay = answered(deck, "a", { option: "x", said: "x" }, false);
    expect(currentOf(stay)).toBe("a");
    const all = answered(
      answered(answered(deck, "a", { option: "x", said: "x" }, true), "b", { option: "x", said: "x" }, true),
      "c",
      { option: "x", said: "x" },
      true,
    );
    expect(nextOpen(all, 2)).toBeNull();
    expect(cueOf(all)).toBeNull();
    expect(progressOf(all).open).toBe(0);
  });

  it("takes new waiting decisions at its end and never drops one", () => {
    expect(syncDeck(deck, ["a", "b"])).toBe(deck);
    expect(syncDeck(deck, ["a", "d"]).order).toEqual(["a", "b", "c", "d"]);
  });

  it("puts a decision later at the end, or just steps on", () => {
    expect(later(deck, true).order).toEqual(["b", "c", "a"]);
    expect(currentOf(later(deck, false))).toBe("b");
    expect(later(startDeck(["a"]), true)).toEqual(startDeck(["a"]));
  });
});

describe("keys", () => {
  it("maps arrows, digits, letters and Enter", () => {
    expect(keyAction(press("ArrowRight"))).toEqual({ kind: "move", delta: 1 });
    expect(keyAction(press("ArrowLeft"))).toEqual({ kind: "move", delta: -1 });
    expect(keyAction(press("2"))).toEqual({ kind: "pick", number: 2 });
    expect(keyAction(press("?"))).toEqual({ kind: "help" });
    expect(keyAction(press("U"))).toEqual({ kind: "undo" });
    expect(keyAction(press("p"))).toEqual({ kind: "proposal" });
    expect(keyAction(press("l"))).toEqual({ kind: "later" });
    expect(keyAction(press("D"))).toEqual({ kind: "details" });
    expect(keyAction(press("Enter"))).toEqual({ kind: "submit" });
    expect(keyAction(press("Escape"))).toEqual({ kind: "close" });
  });

  it("leaves text fields and controls alone, and has no key for answering everything", () => {
    expect(keyAction(press("1", { typing: true }))).toBeNull();
    expect(keyAction(press("Enter", { typing: true }))).toBeNull();
    expect(keyAction(press("Enter", { typing: true, ctrl: true }))).toEqual({ kind: "submit" });
    expect(keyAction(press("Enter", { control: true }))).toBeNull();
    expect(keyAction(press("1", { ctrl: true }))).toBeNull();
    expect(keyAction(press("a", { alt: true }))).toBeNull();
    for (const key of "abcdefghijklmnopqrstuvwxyz0".split("")) {
      expect(["undo", "proposal", "later", "details", null]).toContain(keyAction(press(key))?.kind ?? null);
    }
  });
});

describe("timing log", () => {
  beforeEach(() => {
    Reflect.deleteProperty(globalThis, "localStorage");
  });

  it("keeps rows in memory when storage is missing, and says whether the answer changed the proposal", () => {
    const row = timingRow({ decision: "d", option: "b", opened: 1000, now: 4500, proposed: "a", proposalShown: false });
    expect(row).toMatchObject({ ms: 3500, changedFromProposal: true, proposalShown: false });
    expect(
      timingRow({ decision: "d", option: "a", opened: 0, now: 5, proposed: null, proposalShown: true })
        .changedFromProposal,
    ).toBeNull();
    logTiming(row);
    expect(timingRows().at(-1)).toEqual(row);
  });

  it("survives a storage that throws", () => {
    Object.defineProperty(globalThis, "localStorage", {
      configurable: true,
      value: {
        getItem: () => {
          throw new Error("blocked");
        },
        setItem: () => {
          throw new Error("blocked");
        },
      },
    });
    const row = timingRow({ decision: "e", option: "a", opened: 0, now: 10, proposed: "a", proposalShown: true });
    expect(() => logTiming(row)).not.toThrow();
    expect(timingRows().at(-1)).toEqual(row);
  });

  it("writes to storage when it works", () => {
    const kept = new Map<string, string>();
    Object.defineProperty(globalThis, "localStorage", {
      configurable: true,
      value: { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => kept.set(k, v) },
    });
    const row = timingRow({ decision: "f", option: "a", opened: 0, now: 10, proposed: "a", proposalShown: true });
    logTiming(row);
    expect(timingRows()).toEqual([row]);
  });
});

const card: ReviewCard = {
  address: "product/lending/decision/limit",
  layer: "product",
  area: "lending",
  question: "How many tools?",
  context: "Members ask for more.",
  options: [
    { key: "three", label: "Three tools" },
    { key: "five", label: "Five tools" },
  ],
  proposal: { chose: "three", why: "Stock bears three.", heard: null },
  said: null,
  waiting: true,
  chose: null,
};

const draw = (revealed: boolean, hideProposal: boolean, open: readonly string[] = []) =>
  renderToStaticMarkup(
    <CardView
      card={card}
      form={{ ...emptyForm(revealed), open }}
      badge={<span>chip</span>}
      detail={(key) => <i data-detail={key} />}
      note={null}
      refusal={null}
      pending={false}
      onPick={() => undefined}
      onForm={() => undefined}
      onSubmit={() => undefined}
      onToggleProposal={() => undefined}
      hideProposal={hideProposal}
    />,
  );

describe("card", () => {
  it("hides the proposal behind a button, with the same fields for every option and none picked", () => {
    const page = draw(false, true);
    expect(page).toContain("Show proposal (P)");
    expect(page).not.toContain("Stock bears three.");
    expect(page).not.toContain("(proposed)");
    expect(page).not.toContain("data-detail");
    expect(page.match(/aria-expanded="false"/g)).toHaveLength(3);
    expect(page).not.toContain("checked");
    expect(page).toContain("disabled");
  });

  it("opens an option's details only when asked", () => {
    const page = draw(false, true, ["five"]);
    expect(page).toContain('data-detail="five"');
    expect(page).not.toContain('data-detail="three"');
    expect(page).toContain("Hide details");
  });

  it("shows the proposal once asked, and always when the default is flipped", () => {
    const asked = draw(true, true);
    expect(asked).toContain("Stock bears three.");
    expect(asked).toContain("Hide proposal (P)");
    expect(asked).toContain("(proposed)");
    const flipped = draw(true, false);
    expect(flipped).toContain("Stock bears three.");
    expect(flipped).not.toContain("proposal (P)");
  });

  it("lists the keys in the help and links the review", () => {
    expect(renderToStaticMarkup(<Help onClose={() => undefined} />)).toContain("undo");
    expect(reviewHref()).toBe("/review");
  });
});
