import type { Graph } from "../graph/toGraph";

// A workflow as the flow band draws it: slots (steps, ends), the rows inside a step, and the `then` links between them.
// Pure: no DOM, no kind or field literal beyond the two the flow recipe is about (`then` and the slot kinds from the ontology).

/** What a row does to an entity: the effect's verb, the entity's name and the lines the Detail band lists under it. */
export interface EffectSpec {
  readonly op: string;
  readonly target: string;
  readonly lines: readonly string[];
}

export interface RowSpec {
  /** Part id: the address minus the card address and its slash, e.g. `step/ask/choice/borrow`. */
  readonly id: string;
  readonly address: string;
  readonly kind: string;
  /** The row as the Flow band names it: the choice's label, else the key humanized ("Owes", "Otherwise"). */
  readonly text: string;
  /** The condition in words (`when.text`), shown from Flow on as the sub line. */
  readonly when: string | null;
  /** Names of what the condition reads, as chips. */
  readonly reads: readonly string[];
  /** Names of the handlers that perform the row. */
  readonly performs: readonly string[];
  readonly effects: readonly EffectSpec[];
}

export interface SlotSpec {
  readonly id: string;
  readonly address: string;
  readonly kind: string;
  readonly title: string;
  readonly says: string | null;
  /** The result of an end ("success" or "failure"): a chip under the sentence. */
  readonly chip: string | null;
  /** The name of the actor that acts in a step. */
  readonly actor: string | null;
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
  /** Who starts it: the actor of the start step. */
  readonly starter: string | null;
  /** A lifecycle word from the standing facts, or null (set by the board; the projection leaves it null). */
  readonly status: string | null;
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
  const after = textOf(fields.after);
  if (after && kind === "timeout") return "Timeout";
  return humanize(last(address));
}

/** One effect as a badge: `create` and `write` list the values the effect sets, a `transition` names the state it ends in. */
function effectSpec(graph: Graph, fields: Record<string, unknown>, name: (id: string) => string): EffectSpec {
  const op = textOf(fields.do) ?? "write";
  const on = textOf(fields.on) ?? "";
  const target = graph.node(on);
  if ((op === "transition" || op === "move") && target) {
    const to = textOf(fieldsOf(target.fields).to);
    const entity = target.parent ? name(target.parent) : name(on);
    return { op, target: entity, lines: to ? [`State ${humanize(to)}`] : [] };
  }
  const set = fieldsOf(fields.set);
  return {
    op,
    target: name(on),
    lines: Object.entries(set).map(([key, value]) => `${humanize(key)} ${String(value)}`),
  };
}

/** Effects on one entity read as one badge: `create Loan` then its `transition` give one Loan badge with its state line. */
function mergeSameTarget(done: EffectSpec[], next: EffectSpec): EffectSpec[] {
  const at = done.findIndex((item) => item.target === next.target);
  const before = done[at];
  if (!before) return [...done, next];
  return done.map((item, i) => (i === at ? { ...before, lines: [...before.lines, ...next.lines] } : item));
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
  const name = (id: string): string => {
    const node = graph.node(id);
    return node?.title ?? humanize(node?.key ?? last(id));
  };
  const refsOf = (value: unknown): string[] => (Array.isArray(value) ? value.filter((v) => typeof v === "string") : []);
  const effectsOf = (owner: string): EffectSpec[] =>
    [...graph.nodes.values()]
      .filter((node) => node.part && node.kind === "effect" && node.parent === owner)
      .sort((a, b) => a.id.localeCompare(b.id, undefined, { numeric: true }))
      .map((node) => effectSpec(graph, fieldsOf(node.fields), name))
      .reduce<EffectSpec[]>(mergeSameTarget, []);
  const slots: SlotSpec[] = children(address, partsOf(card.kind)).map((node) => {
    const fields = fieldsOf(node.fields);
    const rows = children(node.id).map(
      (row): RowSpec => ({
        id: cut(row.id),
        address: row.id,
        kind: row.kind,
        text: rowText(row.kind, row.id, fieldsOf(row.fields)),
        when: textOf(fieldsOf(fieldsOf(row.fields).when).text),
        reads: refsOf(fieldsOf(fieldsOf(row.fields).when).reads).map(name),
        performs: graph.in(row.id, "performs").map((edge) => name(edge.from)),
        effects: effectsOf(row.id),
      }),
    );
    return {
      id: cut(node.id),
      address: node.id,
      kind: node.kind,
      title: node.title ?? humanize(last(node.id)),
      says: node.sentence,
      chip: textOf(fields.result),
      actor: textOf(fields.actor) ? name(textOf(fields.actor) as string) : null,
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
  const starter = slots.find((slot) => slot.id === `step/${start}`)?.actor ?? null;
  return {
    address,
    title: card.title ?? humanize(card.key ?? last(address)),
    says: card.sentence,
    start: start ? `step/${start}` : null,
    starter,
    status: null,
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
