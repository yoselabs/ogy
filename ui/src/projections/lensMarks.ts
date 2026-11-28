import type { LensMark } from "../model/types";
import type { LensFacts, StepFact } from "./lenses";

// Which marks a lens puts on the board, from the lens facts: the same marks at every band, with parts (a step, a row) at
// Flow and Detail and one mark with a count on the card below. Pure.

export interface LensInput {
  readonly lens: string;
  /** True at Flow and Detail, where the steps and rows of a workflow exist as parts. */
  readonly parts: boolean;
  readonly shown: ReadonlySet<string>;
  readonly facts: LensFacts;
  readonly name: (address: string) => string;
  /** The workflow the One-workflow lens follows. */
  readonly workflow: string | null;
}

export const lensBase = (lens: string): string => lens.split(":")[0] as string;

const plural = (n: number, one: string, many: string): string => `${n} ${n === 1 ? one : many}`;

function coverage(input: LensInput): LensMark[] {
  const byCard = new Map<string, StepFact[]>();
  for (const step of input.facts.coverage) byCard.set(step.card, [...(byCard.get(step.card) ?? []), step]);
  return [...byCard].flatMap(([card, steps]) => {
    if (!input.shown.has(card)) return [];
    const bad = steps.filter((s) => s.carriedBy.length === 0);
    if (!input.parts) {
      return bad.length
        ? [
            {
              cls: "m-gap",
              node: card,
              part: "card",
              pill: `${bad.length} of ${steps.length} steps not carried`,
            } as LensMark,
          ]
        : [];
    }
    return steps.flatMap((step): LensMark[] => [
      {
        cls: step.carriedBy.length ? "m-ok" : "m-gap",
        node: card,
        part: step.part,
        tip: step.carriedBy.length
          ? `${input.name(step.address)} is carried`
          : `${input.name(step.address)}: nothing carries this step`,
      },
      ...step.bareRows.map(
        (row): LensMark => ({ cls: "m-gap", node: card, part: row, row: true, tip: "nothing carries this row" }),
      ),
    ]);
  });
}

function waiting(input: LensInput): LensMark[] {
  const { waiting: wait } = input.facts;
  const marks: LensMark[] = [...wait.cards]
    .filter((card) => input.shown.has(card))
    .map((card) => ({ cls: "m-wait", node: card, part: "card", pill: "waits for your answer" }));
  if (input.parts) {
    for (const step of wait.steps) {
      if (input.shown.has(step.card))
        marks.push({
          cls: "m-wait",
          node: step.card,
          part: step.part,
          tip: `${input.name(step.address)} waits for ${input.name(step.decision)}`,
        });
    }
    return marks;
  }
  for (const card of new Set(wait.steps.map((s) => s.card))) {
    const n = wait.steps.filter((s) => s.card === card).length;
    if (input.shown.has(card) && !wait.cards.has(card))
      marks.push({
        cls: "m-wait",
        node: card,
        part: "card",
        pill: `${plural(n, "step waits", "steps wait")} for an answer`,
      });
  }
  return marks;
}

function oneWorkflow(input: LensInput): LensMark[] {
  const card = input.workflow;
  if (!card || !input.shown.has(card)) return [];
  const steps = input.facts.stepsOf(card);
  const head: LensMark = {
    cls: "m-flow",
    node: card,
    part: "card",
    ...(input.parts ? {} : { pill: `${plural(steps.length, "step", "steps")} in order` }),
  };
  if (!input.parts) return [head];
  return [head, ...steps.map((step, i): LensMark => ({ cls: "m-flow", node: card, part: step.part, badge: i + 1 }))];
}

export function marksOf(input: LensInput): LensMark[] {
  const base = lensBase(input.lens);
  if (base === "coverage") return coverage(input);
  if (base === "waiting") return waiting(input);
  if (base === "workflow") return oneWorkflow(input);
  return [];
}
