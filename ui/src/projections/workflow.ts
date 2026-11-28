import type { Graph } from "../graph/toGraph";

// A workflow as the flow band draws it: slots (steps, ends), the rows inside a step, and the `then` links between them.
// Pure: no DOM, no kind or field literal beyond the two the flow recipe is about (`then` and the slot kinds from the ontology).

interface RowSpec {
  /** Part id: the address minus the card address and its slash, e.g. `step/ask/choice/borrow`. */
  readonly id: string;
  readonly address: string;
  readonly text: string;
}

export interface SlotSpec {
  readonly id: string;
  readonly address: string;
  readonly kind: string;
  readonly title: string;
  readonly says: string | null;
  /** The result of an end ("success" or "failure"): a chip under the sentence. */
  readonly chip: string | null;
  readonly rows: readonly RowSpec[];
}

export interface LinkSpec {
  readonly id: string;
  readonly field: string;
  readonly fromAddress: string;
  readonly toAddress: string;
  readonly fromPart: string;
  readonly toPart: string;
}

export interface WorkflowScene {
  readonly address: string;
  readonly title: string;
  readonly says: string | null;
  readonly start: string | null;
  readonly slots: readonly SlotSpec[];
  readonly links: readonly LinkSpec[];
}

/** What the ontology says about a kind: its part kinds. A slot kind is a part of the card; a row kind a part of a slot. */
export type PartsOf = (kind: string) => readonly string[];

const FLOW_FIELD = "then";

const humanize = (key: string): string => {
  const words = key.replace(/[-_]+/g, " ").trim();
  return words ? words.charAt(0).toUpperCase() + words.slice(1) : key;
};

const last = (address: string): string => address.slice(address.lastIndexOf("/") + 1);
const fieldsOf = (value: unknown): Record<string, unknown> =>
  typeof value === "object" && value !== null ? (value as Record<string, unknown>) : {};
const textOf = (value: unknown): string | null => (typeof value === "string" && value !== "" ? value : null);

function rowText(kind: string, address: string, fields: Record<string, unknown>): string {
  const label = textOf(fields.label);
  if (label) return label;
  const when = fieldsOf(fields.when);
  const condition = textOf(when.text);
  if (condition) return condition;
  const after = textOf(fields.after);
  if (after) return `${humanize(kind)} after ${humanize(last(after)).toLowerCase()}`;
  return humanize(last(address));
}

export function workflowOf(graph: Graph, address: string, partsOf: PartsOf): WorkflowScene | null {
  const card = graph.node(address);
  if (!card || card.part) return null;
  const children = (owner: string, kinds?: readonly string[]) =>
    [...graph.nodes.values()].filter(
      (node) => !node.part && node.parent === owner && (kinds === undefined || kinds.includes(node.kind)),
    );
  const cut = (id: string) => id.slice(address.length + 1);
  // The lowest `order` first, the row keyed `otherwise` last: the order a reader tries the conditions in.
  const rank = (row: string): number => {
    const order = fieldsOf(graph.node(row)?.fields).order;
    return typeof order === "number" ? order : last(row) === "otherwise" ? 998 : 0;
  };
  const slots: SlotSpec[] = children(address, partsOf(card.kind)).map((node) => {
    const fields = fieldsOf(node.fields);
    const rows = children(node.id).map((row) => ({
      id: cut(row.id),
      address: row.id,
      text: rowText(row.kind, row.id, fieldsOf(row.fields)),
    }));
    return {
      id: cut(node.id),
      address: node.id,
      kind: node.kind,
      title: node.title ?? humanize(last(node.id)),
      says: node.sentence,
      chip: textOf(fields.result),
      rows: rows.sort((a, b) => rank(a.address) - rank(b.address) || a.address.localeCompare(b.address)),
    };
  });
  const inside = (id: string | null): id is string => typeof id === "string" && id.startsWith(`${address}/`);
  const partOf = (id: string): string => {
    const slot = slots.find((item) => id === item.address || id.startsWith(`${item.address}/`));
    return slot ? cut(id) : "";
  };
  const found = graph.edges
    .filter(
      (edge) =>
        edge.field === FLOW_FIELD && inside(edge.from) && inside(edge.to) && partOf(edge.from) && partOf(edge.to),
    )
    .sort((a, b) => a.from.localeCompare(b.from) || (a.to ?? "").localeCompare(b.to ?? ""));
  const start = textOf(fieldsOf(card.fields).start);
  return {
    address,
    title: card.title ?? humanize(card.key ?? last(address)),
    says: card.sentence,
    start: start ? `step/${start}` : null,
    slots,
    links: found.map((edge, i) => ({
      id: `e${String(i).padStart(3, "0")}`,
      field: edge.field,
      fromAddress: edge.from,
      toAddress: edge.to as string,
      fromPart: cut(edge.from),
      toPart: cut(edge.to as string),
    })),
  };
}
