// Emphasis: the important words of a prose line are the glossary terms. The matcher is pure (no React): it splits a text into
// plain and emphasised runs. Case does not matter; a term matches on word boundaries only (`loan` is not in `loaner`), with
// an optional plural `s`/`es` (`loans`); the longest term wins at a position, so `late fee` beats `fee`.

export interface Run {
  readonly text: string;
  readonly strong: boolean;
}

const escaped = (word: string): string => word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
// a word character on either side forbids the match (letters, digits, underscore, in any script)
const before = "(?<![\\p{L}\\p{N}_])";
const after = "(?![\\p{L}\\p{N}_])";

const cache = new WeakMap<readonly string[], RegExp | null>();

/** One regex for a list of terms (longest first), or null when there is none; built once per list. */
function matcher(terms: readonly string[]): RegExp | null {
  if (cache.has(terms)) return cache.get(terms) ?? null;
  const words = [...new Set(terms.map((term) => term.trim()).filter((term) => term !== ""))]
    .sort((a, b) => b.length - a.length)
    .map((word) => escaped(word).replace(/\s+/g, "\\s+"));
  const found = words.length === 0 ? null : new RegExp(`${before}(?:${words.join("|")})(?:e?s)?${after}`, "giu");
  cache.set(terms, found);
  return found;
}

/** The text as runs: the glossary terms in it are `strong`, the rest plain; the runs join back to the text exactly. */
export function emphasize(text: string, terms: readonly string[]): Run[] {
  const pattern = matcher(terms);
  if (!pattern || text === "") return text === "" ? [] : [{ text, strong: false }];
  const runs: Run[] = [];
  let at = 0;
  for (const hit of text.matchAll(pattern)) {
    if (hit.index > at) runs.push({ text: text.slice(at, hit.index), strong: false });
    runs.push({ text: hit[0], strong: true });
    at = hit.index + hit[0].length;
  }
  if (at < text.length) runs.push({ text: text.slice(at), strong: false });
  return runs;
}
