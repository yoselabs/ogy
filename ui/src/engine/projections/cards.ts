import type { Graph } from "../graph/toGraph";
import type { Registry } from "../registry/resolve";
import type { Recipe } from "../registry/types";

// The cards of one area and the links between them, as the board draws them. Pure: it reads the graph and the registry
// (kinds, fields, recipes) and answers plain data; the geometry recipes read only the answer.

interface CardLine {
  readonly word: string | null;
  readonly text: string;
}

export interface CardScene {
  readonly address: string;
  readonly kind: string;
  readonly layer: string;
  readonly area: string;
  readonly title: string;
  readonly says: string | null;
  readonly icon: string;
  readonly tone: string;
  /** `no view hint` when the registry has no row for the kind. */
  readonly hint: "declared" | "default";
  /** A lifecycle word from the standing facts ("waiting", "changed", "unagreed"), or null. */
  readonly status: string | null;
  /** A decision that no link of the model touches (an arrow, a citation, a delegation): it floats, and the board says so. */
  readonly unlinked: boolean;
  /** The lines of each band, cumulative: Flow holds Map's, Detail holds Flow's. */
  readonly lines: {
    readonly map: readonly CardLine[];
    readonly flow: readonly CardLine[];
    readonly detail: readonly CardLine[];
  };
}

interface BoardLink {
  readonly id: string;
  readonly field: string;
  readonly tone: string;
  readonly fromAddress: string;
  readonly toAddress: string;
  readonly fromCard: string;
  readonly toCard: string;
}

/** Every link of the model that touches a card of the area, whatever its field: what the hats sort into arrows, chips and quick-look lines. */
export interface ModelLink {
  /** `from>field>to` with true addresses (a part's link is its owner's). */
  readonly key: string;
  readonly field: string;
  readonly fromAddress: string;
  readonly toAddress: string;
  /** The card each end belongs to, or null when that end is no card of this area (a term, another area). */
  readonly fromCard: string | null;
  readonly toCard: string | null;
}

export interface BoardScene {
  readonly area: string;
  readonly cards: readonly CardScene[];
  readonly links: readonly BoardLink[];
  readonly allLinks: readonly ModelLink[];
  /** The layers that hold cards, in the order they stack (product above software). */
  readonly layers: readonly string[];
}

export type StatusOf = (address: string) => string | null;

const humanize = (key: string): string => {
  const words = key.replace(/[-_]+/g, " ").trim();
  return words ? words.charAt(0).toUpperCase() + words.slice(1) : key;
};

const last = (address: string): string => address.slice(address.lastIndexOf("/") + 1);
const fieldsOf = (value: unknown): Record<string, unknown> =>
  typeof value === "object" && value !== null ? (value as Record<string, unknown>) : {};

/** The area name of the stress board: every card of every area (not the constitution) in one world. */
export const EVERY_AREA = "*";

/** Kinds that are never a card of their own (CARD-SPEC section 1): an area is the frame, a term shows on hover. */
const NOT_CARDS: ReadonlySet<string> = new Set(["area", "term"]);
const SHOWN = 3;

function valueText(value: unknown): string | null {
  if (typeof value === "string" && value !== "") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  if (Array.isArray(value)) {
    const parts = value.filter((v): v is string | number => typeof v === "string" || typeof v === "number");
    return parts.length > 0 ? parts.join(", ") : null;
  }
  return null;
}

function listed(names: readonly string[]): string {
  const shown = names.slice(0, SHOWN).join(" · ");
  return names.length > SHOWN ? `${shown} +${names.length - SHOWN}` : shown;
}

export function boardOf(
  graph: Graph,
  registry: Registry,
  kinds: Readonly<Record<string, { readonly parts?: readonly string[] }>>,
  recipes: Readonly<Record<string, Recipe>>,
  area: string,
  statusOf: StatusOf,
): BoardScene {
  const nodeName = (id: string): string => {
    const node = graph.node(id);
    return node?.title ?? humanize(node?.key ?? last(id));
  };
  const topOf = (id: string): string | null => {
    let node = graph.node(id);
    for (let guard = 0; node && guard < 16; guard++) {
      if (node.parent === null) return node.id;
      node = graph.node(node.parent);
    }
    return null;
  };
  /** An entry's name for a chip: a part of a card is read with its card ("Borrow · Ask"). */
  const nameOf = (id: string): string => {
    const owner = graph.node(id)?.part ? (graph.node(id)?.parent ?? id) : id;
    const top = topOf(owner);
    return top && top !== owner ? `${nodeName(top)} · ${nodeName(owner)}` : nodeName(owner);
  };
  const entries = [...graph.nodes.values()].filter(
    (node) =>
      !node.part &&
      node.parent === null &&
      (area === EVERY_AREA ? node.area !== "constitution" : node.area === area) &&
      !NOT_CARDS.has(node.kind),
  );
  const ids = new Set(entries.map((node) => node.id));
  const itemLines = (id: string, item: string): CardLine[] => {
    const [op, ...rest] = item.split(":");
    const node = graph.node(id);
    if (!node) return [];
    if (op === "f") {
      const field = rest[0] ?? "";
      const text = valueText(fieldsOf(node.fields)[field]);
      return text ? [{ word: field, text }] : [];
    }
    const counted = op === "n";
    const [dir, name] = counted ? [rest[0], rest[1]] : [op, rest[0]];
    let names: string[] = [];
    if (dir === "out") names = graph.out(id, name).flatMap((e) => (e.to ? [nameOf(e.to)] : []));
    else if (dir === "in") names = graph.in(id, name).map((e) => nameOf(e.from));
    else if (dir === "kids")
      names = [...graph.nodes.values()]
        .filter((n) => !n.part && n.parent === id && n.kind === name)
        .map((n) => nodeName(n.id));
    if (names.length === 0) return [];
    const unique = [...new Set(names)];
    return [{ word: name ?? null, text: counted ? String(unique.length) : listed(unique) }];
  };
  const cards = entries.map((node): CardScene => {
    const view = registry.kind(node.kind, kinds[node.kind]);
    const recipe = recipes[node.kind];
    const make = (items: readonly string[]) => items.flatMap((item) => itemLines(node.id, item));
    const map = make(recipe?.map ?? []);
    const flow = [...map, ...make(recipe?.flow ?? [])];
    const detail = [...flow, ...make(recipe?.detail ?? [])];
    return {
      address: node.id,
      kind: node.kind,
      layer: node.layer,
      area: node.area,
      title: node.title ?? humanize(node.key ?? last(node.id)),
      says: node.sentence,
      icon: view.icon,
      tone: view.tone,
      hint: view.hint,
      status: statusOf(node.id),
      unlinked: false,
      lines: { map, flow, detail },
    };
  });
  const links = graph.edges
    .flatMap((edge) => {
      if (edge.to === null) return [];
      const view = registry.field(edge.field);
      const from = topOf(edge.from);
      const to = topOf(edge.to);
      const arrow = view.arrow || (view.arrowFrom?.includes(graph.node(from ?? "")?.kind ?? "") ?? false);
      if (!arrow || !from || !to || from === to || !ids.has(from) || !ids.has(to)) return [];
      const owner = graph.node(edge.from)?.part ? (graph.node(edge.from)?.parent ?? edge.from) : edge.from;
      return [
        {
          field: edge.field,
          tone: view.tone ?? "neutral",
          fromAddress: owner,
          toAddress: edge.to,
          fromCard: from,
          toCard: to,
        },
      ];
    })
    .sort(
      (a, b) =>
        a.fromAddress.localeCompare(b.fromAddress) ||
        a.field.localeCompare(b.field) ||
        a.toAddress.localeCompare(b.toAddress),
    )
    .map((link, i): BoardLink => ({ ...link, id: `e${String(i).padStart(3, "0")}` }));
  const seen = new Set<string>();
  const allLinks = graph.edges
    .flatMap((edge): ModelLink[] => {
      if (edge.to === null) return [];
      const [from, to] = [topOf(edge.from), topOf(edge.to)];
      const [fromCard, toCard] = [from && ids.has(from) ? from : null, to && ids.has(to) ? to : null];
      if (!fromCard && !toCard) return [];
      const fromAddress = graph.node(edge.from)?.part ? (graph.node(edge.from)?.parent ?? edge.from) : edge.from;
      const key = `${fromAddress}>${edge.field}>${edge.to}`;
      if (seen.has(key)) return [];
      seen.add(key);
      return [{ key, field: edge.field, fromAddress, toAddress: edge.to, fromCard, toCard }];
    })
    .sort((a, b) => a.key.localeCompare(b.key));
  const layers = ["product", "software"].filter((layer) => cards.some((card) => card.layer === layer));
  // a link from a decision to its own option (`chose`) joins it to nothing: only a link to another entry connects it
  const touched = new Set(
    allLinks.filter((link) => link.fromCard !== link.toCard).flatMap((link) => [link.fromCard, link.toCard]),
  );
  const marked = cards.map((card) =>
    card.kind === "decision" && !touched.has(card.address) ? { ...card, unlinked: true } : card,
  );
  return { area, cards: marked, links, allLinks, layers };
}
