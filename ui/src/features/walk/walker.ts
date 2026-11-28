import type { Graph } from "../../engine/graph/toGraph";
import { type RowSpec, type WorkflowScene, workflowOf } from "../../engine/projections/workflow";

// Walking a workflow as a person would: a position is a step or an end of a workflow plus the stack of calling steps it
// was entered through. The window of a position is the step's words and one button per way out. Nothing is executed: a
// button only follows what the document declares (`then`, `calls`, `covers_ends`). Pure: no DOM.

export interface Position {
  /** The step or end the walk stands on. */
  readonly at: string;
  /** The calling steps that led into this workflow, the innermost last. */
  readonly stack: readonly string[];
}

export interface Way {
  readonly id: string;
  readonly kind: "choice" | "timeout" | "case" | "call" | "return" | "restart";
  readonly label: string;
  /** The condition in words, or what the way does. */
  readonly sub: string | null;
  /** Names of what this way changes, as lines (`create Loan`). */
  readonly effects: readonly string[];
  /** Where it leads; null when the document declares no target (the reason is `problem`). */
  readonly to: Position | null;
  readonly problem: string | null;
}

interface Link {
  readonly address: string;
  readonly title: string;
}

export interface Window {
  readonly at: string;
  readonly kind: "step" | "end";
  readonly title: string;
  readonly says: string | null;
  readonly workflow: Link;
  readonly actor: Link | null;
  readonly servedBy: readonly Link[];
  /** An end: success or failure. */
  readonly result: string | null;
  /** A calling step: what happens on the way back, by how the callee ends. */
  readonly after: readonly string[];
  readonly ways: readonly Way[];
}

export interface Walker {
  start(workflow: string): Position | null;
  window(position: Position): Window | null;
  /** The name of a step, end or workflow, for a breadcrumb. */
  link(address: string): Link;
  workflowOf(address: string): Link | null;
}

const last = (address: string): string => address.slice(address.lastIndexOf("/") + 1);
const humanize = (key: string): string => {
  const words = key.replace(/[-_]+/g, " ").trim();
  return words ? words.charAt(0).toUpperCase() + words.slice(1) : key;
};
const text = (value: unknown): string | null => (typeof value === "string" && value !== "" ? value : null);
const fieldsOf = (value: unknown): Record<string, unknown> =>
  typeof value === "object" && value !== null ? (value as Record<string, unknown>) : {};

export function makeWalker(graph: Graph, partsOf: (kind: string) => readonly string[]): Walker {
  const scenes = new Map<string, WorkflowScene | null>();
  const scene = (workflow: string): WorkflowScene | null => {
    if (!scenes.has(workflow)) scenes.set(workflow, workflowOf(graph, workflow, partsOf));
    return scenes.get(workflow) ?? null;
  };
  const link = (address: string): Link => {
    const node = graph.node(address);
    return { address, title: node?.title ?? humanize(node?.key ?? last(address)) };
  };
  const owner = (address: string): Link | null => {
    const parent = graph.node(address)?.parent;
    return parent && graph.node(parent) ? link(parent) : null;
  };
  const targetOf = (from: string, field: string): string | null => {
    const found = graph.out(from, field)[0]?.to;
    return found ?? null;
  };
  const start = (workflow: string): Position | null => {
    const first = scene(workflow)?.start;
    return first ? { at: `${workflow}/${first}`, stack: [] } : null;
  };
  const effectsOf = (row: RowSpec): string[] =>
    row.effects.map((effect) => [effect.op, effect.target, ...effect.lines].join(" "));

  function rowWay(row: RowSpec, where: WorkflowScene, stack: readonly string[]): Way {
    const target = where.links.find((item) => item.fromAddress === row.address)?.toAddress ?? null;
    return {
      id: row.address,
      kind: row.kind === "choice" || row.kind === "timeout" ? row.kind : "case",
      label: row.text,
      sub: row.when,
      effects: effectsOf(row),
      to: target ? { at: target, stack } : null,
      problem: target ? null : "this way leads nowhere in the document",
    };
  }

  function callWays(address: string, callee: string, stack: readonly string[]): Way[] {
    const begin = start(callee);
    return [
      {
        id: `${address}#call`,
        kind: "call",
        label: `Call ${link(callee).title}`,
        sub: graph.node(callee)?.sentence ?? null,
        effects: [],
        to: begin ? { at: begin.at, stack: [...stack, address] } : null,
        problem: begin ? null : `${link(callee).title} has no first step`,
      },
    ];
  }

  /** The case of a calling step that covers an end of its callee, else its `otherwise`. */
  function caseFor(caller: string, end: string): RowSpec | null {
    const where = owner(caller);
    const slot = where ? scene(where.address)?.slots.find((item) => item.address === caller) : undefined;
    const covers = (row: RowSpec) => graph.out(row.address, "covers_ends").some((edge) => edge.to === end);
    return slot?.rows.find(covers) ?? slot?.rows.find((row) => last(row.address) === "otherwise") ?? null;
  }

  function endWays(position: Position): Way[] {
    const caller = position.stack.at(-1);
    const begin = owner(position.at) ? start((owner(position.at) as Link).address) : null;
    if (!caller) {
      return [
        {
          id: `${position.at}#again`,
          kind: "restart",
          label: "Start again",
          sub: null,
          effects: [],
          to: begin,
          problem: begin ? null : "no first step",
        },
      ];
    }
    const row = caseFor(caller, position.at);
    const where = owner(caller);
    const next =
      row && where ? scene(where.address)?.links.find((item) => item.fromAddress === row.address) : undefined;
    return [
      {
        id: `${position.at}#return`,
        kind: "return",
        label: `Return to ${where?.title ?? "the caller"}`,
        sub: row ? row.text : null,
        effects: row ? effectsOf(row) : [],
        to: next ? { at: next.toAddress, stack: position.stack.slice(0, -1) } : null,
        problem: next ? null : "no case of the calling step covers this end",
      },
    ];
  }

  function after(address: string): string[] {
    const where = owner(address);
    const slot = where ? scene(where.address)?.slots.find((item) => item.address === address) : undefined;
    return (slot?.rows ?? []).map((row) => {
      const ends = graph.out(row.address, "covers_ends").map((edge) => link(edge.to ?? "").title);
      const to = scene(where?.address ?? "")?.links.find((item) => item.fromAddress === row.address)?.toAddress;
      return `If it ends as ${ends.length > 0 ? ends.join(" or ") : row.text}, go on to ${to ? link(to).title : "nowhere"}`;
    });
  }

  function window(position: Position): Window | null {
    const node = graph.node(position.at);
    const where = owner(position.at);
    if (!node || !where || (node.kind !== "end" && !scene(where.address)?.slots.some((s) => s.address === position.at)))
      return null;
    const fields = fieldsOf(node.fields);
    const actor = text(fields.actor);
    const base = {
      at: position.at,
      title: link(position.at).title,
      says: node.sentence,
      workflow: where,
      actor: actor ? link(actor) : null,
      servedBy: graph
        .in(position.at, "serves")
        .filter((edge) => graph.node(edge.from)?.kind === "interface")
        .map((edge) => link(edge.from)),
    };
    if (node.kind === "end") {
      return { ...base, kind: "end", result: text(fields.result), after: [], ways: endWays(position) };
    }
    const callee = targetOf(position.at, "calls");
    const slot = scene(where.address)?.slots.find((s) => s.address === position.at);
    const ways = callee
      ? callWays(position.at, callee, position.stack)
      : (slot?.rows ?? []).map((row) => rowWay(row, scene(where.address) as WorkflowScene, position.stack));
    return { ...base, kind: "step", result: null, after: callee ? after(position.at) : [], ways };
  }

  return { start, window, link, workflowOf: owner };
}
