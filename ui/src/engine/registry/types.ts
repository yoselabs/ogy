// The registry is viewer-owned data. It holds only presentation: icon, tone, family, rank, role, hat mode.
// Meaning (what a kind is, what a field links to) stays in the ontology the server exports.

type Family = "note" | "frame" | "table" | "decision" | "row" | "chip";
export type Tone = "neutral" | "intent" | "behaviour" | "data" | "decision" | "risk" | "rule";
export type HatMode = "card" | "quicklook" | "hidden";
type FieldRole = "flow.start" | "flow.next" | "call" | "covers" | "realizes" | "effect.target" | "reference";

export interface KindView {
  readonly icon: string;
  readonly tone: Tone;
  readonly family: Family;
  readonly rank: number;
}

export interface FieldView {
  readonly role: FieldRole;
  readonly arrow: boolean;
  /** Kinds whose own links of this field are drawn as arrows though the field is not an arrow for every kind. */
  readonly arrowFrom?: readonly string[];
  readonly word?: string;
  /** The colour family of the arrow (default: neutral). */
  readonly tone?: Tone;
}

export interface Hat {
  readonly id: string;
  readonly label: string;
  readonly key: string;
  readonly kinds: Readonly<Record<string, HatMode>>;
}

/** The items a kind's card shows at Map, and what Flow and Detail add (see `recipes.ts` for the item words). */
export interface Recipe {
  readonly map: readonly string[];
  readonly flow: readonly string[];
  readonly detail: readonly string[];
}

/** A kind or field the registry does not declare still renders; `hint` says so and the page shows a mark. */
export type Hint = "declared" | "default";
export type ResolvedKind = KindView & { readonly hint: Hint };
export type ResolvedField = FieldView & { readonly hint: Hint };
