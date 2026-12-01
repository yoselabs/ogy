import { SIMILAR_COUNT_CAP, SIMILAR_RARE_SHARE, SIMILAR_TAG_MAX_GROUP, SIMILAR_WEIGHTS } from "./config";

// Which decisions look alike, as pure functions (research 2026-11-28-decision-ux.md, section 3): score = 3 x shared `settles`
// targets + 2 x same source tag + 1 x rare shared glossary terms + 0.5 x same area. It only ranks; nothing is merged or answered,
// and every score comes with the reasons it was given for.

/** What the scorer reads of one decision. */
export interface SimilarCandidate {
  readonly address: string;
  /** `layer/area`. */
  readonly area: string;
  readonly question: string;
  readonly context: string | null;
  readonly optionLabels: readonly string[];
  /** The entries its options set: the targets of the inspection's `settles` rows. */
  readonly sets: readonly string[];
}

export interface Prepared {
  readonly address: string;
  readonly area: string;
  readonly sets: ReadonlySet<string>;
  readonly tags: ReadonlySet<string>;
  readonly terms: ReadonlySet<string>;
}

export interface Similar {
  readonly address: string;
  readonly score: number;
  /** Why it was grouped, in words ("sets product/x/rule/y", "same note ogy-ab1", "same word: card", "same area"). */
  readonly why: readonly string[];
}

const BEAD = /\bogy-(?=[a-z0-9.]*[0-9.])[a-z0-9]+(?:\.[0-9]+)*/g;
const DOC = /\bdocs\/[\w./-]+\.md\b/g;

// A note that opens a context: some words and a date ("Board rendering research, 2026-11-28"), not a lone "Found 2026-11-27".
const OPENING =
  /^([\p{L}][^.(:;]{3,70}?\p{L}),?\s+on\s+\d{4}-\d{2}-\d{2}|^([\p{L}][^.(:;]{3,70}?\p{L}),?\s+\d{4}-\d{2}-\d{2}/u;

/** The source notes a context names: a bead id (`ogy-yy9.75`), a document path, or its opening note. Plain words such as `ogy-work` are not tags. */
export function tagsOf(context: string | null): string[] {
  if (!context) return [];
  const opening = OPENING.exec(context);
  const note = (opening?.[1] ?? opening?.[2] ?? "").toLowerCase();
  const words = note.split(/\s+/).filter(Boolean).length;
  return [...new Set([...(context.match(BEAD) ?? []), ...(context.match(DOC) ?? []), ...(words >= 2 ? [note] : [])])];
}

const escapeWord = (word: string): string => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** The glossary words a text uses, whole words only, case-insensitive (a term may be several words: `review round`). */
export function termsIn(text: string, glossary: readonly string[]): string[] {
  return glossary.filter((word) =>
    new RegExp(`(^|[^\\p{L}\\p{N}-])${escapeWord(word)}($|[^\\p{L}\\p{N}-])`, "iu").test(text),
  );
}

/** Reads every decision once: its tags, its terms, and drops the tags and terms common enough to be noise. */
export function prepare(candidates: readonly SimilarCandidate[], glossary: readonly string[]): Prepared[] {
  const raw = candidates.map((item) => ({
    item,
    tags: tagsOf(item.context),
    terms: termsIn(`${item.question} ${item.optionLabels.join(" ")}`, glossary).map((word) => word.toLowerCase()),
  }));
  const count = (pick: (row: (typeof raw)[number]) => string[]): Map<string, number> => {
    const seen = new Map<string, number>();
    for (const row of raw) for (const key of new Set(pick(row))) seen.set(key, (seen.get(key) ?? 0) + 1);
    return seen;
  };
  const byTag = count((row) => row.tags);
  const byTerm = count((row) => row.terms);
  const rareMax = Math.max(1, Math.floor(candidates.length * SIMILAR_RARE_SHARE));
  return raw.map(({ item, tags, terms }) => ({
    address: item.address,
    area: item.area,
    sets: new Set(item.sets),
    tags: new Set(tags.filter((tag) => (byTag.get(tag) ?? 0) <= SIMILAR_TAG_MAX_GROUP)),
    terms: new Set(terms.filter((term) => (byTerm.get(term) ?? 0) <= rareMax)),
  }));
}

const shared = (a: ReadonlySet<string>, b: ReadonlySet<string>): string[] => [...a].filter((item) => b.has(item));

/** The score of `other` against `of`, with its reasons; 0 when nothing is shared. */
export function scorePair(of: Prepared, other: Prepared): Similar {
  const why: string[] = [];
  let score = 0;
  const sets = shared(of.sets, other.sets);
  if (sets.length > 0) {
    score += SIMILAR_WEIGHTS.sets * Math.min(sets.length, SIMILAR_COUNT_CAP);
    why.push(`sets ${sets.slice(0, SIMILAR_COUNT_CAP).join(", ")}`);
  }
  const tags = shared(of.tags, other.tags);
  if (tags.length > 0) {
    score += SIMILAR_WEIGHTS.tag;
    why.push(`same note ${tags[0]}`);
  }
  const terms = shared(of.terms, other.terms);
  if (terms.length > 0) {
    score += SIMILAR_WEIGHTS.term * Math.min(terms.length, SIMILAR_COUNT_CAP);
    why.push(`same word: ${terms.slice(0, SIMILAR_COUNT_CAP).join(", ")}`);
  }
  if (of.area === other.area) {
    score += SIMILAR_WEIGHTS.area;
    why.push("same area");
  }
  return { address: other.address, score, why };
}

/** The decisions most like `address` that score above `threshold`, best first (ties by address); at most `max`. Never itself. */
export function similarTo(address: string, pool: readonly Prepared[], threshold: number, max: number): Similar[] {
  const of = pool.find((item) => item.address === address);
  if (!of) return [];
  return pool
    .filter((item) => item.address !== address)
    .map((item) => scorePair(of, item))
    .filter((row) => row.score > threshold)
    .sort((a, b) => b.score - a.score || a.address.localeCompare(b.address))
    .slice(0, max);
}
