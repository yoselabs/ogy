import type { LensFacts } from "../../projections/lenses";
import type { PanelSection } from "./chrome";

// The small panel a lens opens: a short list of what the lens found (steps that wait for an answer, steps nothing carries,
// one workflow's steps in order). Plain data for the chrome to render.

/** The lenses with an implementation; the others of a hat's list are refused with a visible reason. */
export const LENSES_BUILT: readonly string[] = ["coverage", "waiting", "workflow"];

interface PanelInput {
  readonly facts: LensFacts;
  readonly name: (address: string) => string;
  readonly workflow: string | null;
  readonly cardOf: (address: string) => string;
}

export function lensPanel(lens: string, input: PanelInput): { title: string; sections: PanelSection[] } {
  const { facts, name } = input;
  if (lens === "waiting") {
    return {
      title: "Waiting",
      sections: [
        {
          title: "Steps that wait for an answer",
          none: "none; the questions below hold cards, not steps",
          rows: facts.waiting.steps.map((s) => ({
            card: s.card,
            name: name(s.address),
            why: `waits for ${name(s.decision)}`,
          })),
        },
        {
          title: "Questions open",
          rows: facts.waiting.decisions.map((d) => ({ card: input.cardOf(d), name: name(d) })),
        },
      ],
    };
  }
  if (lens === "coverage") {
    const bad = facts.coverage.filter((s) => s.carriedBy.length === 0);
    return {
      title: "Coverage",
      sections: [
        {
          title: `Steps nothing carries (${bad.length} of ${facts.coverage.length})`,
          none: "every step is carried",
          rows: bad.map((s) => ({ card: s.card, name: `${name(s.card)} · ${name(s.address)}` })),
        },
      ],
    };
  }
  const steps = input.workflow ? facts.stepsOf(input.workflow) : [];
  return {
    title: "One workflow",
    sections: [
      {
        title: `${input.workflow ? name(input.workflow) : "no workflow"}, in order`,
        rows: steps.map((s, i) => ({
          card: s.card,
          name: `${i + 1}. ${name(s.address)}`,
          why: s.carriedBy.length ? `carried by ${s.carriedBy.map(name).join(", ")}` : "nothing carries it",
        })),
      },
    ],
  };
}
