import { ABSENT_TAG, isAbsent } from "../../contracts/common";
import type { EntryRecord, Inspection, PartRecord, Relation, Settle } from "../../contracts/inspection";

// The one place the inspection document becomes nodes and links. Every relation resolves here, once; a view asks the
// graph and never matches an address or a locator itself. Pure: no DOM, no fetch.

interface GraphNode {
  /** The address for an entry; `owner#field[index]` for a part, which has no address of its own. */
  readonly id: string;
  readonly kind: string;
  readonly layer: string;
  readonly area: string;
  readonly parent: string | null;
  readonly key: string | null;
  readonly title: string | null;
  readonly sentence: string | null;
  readonly part: boolean;
  /** The authored fields exactly as exported; never spread or renamed. */
  readonly fields: unknown;
}

interface GraphEdge {
  readonly from: string;
  /** null when the document could not resolve the target; `problem` says why. */
  readonly to: string | null;
  readonly problem: string | null;
  readonly field: string;
  readonly value: unknown;
}

export interface Graph {
  readonly nodes: ReadonlyMap<string, GraphNode>;
  readonly edges: readonly GraphEdge[];
  node(id: string): GraphNode | undefined;
  out(id: string, field?: string): readonly GraphEdge[];
  in(id: string, field?: string): readonly GraphEdge[];
  /** Entries and parts grouped by `layer/area` (the constitution is `constitution`) then kind. */
  count(): ReadonlyMap<string, ReadonlyMap<string, number>>;
  dangling(): readonly GraphEdge[];
  /** What the options of a decision set (every row of the inspection's `settles` for it), or one option's when given. */
  settled(decision: string, option?: string): readonly Settle[];
}

function partId(owner: string, field: string, index: number): string {
  return `${owner}#${field}[${index}]`;
}

function areaKey(layer: string, area: string): string {
  return layer === "" ? area : `${layer}/${area}`;
}

const text = (value: unknown): string | null => (typeof value === "string" ? value : null);

function entryNode(entry: EntryRecord): GraphNode {
  return {
    id: entry.address,
    kind: entry.kind,
    layer: entry.layer,
    area: entry.area,
    parent: isAbsent(entry.parent) ? null : entry.parent,
    key: entry.key,
    title: text(entry.title),
    sentence: text(entry.sentence),
    part: false,
    fields: entry.fields,
  };
}

function partNode(part: PartRecord): GraphNode {
  const { owner, field, index } = part.locator;
  return {
    id: partId(owner, field, index),
    kind: part.kind,
    layer: part.layer,
    area: part.area,
    parent: part.parent,
    key: null,
    title: text(part.title),
    sentence: text(part.sentence),
    part: true,
    fields: part.fields,
  };
}

function problem(target: Relation["target"]): string | null {
  return isAbsent(target) ? String((target as Record<string, { value: string }>)[ABSENT_TAG]?.value) : null;
}

function edgeOf(relation: Relation): GraphEdge {
  const source =
    typeof relation.source === "string"
      ? relation.source
      : partId(relation.source.owner, relation.source.field, relation.source.index);
  const to = typeof relation.target === "string" ? relation.target : null;
  return {
    from: source,
    to,
    problem: to === null ? problem(relation.target) : null,
    field: relation.field,
    value: relation.value,
  };
}

function index(edges: readonly GraphEdge[], key: (edge: GraphEdge) => string | null): Map<string, GraphEdge[]> {
  const found = new Map<string, GraphEdge[]>();
  for (const edge of edges) {
    const id = key(edge);
    if (id !== null) found.set(id, [...(found.get(id) ?? []), edge]);
  }
  return found;
}

export function toGraph(document: Inspection): Graph {
  const nodes = new Map<string, GraphNode>();
  for (const entry of document.entries) nodes.set(entry.address, entryNode(entry));
  for (const part of document.parts) {
    const node = partNode(part);
    nodes.set(node.id, node);
  }
  // `sets` is a value map on an option, not a link field: the document lists it as `settles`, and an existing target is an edge
  const settles = document.settles ?? [];
  const setEdges = settles
    .filter((row) => row.exists)
    .map(
      (row): GraphEdge => ({ from: row.option, to: row.target, problem: null, field: row.field, value: row.fields }),
    );
  const edges = [...document.relations.map(edgeOf), ...setEdges];
  const outgoing = index(edges, (edge) => edge.from);
  const incoming = index(edges, (edge) => edge.to);
  const pick = (table: Map<string, GraphEdge[]>, id: string, field?: string) =>
    (table.get(id) ?? []).filter((edge) => field === undefined || edge.field === field);
  return {
    nodes,
    edges,
    node: (id) => nodes.get(id),
    out: (id, field) => pick(outgoing, id, field),
    in: (id, field) => pick(incoming, id, field),
    settled: (decision, option) =>
      settles.filter((row) => row.decision === decision && (option === undefined || row.option === option)),
    dangling: () => edges.filter((edge) => edge.to === null || !nodes.has(edge.to)),
    count() {
      const table = new Map<string, Map<string, number>>();
      for (const node of nodes.values()) {
        const area = table.get(areaKey(node.layer, node.area)) ?? new Map<string, number>();
        area.set(node.kind, (area.get(node.kind) ?? 0) + 1);
        table.set(areaKey(node.layer, node.area), area);
      }
      return table;
    },
  };
}
