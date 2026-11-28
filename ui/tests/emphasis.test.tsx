import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Em, GlossaryProvider } from "../src/ui/em";
import { emphasize } from "../src/ui/emphasis";

// The emphasis matcher: glossary terms are the bold words of a prose line.

const strong = (text: string, terms: string[]) =>
  emphasize(text, terms)
    .filter((run) => run.strong)
    .map((run) => run.text);

describe("emphasize", () => {
  it("bolds a term whatever its case, keeping the text as written", () => {
    expect(strong("A Loan ends when the tool comes back; LOAN again.", ["loan"])).toEqual(["Loan", "LOAN"]);
  });

  it("matches on word boundaries only", () => {
    expect(strong("The loaner, the unloan and loan_x stay plain.", ["loan"])).toEqual([]);
    expect(strong("(loan), loan. loan-ed", ["loan"])).toEqual(["loan", "loan", "loan"]);
  });

  it("takes a plural", () => {
    expect(strong("Two loans and a fees.", ["loan", "fee"])).toEqual(["loans", "fees"]);
  });

  it("prefers the longest term at a position and handles many-word terms", () => {
    expect(strong("The late fee is a fee.", ["fee", "late fee"])).toEqual(["late fee", "fee"]);
    expect(strong("a late   fee", ["late fee"])).toEqual(["late   fee"]);
  });

  it("escapes regex characters in a term", () => {
    expect(strong("Use c++ (or a.b) here, not axb.", ["c++", "a.b"])).toEqual(["c++", "a.b"]);
  });

  it("joins back to the text exactly, and is plain with no terms or no text", () => {
    const text = "Borrow a tool; the loan starts.";
    expect(
      emphasize(text, ["tool", "loan"])
        .map((run) => run.text)
        .join(""),
    ).toBe(text);
    expect(emphasize(text, [])).toEqual([{ text, strong: false }]);
    expect(emphasize("", ["tool"])).toEqual([]);
    expect(strong("anything", ["", "  "])).toEqual([]);
  });

  it("handles words outside Latin letters", () => {
    expect(strong("Заём и заёмщик", ["заём"])).toEqual(["Заём"]);
  });
});

describe("Em", () => {
  it("draws a term in <strong> inside a glossary, plain text outside one", () => {
    const inside = renderToStaticMarkup(
      <GlossaryProvider terms={["loan"]}>
        <Em>A loan ends.</Em>
      </GlossaryProvider>,
    );
    expect(inside).toContain("<strong");
    expect(inside).toContain(">loan</strong>");
    expect(renderToStaticMarkup(<Em>A loan ends.</Em>)).toBe("A loan ends.");
  });
});
