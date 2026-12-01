import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { jumpTo, startDeck } from "../src/features/review/deck";
import { prepare, type SimilarCandidate, scorePair, similarTo, tagsOf, termsIn } from "../src/features/review/similar";
import { SimilarStrip, stripItem } from "../src/features/review/SimilarStrip";
import type { ReviewCard } from "../src/features/review/types";

// The similarity scorer (pure) and the strip it feeds: items stay apart, an open one jumps, an answered one shows the earlier
// answer, and nothing is drawn when nothing scores above the threshold.

const make = (name: string, more: Partial<SimilarCandidate> = {}): SimilarCandidate => ({
  address: `product/lending/decision/${name}`,
  area: "product/lending",
  question: `Question ${name}?`,
  context: null,
  optionLabels: [],
  sets: [],
  ...more,
});
const at = (name: string) => `product/lending/decision/${name}`;

describe("tags and terms", () => {
  it("finds bead ids, document paths and an opening note, not plain words", () => {
    expect(tagsOf("Found while fixing ogy-yy9.75 and ogy-work in docs/research/a-b.md.")).toEqual([
      "ogy-yy9.75",
      "docs/research/a-b.md",
    ]);
    expect(tagsOf("Board rendering research, 2026-11-28 (D8). More.")).toEqual(["board rendering research"]);
    expect(tagsOf("Owner, 2026-11-21: a thing")).toEqual([]);
    expect(tagsOf(null)).toEqual([]);
  });

  it("matches glossary words whole, even several words, ignoring case", () => {
    expect(termsIn("Does a Review round name the card?", ["review round", "card", "car"])).toEqual([
      "review round",
      "card",
    ]);
  });
});

describe("score", () => {
  const glossary = ["card"];

  it("counts shared settles targets, the same note and the same area, with reasons", () => {
    const pool = prepare(
      [
        make("a", { sets: ["x/rule/r", "x/rule/s"], context: "See ogy-ab1.2" }),
        make("b", { sets: ["x/rule/r", "x/rule/s"], context: "See ogy-ab1.2" }),
      ],
      glossary,
    );
    const [a, b] = pool;
    const pair = scorePair(a as (typeof pool)[number], b as (typeof pool)[number]);
    expect(pair.score).toBe(3 * 2 + 2 + 0.5);
    expect(pair.why).toEqual(["sets x/rule/r, x/rule/s", "same note ogy-ab1.2", "same area"]);
  });

  it("ranks best first, caps the list, excludes itself and the weak", () => {
    const pool = prepare(
      [
        make("a", { sets: ["t/1"] }),
        make("b", { sets: ["t/1"] }),
        make("c", { sets: ["t/1", "t/1b"] }),
        make("d", { sets: ["t/1"], area: "product/other" }),
        make("e", { sets: ["t/1"], area: "product/other" }),
        make("far", { area: "software/cli" }),
      ],
      glossary,
    );
    const found = similarTo(at("a"), pool, 2, 3);
    expect(found).toHaveLength(3);
    expect(found.map((row) => row.address)).toEqual([at("b"), at("c"), at("d")]);
    expect(found.every((row) => row.address !== at("a") && row.address !== at("far"))).toBe(true);
    expect(similarTo("nowhere", pool, 2, 3)).toEqual([]);
  });

  it("needs more than a note alone: a note in another area stays under the threshold", () => {
    const pool = prepare(
      [
        make("a", { context: "Board research, 2026-11-28 (D1)." }),
        make("b", { context: "Board research, 2026-11-28 (D2)." }),
        make("c", { context: "Board research, 2026-11-28 (D3).", area: "software/viewing" }),
      ],
      glossary,
    );
    expect(similarTo(at("a"), pool, 2, 3).map((row) => row.address)).toEqual([at("b")]);
  });

  it("drops a note carried by many decisions and a word used by many", () => {
    const many = Array.from({ length: 12 }, (_, index) =>
      make(`m${index}`, { context: "Seen in ogy-zz9 here.", question: "Does a card show?" }),
    );
    const pool = prepare(many, ["card"]);
    expect(pool.every((item) => item.tags.size === 0 && item.terms.size === 0)).toBe(true);
    expect(similarTo(at("m0"), pool, 2, 3)).toEqual([]);
  });

  it("scores rare shared words", () => {
    const filler = Array.from({ length: 60 }, (_, index) => make(`f${index}`, { area: `product/a${index}` }));
    const pool = prepare(
      [
        make("a", { question: "Is a fingerprint kept?", area: "x/one" }),
        make("b", { question: "Why a fingerprint?", area: "x/one" }),
        ...filler,
      ],
      ["fingerprint"],
    );
    const found = similarTo(at("a"), pool, 1, 3);
    expect(found).toEqual([{ address: at("b"), score: 1.5, why: ["same word: fingerprint", "same area"] }]);
  });
});

const decided = (more: Partial<ReviewCard> = {}): ReviewCard => ({
  address: at("old"),
  layer: "product",
  area: "lending",
  question: "How many tools may one member hold at once?",
  context: null,
  options: [
    { key: "three", label: "Three tools" },
    { key: "five", label: "Five tools" },
  ],
  proposal: null,
  said: null,
  waiting: false,
  chose: "five",
  ...more,
});

const draw = (items: ReturnType<typeof stripItem>[]) =>
  renderToStaticMarkup(
    <SimilarStrip items={items} badge={(item) => <span data-badge={item.area}>{item.area}</span>} onJump={() => {}} />,
  );

describe("strip", () => {
  it("shows an answered one with the option and the paraphrase, labelled as earlier", () => {
    const html = draw([stripItem(decided({ said: "Five, the workshop needs it" }), undefined, ["same area"])]);
    expect(html).toContain('data-state="answered"');
    expect(html).toContain("You answered earlier: ");
    expect(html).toContain("Five tools");
    expect(html).toContain("Five, the workshop needs it");
    expect(html).toContain('href="/decision/');
    expect(html).toContain("same area");
  });

  it("prefers what this sitting recorded, and skips a said line that repeats the label", () => {
    const item = stripItem(decided({ waiting: true, said: "old" }), { option: "three", said: "Three tools" }, []);
    expect(item.state).toBe("answered");
    expect(item.label).toBe("Three tools");
    expect(draw([item])).not.toContain("paraphrased");
  });

  it("shows an open one as a button that jumps, with no answer text", () => {
    const html = draw([stripItem(decided({ waiting: true, chose: null }), undefined, ["same area"])]);
    expect(html).toContain('data-state="open"');
    expect(html).toContain('data-part="similar-jump"');
    expect(html).not.toContain("You answered earlier");
    expect(html).toContain("Still waiting");
  });

  it("draws nothing when nothing is similar", () => {
    expect(draw([])).toBe("");
  });

  it("jumps within the deck and ignores an address that is not in it", () => {
    const deck = startDeck(["a", "b", "c"]);
    expect(jumpTo(deck, "c").index).toBe(2);
    expect(jumpTo(deck, "zzz")).toBe(deck);
    expect(jumpTo(deck, "a")).toBe(deck);
  });
});
