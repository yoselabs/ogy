import type { Graph } from "../graph/toGraph";
import { type PartsOf, workflowOf } from "./workflow";

// The facts a lens recolours by, computed once from the graph (never from the picture): which steps nothing carries
// (coverage), which entries wait for the owner's answer (waiting), and one workflow's steps in order with what carries
// them. A lens whose data is absent says why (`refusal`) so the page can refuse it with a visible reason. Pure.

export interface StepFact {
  /** Part id inside its card (`step/ask`). */
  readonly part: string;
  readonly address: string;
  readonly card: string;
  readonly carriedBy: readonly string[];
  /** Row part ids (cases, timeouts) inside the step that nothing carries, when some other row is carried. */
  readonly bareRows: readonly string[];
}

interface WaitingFact {
  /** The decisions that wait, and the cards that hold them or what they set. */
  readonly decisions: readonly string[];
  readonly cards: ReadonlySet<string>;
  readonly steps: readonly {
    readonly part: string;
    readonly card: string;
    readonly address: string;
    readonly decision: string;
  }[];
}

export interface LensFacts {
  readonly coverage: readonly StepFact[];
  readonly waiting: WaitingFact;
  /** The workflow cards, top to bottom as given. */
  readonly workflows: readonly string[];
  /** The steps of one workflow in order, with their carriers. */
  stepsOf(card: string): readonly StepFact[];
  /** The card that carries a step: the owner of the serving or performing entry. */
  carriers(address: string): readonly string[];
  /** Why a lens has nothing to show, or null when it has data. */
  refusal(lens: string): string | null;
}

const CARRY_FIELDS: ReadonlySet<string> = new Set(["serves", "performs"]);
const SKIP_READERS: ReadonlySet<string> = new Set(["sets", "chose", "because"]);

export function lensFacts(
  graph: Graph,
  cards: readonly string[],
  partsOf: PartsOf,
  statusOf: (address: string) => string | null,
): LensFacts {
  const carriedTo = new Map<string, string[]>();
  for (const edge of graph.edges) {
    if (edge.to === null || !CARRY_FIELDS.has(edge.field)) continue;
    carriedTo.set(edge.to, [...(carriedTo.get(edge.to) ?? []), edge.from]);
  }
  const carriers = (address: string): string[] => {
    const out = new Set<string>();
    for (const [to, from] of carriedTo)
      if (to === address || to.startsWith(`${address}/`)) for (const f of from) out.add(topOf(f));
    return [...out];
  };
  const topOf = (id: string): string => {
    let node = graph.node(id);
    for (let guard = 0; node && guard < 16 && node.parent !== null; guard++) node = graph.node(node.parent);
    return node?.id ?? id;
  };
  const workflows = cards.filter((card) => graph.node(card)?.kind === "workflow");
  const stepsOf = (card: string): StepFact[] =>
    (workflowOf(graph, card, partsOf)?.slots ?? [])
      .filter((slot) => slot.kind !== "end")
      .map((slot) => {
        const rows = slot.rows.map((row) => ({ id: row.id, by: carriers(row.address) }));
        const some = rows.some((row) => row.by.length > 0);
        return {
          part: slot.id,
          address: slot.address,
          card,
          carriedBy: carriers(slot.address),
          bareRows: some ? rows.filter((row) => row.by.length === 0).map((row) => row.id) : [],
        };
      });
  const coverage = workflows.flatMap(stepsOf);
  const decisions = [...graph.nodes.values()]
    .filter((node) => node.kind === "decision" && !node.part && statusOf(node.id) === "waiting")
    .map((node) => node.id);
  const waitCards = new Set(decisions.map(topOf));
  const steps: WaitingFact["steps"][number][] = [];
  const seen = new Set<string>();
  for (const decision of decisions) {
    const mine = (from: string) =>
      from === decision || from.startsWith(`${decision}/`) || from.startsWith(`${decision}#`);
    for (const set of graph.edges.filter((e) => e.field === "sets" && mine(e.from))) {
      if (!set.to) continue;
      waitCards.add(topOf(set.to));
      for (const reader of graph.in(set.to)) {
        if (SKIP_READERS.has(reader.field)) continue;
        let node = graph.node(reader.from);
        while (node && node.kind !== "step") node = node.parent ? graph.node(node.parent) : undefined;
        const card = node ? topOf(node.id) : null;
        if (!node || !card || seen.has(node.id)) continue;
        seen.add(node.id);
        steps.push({ part: node.id.slice(card.length + 1), card, address: node.id, decision });
      }
    }
  }
  return {
    coverage,
    waiting: { decisions, cards: waitCards, steps },
    workflows,
    stepsOf,
    carriers,
    refusal(lens) {
      if (lens === "coverage" && coverage.length === 0) return "this area has no workflow steps to cover";
      if (lens === "coverage" && carriedTo.size === 0)
        return "nothing here serves or performs a step: there is no software to compare";
      if (lens === "waiting" && decisions.length === 0) return "no decision in this area waits for an answer";
      if (lens === "workflow" && workflows.length === 0) return "this area has no workflow";
      return null;
    },
  };
}
