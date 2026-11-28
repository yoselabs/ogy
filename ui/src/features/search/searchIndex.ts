import MiniSearch from "minisearch";
import type { Graph } from "../../engine/graph/toGraph";
import { areaOf } from "../../engine/model/links";
import { registry } from "../../engine/registry/resolve";

// The palette's index: every entry of one snapshot (its parts have no address, so they are reached through their owner),
// built once per snapshot and then asked per keystroke. The words work like `ogy find`: every word must hit, in the
// address, the kind, the sentence or the title; a word also matches by its beginning and, from five letters, with one slip.

export interface Hit {
  readonly address: string;
  readonly kind: string;
  readonly area: string;
  /** The entry's title, else the last part of its address: the primary line. */
  readonly label: string;
  /** The entry's sentence, else its title: the secondary line. */
  readonly says: string;
  readonly score: number;
}

export interface Group {
  readonly kind: string;
  readonly icon: string;
  readonly tone: string;
  /** The best hits of this kind, at most PER_GROUP. */
  readonly hits: readonly Hit[];
  /** All hits of this kind. */
  readonly total: number;
}

export interface SearchIndex {
  readonly size: number;
  /** The hits of a query, best first; an empty query has none. */
  search(query: string, limit?: number): readonly Hit[];
}

interface Doc {
  readonly id: string;
  readonly kind: string;
  readonly area: string;
  readonly says: string;
  readonly title: string;
  readonly label: string;
}

const DEFAULT_LIMIT = 300;
/** Rows one kind shows; its heading says how many more matched, so one big kind never hides the others. */
const PER_GROUP = 6;

export function buildIndex(graph: Graph): SearchIndex {
  const docs: Doc[] = [];
  for (const node of graph.nodes.values()) {
    const area = areaOf(node.id);
    if (node.part || area === null) continue;
    docs.push({
      id: node.id,
      kind: node.kind,
      area,
      says: node.sentence ?? node.title ?? "",
      title: node.title ?? "",
      label: node.title ?? node.key ?? node.id.slice(node.id.lastIndexOf("/") + 1),
    });
  }
  const byId = new Map(docs.map((doc) => [doc.id, doc]));
  const engine = new MiniSearch<Doc>({
    fields: ["id", "kind", "says", "title"],
    storeFields: [],
    searchOptions: {
      prefix: true,
      fuzzy: (term) => (term.length >= 5 ? 0.2 : false),
      combineWith: "AND",
      boost: { title: 3, id: 2 },
    },
  });
  engine.addAll(docs);
  return {
    size: docs.length,
    search(query, limit = DEFAULT_LIMIT) {
      if (query.trim() === "") return [];
      const hits: Hit[] = [];
      for (const found of engine.search(query)) {
        const doc = byId.get(String(found.id));
        if (doc)
          hits.push({
            address: doc.id,
            kind: doc.kind,
            area: doc.area,
            label: doc.label,
            says: doc.says,
            score: found.score,
          });
        if (hits.length === limit) break;
      }
      return hits;
    },
  };
}

/** Hits grouped by kind (the kind's icon and tone from the registry); the group with the best hit first. */
export function groupByKind(hits: readonly Hit[]): readonly Group[] {
  const groups = new Map<string, Hit[]>();
  for (const hit of hits) {
    const list = groups.get(hit.kind);
    if (list) list.push(hit);
    else groups.set(hit.kind, [hit]);
  }
  return [...groups].map(([kind, list]) => {
    const view = registry.kind(kind);
    return { kind, icon: view.icon, tone: view.tone, hits: list.slice(0, PER_GROUP), total: list.length };
  });
}
