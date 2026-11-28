import type { Entry } from "../../contracts/entry";
import type { Snapshot } from "../../contracts/snapshot";
import type { Graph } from "../../engine/graph/toGraph";
import { cardOf } from "../../engine/model/links";

// What the entry page says about one entry, as plain values: its status, its fields with their meaning, the chain of
// reasons, the mentions both ways, the decisions that settle it and where it is proven and stored. Pure: no DOM.

/** The link fields that answer why an entry exists, in the order a reader asks. */
const WHY_FIELDS = ["because", "realizes", "serves", "for", "satisfies", "constrains"] as const;
const WHY_DEPTH = 4;
const WHY_LIMIT = 40;

export interface Mention {
  readonly field: string;
  /** The entry the link opens: the address itself, else its nearest ancestor (an option opens its decision). */
  readonly address: string;
  readonly title: string;
  readonly kind: string | null;
  readonly sentence: string | null;
  /** Set when the address is a part of `address` (its own page is the owner's). */
  readonly part: string | null;
  /** Why the document could not resolve the target; null for a resolved link. */
  readonly problem: string | null;
}

/** A part of the entry: an entry of its own (a step) or a part with no page (an option). */
interface PartRow {
  readonly kind: string;
  readonly address: string | null;
  readonly title: string;
  readonly sentence: string | null;
}

interface WhyHop extends Mention {
  readonly depth: number;
}

interface FieldRow {
  readonly name: string;
  readonly meaning: string;
  /** The decisions the kind file cites for this field. */
  readonly because: readonly string[];
  readonly value: unknown;
  readonly set: boolean;
}

interface Settling {
  readonly decision: string;
  readonly title: string;
  readonly option: string;
  readonly chosen: boolean;
  readonly status: "waiting" | "answered";
}

interface Standing {
  /** One line: agreed, waiting, changed, or who decided it. */
  readonly words: readonly {
    readonly word: "agreed" | "answered" | "waiting" | "changed" | "not agreed" | "owed";
    readonly note: string;
  }[];
  readonly agreed: { readonly at: string; readonly said: string; readonly where: string } | null;
  readonly source: string | null;
  /** Set when the standing facts are missing, and why. */
  readonly unavailable: string | null;
}

export interface EntryFacts {
  readonly address: string;
  readonly title: string;
  readonly says: string | null;
  readonly kind: string;
  readonly kindAbout: string | null;
  readonly standing: Standing;
  readonly fields: readonly FieldRow[];
  readonly why: readonly WhyHop[];
  readonly out: readonly Mention[];
  readonly into: readonly Mention[];
  readonly parts: readonly PartRow[];
  readonly settledBy: readonly Settling[];
  readonly proof: readonly string[];
  readonly src: readonly string[];
  readonly file: string;
}

const text = (value: unknown): string | null => (typeof value === "string" && value !== "" ? value : null);
const texts = (value: unknown): string[] => (Array.isArray(value) ? value.filter((v) => typeof v === "string") : []);
const last = (address: string): string => address.slice(address.lastIndexOf("/") + 1);
const humanize = (key: string): string => {
  const words = key.replace(/[-_]+/g, " ").trim();
  return words ? words.charAt(0).toUpperCase() + words.slice(1) : key;
};

/** The name a card shows: its title, else its key spoken as words. */
function nameOf(graph: Graph, address: string): string {
  const node = graph.node(address);
  return node?.title ?? humanize(node?.key ?? last(address));
}

const MEANING: Readonly<Record<string, string>> = {
  text: "text",
  texts: "a list of texts",
  link: "a link to",
  links: "links to",
  enum: "one word of a fixed list",
  flag: "yes or no",
  expr: "an expression",
  time: "a time",
  number: "a number",
  uri: "an address of the web",
  sets: "values it sets",
  agreed: "the owner's yes, with their words",
};

interface Spec {
  readonly type: string;
  readonly to: readonly string[];
  readonly required: boolean;
  readonly because: readonly string[];
}

/** What a field is, in a line: its type, what it links to, whether the entry must have it. */
function meaningOf(spec: Spec | undefined): string {
  if (!spec) return "not declared by the kind: carried as written";
  const kind = MEANING[spec.type] ?? spec.type;
  const target = spec.to.length > 0 ? ` ${spec.to.join(" or ")}` : "";
  return `${kind[0]?.toUpperCase()}${kind.slice(1)}${target}${spec.required ? ", required" : ""}`;
}

function mentionOf(graph: Graph, field: string, address: string, problem: string | null): Mention {
  const card = graph.node(address) ? address : cardOf(address, (c) => graph.node(c) !== undefined);
  const target = card ?? address;
  const node = graph.node(target);
  const part = card && card !== address ? address : null;
  const name = node ? nameOf(graph, target) : humanize(last(address));
  return {
    field,
    address: target,
    title: part ? `${humanize(last(part))} of ${name}` : name,
    kind: node?.kind ?? null,
    sentence: node?.sentence ?? null,
    part,
    problem: node || problem === null ? problem : "no such entry",
  };
}

const ownerOf = (id: string): string => id.split("#")[0] ?? id;

function whyChain(graph: Graph, address: string): WhyHop[] {
  const seen = new Set<string>([address]);
  const hops: WhyHop[] = [];
  let frontier = [address];
  for (let depth = 1; depth <= WHY_DEPTH && frontier.length > 0 && hops.length < WHY_LIMIT; depth++) {
    const next: string[] = [];
    for (const from of frontier) {
      const node = graph.node(from);
      const edges = WHY_FIELDS.flatMap((field) => graph.out(from, field));
      const up = node?.parent && graph.node(node.parent) ? [{ field: "part of", to: node.parent, problem: null }] : [];
      for (const edge of [...up, ...edges]) {
        if (edge.to === null) continue;
        const hop = mentionOf(graph, edge.field, edge.to, edge.problem);
        if (seen.has(hop.address)) continue;
        seen.add(hop.address);
        hops.push({ ...hop, depth });
        next.push(hop.address);
      }
    }
    frontier = next;
  }
  return hops;
}

function mentions(graph: Graph, address: string): { out: Mention[]; into: Mention[] } {
  const inside = (id: string | null): boolean => id !== null && (id === address || id.startsWith(`${address}/`));
  const out = graph.edges
    .filter((edge) => ownerOf(edge.from) === address)
    .map((edge) =>
      edge.to === null
        ? {
            field: edge.field,
            address: "",
            title: edge.problem ?? "unresolved",
            kind: null,
            sentence: null,
            part: null,
            problem: edge.problem ?? "unresolved",
          }
        : mentionOf(graph, edge.field, edge.to, edge.problem),
    );
  const into = graph.edges
    .filter((edge) => inside(edge.to) && !inside(ownerOf(edge.from)))
    .map((edge) => {
      const mention = mentionOf(graph, edge.field, ownerOf(edge.from), null);
      return { ...mention, part: edge.to === address ? null : (edge.to ?? null) };
    });
  return { out, into };
}

function standingOf(address: string, fields: Entry["fields"], snapshot: Snapshot): Standing {
  const raw = fields.agreed;
  const agreed =
    typeof raw === "object" && raw !== null
      ? {
          at: text((raw as Record<string, unknown>).at) ?? "",
          said: text((raw as Record<string, unknown>).said) ?? "",
          where: text((raw as Record<string, unknown>).where) ?? "",
        }
      : null;
  const facts = snapshot.standing;
  const source = facts?.entries[address]?.source ?? null;
  const words: Standing["words"][number][] = [];
  const decision = facts?.decisions[address];
  if (decision?.status === "waiting") words.push({ word: "waiting", note: "the question has no answer yet" });
  else if (decision) {
    const chose = decision.chose ? last(decision.chose) : "";
    words.push({
      word: "answered",
      note: `${chose ? `option ${chose}` : "no option"}${decision.at ? ` on ${decision.at.slice(0, 10)}` : ""}`,
    });
  } else if (agreed) words.push({ word: "agreed", note: agreed.at ? `on ${agreed.at.slice(0, 10)}` : "" });
  else words.push({ word: "not agreed", note: source ? `from ${source}` : "" });
  if (facts?.entries[address]?.changed) words.push({ word: "changed", note: "it changed after the yes" });
  for (const owed of facts?.work.filter((item) => item.address === address) ?? [])
    words.push({ word: "owed", note: owed.text || owed.cause });
  return { words, agreed, source, unavailable: facts ? null : (snapshot.standingNote ?? "standing facts pending") };
}

function settling(snapshot: Snapshot, graph: Graph, address: string): Settling[] {
  const found: Settling[] = [];
  for (const [decision, state] of Object.entries(snapshot.standing?.decisions ?? {})) {
    for (const [option, effect] of Object.entries(state.options ?? {})) {
      if (!effect.sets.includes(address)) continue;
      found.push({
        decision,
        title: nameOf(graph, decision),
        option: last(option),
        chosen: state.chose === option,
        status: state.status,
      });
    }
  }
  return found.sort((a, b) => a.decision.localeCompare(b.decision));
}

function rows(entry: Entry, snapshot: Snapshot): FieldRow[] {
  const ontology = snapshot.inspection.ontology;
  const specs: Record<string, Spec> = { ...ontology.declared.common, ...(ontology.kinds[entry.kind]?.fields ?? {}) };
  const names = [
    ...Object.keys(entry.fields),
    ...Object.keys(entry.absent_fields).filter((name) => !(name in entry.fields)),
  ];
  return names.map((name) => ({
    name,
    meaning: meaningOf(specs[name]),
    because: specs[name]?.because ?? [],
    value: entry.fields[name],
    set: name in entry.fields,
  }));
}

export function factsOf(entry: Entry, snapshot: Snapshot, graph: Graph): EntryFacts {
  const { out, into } = mentions(graph, entry.address);
  const parts = [...graph.nodes.values()]
    .filter((node) => node.parent === entry.address)
    .map((node) => ({
      kind: node.kind,
      address: node.part ? null : node.id,
      title: node.title ?? humanize(node.key ?? last(node.id.split("#")[0] ?? node.id)),
      sentence: node.sentence,
    }));
  return {
    address: entry.address,
    title: text(entry.title) ?? humanize(entry.key),
    says: text(entry.sentence),
    kind: entry.kind,
    kindAbout: snapshot.inspection.ontology.kinds[entry.kind]?.about ?? null,
    standing: standingOf(entry.address, entry.fields, snapshot),
    fields: rows(entry, snapshot),
    why: whyChain(graph, entry.address),
    out,
    into,
    parts,
    settledBy: settling(snapshot, graph, entry.address),
    proof: texts(entry.fields.proof),
    src: texts(entry.fields.src),
    file: entry.source.path,
  };
}
