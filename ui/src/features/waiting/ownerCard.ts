import type { Settle } from "../../contracts/inspection";
import type { Snapshot } from "../../contracts/snapshot";
import type { Graph } from "../../engine/graph/toGraph";

// What the owner is shown of one decision, as plain data: it must read alone (owner-cards-read-alone): why it comes up,
// the question, EVERY option with what it makes true, and the proposal. Built from the entries of the inspection and the
// reach the standing facts carry; nothing here is recorded or chosen.

/** One thing an option makes true: an entry it sets (fields given) or one that must not exist after it. */
export interface MadeTrue {
  readonly address: string;
  /** The entry's own sentence, when it exists now. */
  readonly sentence: string | null;
  /** `is 2`, `exists`, or `does not exist`. */
  readonly says: string;
  /** What the option does to it: makes it (it is not there now), changes a field of it, or removes it. */
  readonly change: "adds" | "changes" | "removes";
  /** The kind of the entry (from the entry, or from the third segment of its address when it is new). */
  readonly kind: string;
  /** The names of the fields the option gives (from the inspection's `settles`; empty when it only removes the entry). */
  readonly fields: readonly string[];
  /** Field by field, now and after: `before` is null when the field is not set now, `after` null when it is removed. */
  readonly diff: readonly FieldChange[];
  /** For an entry it removes: the entries that link to it and stay (decision removal-cost-on-card); empty otherwise. */
  readonly linkedBy: readonly string[];
}

interface FieldChange {
  readonly field: string;
  readonly before: string | null;
  readonly after: string | null;
}

export interface OwnerOption {
  /** The key the answer names (`two-days`). */
  readonly key: string;
  readonly address: string;
  readonly label: string;
  readonly makesTrue: readonly MadeTrue[];
  /** The entries the set ones reach or are reached by (potentially affected), at most 50 listed. */
  readonly reach: readonly string[];
  readonly reachCount: number;
  /** How many links to the entries it removes stay behind: the said-no work its answer leaves (removal-cost-on-card). */
  readonly removalCost: number;
  readonly proposed: boolean;
}

interface Proposal {
  readonly chose: string;
  readonly why: string | null;
  readonly heard: string | null;
}

export interface OwnerCard {
  readonly address: string;
  readonly layer: string;
  readonly area: string;
  readonly title: string | null;
  readonly question: string;
  readonly context: string | null;
  readonly options: readonly OwnerOption[];
  readonly proposal: Proposal | null;
  readonly waiting: boolean;
  /** The answer in force, as the person said it (paraphrased), when the decision is answered. */
  readonly said: string | null;
  /** The key of the option the answer in force chose, when the decision is answered (from the standing facts). */
  readonly chose: string | null;
}

const record = (value: unknown): Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value) ? (value as Record<string, unknown>) : {};
const text = (value: unknown): string | null => (typeof value === "string" && value.trim() !== "" ? value : null);

/** `{is: 2, unit: "days"}` as `is 2, unit days`; null (the entry must not exist) as `does not exist`. */
function says(given: unknown): string {
  if (given === null) return "does not exist";
  const fields = Object.entries(record(given));
  if (fields.length === 0) return "exists";
  return fields
    .map(([name, value]) => `${name} ${typeof value === "string" ? value : JSON.stringify(value)}`)
    .join(", ");
}

const shown = (value: unknown): string => (typeof value === "string" ? value : JSON.stringify(value));

/** The fields the option gives against the fields the entry has now; a null set removes the whole entry. */
function diffOf(now: Record<string, unknown> | null, given: unknown): FieldChange[] {
  if (given === null) return [{ field: "entry", before: "exists", after: null }];
  const have = now ?? {};
  const rows = Object.entries(record(given)).map(([field, value]) => ({
    field,
    before: field in have ? shown(have[field]) : null,
    after: shown(value),
  }));
  return rows.length > 0 ? rows : [{ field: "entry", before: now ? "exists" : null, after: "exists" }];
}

/** What an option makes true: one row per `sets` key, its kind, existence and field names from the inspection's `settles`. */
function made(
  graph: Graph,
  sets: unknown,
  rows: readonly Settle[],
  linked: Readonly<Record<string, readonly string[]>>,
): MadeTrue[] {
  const byTarget = new Map(rows.map((row) => [row.target, row]));
  return Object.entries(record(sets)).map(([address, value]) => {
    const node = graph.node(address);
    const row = byTarget.get(address);
    const removes = row ? row.removes : value === null;
    return {
      address,
      sentence: node?.sentence ?? null,
      says: says(value),
      change: removes ? "removes" : (row ? row.exists : node !== undefined) ? "changes" : "adds",
      kind: row?.kind ?? node?.kind ?? address.split("/")[2] ?? "entry",
      fields: row?.fields ?? Object.keys(record(value)),
      diff: diffOf(node ? record(node.fields) : null, value),
      linkedBy: linked[address] ?? [],
    };
  });
}

function lastAnswer(fields: Record<string, unknown>): string | null {
  const answers = Array.isArray(fields.answers) ? fields.answers : [];
  return text(record(answers.at(-1)).said);
}

const chosenKey = (address: string | null): string | null =>
  address ? address.slice(address.lastIndexOf("/") + 1) : null;

/** The card of one decision, or null when the address is no decision of this document. */
export function ownerCard(address: string, snapshot: Snapshot, graph: Graph): OwnerCard | null {
  const node = graph.node(address);
  if (node?.kind !== "decision" || node.part) return null;
  const fields = record(node.fields);
  const reach = snapshot.standing?.decisions[address]?.options ?? {};
  const proposal = [...graph.nodes.values()].find((child) => child.parent === address && child.kind === "proposal");
  const given = proposal ? record(proposal.fields) : null;
  const chose = text(given?.chose);
  const options = [...graph.nodes.values()]
    .filter((child) => child.parent === address && child.kind === "option" && !child.part)
    .map((child): OwnerOption => {
      const key = child.key ?? child.id.slice(child.id.lastIndexOf("/") + 1);
      const own = record(child.fields);
      const touched = reach[child.id];
      const makesTrue = made(graph, own.sets, graph.settled(address, child.id), touched?.removes ?? {});
      return {
        key,
        address: child.id,
        label: text(own.label) ?? key,
        makesTrue,
        reach: touched?.reach ?? [],
        reachCount: touched?.count ?? 0,
        removalCost: makesTrue.reduce((sum, item) => sum + item.linkedBy.length, 0),
        proposed: chose === key,
      };
    });
  return {
    address,
    layer: node.layer,
    area: node.area,
    title: node.title,
    question: text(fields.question) ?? node.sentence ?? address,
    context: text(fields.context),
    options,
    proposal: given ? { chose: chose ?? "", why: text(given.why), heard: text(given.heard) } : null,
    waiting: snapshot.standing?.decisions[address]?.status === "waiting",
    said: lastAnswer(fields),
    chose: chosenKey(snapshot.standing?.decisions[address]?.chose ?? null),
  };
}

/** Every decision still waiting for the owner, by address. Empty when the standing facts are missing. */
export function waitingCards(snapshot: Snapshot, graph: Graph): OwnerCard[] {
  const rows = Object.entries(snapshot.standing?.decisions ?? {});
  return rows
    .filter(([, row]) => row.status === "waiting")
    .map(([address]) => ownerCard(address, snapshot, graph))
    .filter((card): card is OwnerCard => card !== null)
    .sort((a, b) => a.address.localeCompare(b.address));
}
