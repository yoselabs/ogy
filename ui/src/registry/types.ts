// The registry is viewer-owned data. It holds only presentation: icon, tone, family, rank, role, hat mode.
// Meaning (what a kind is, what a field links to) stays in the ontology the server exports.

export type Family = "note" | "frame" | "table" | "decision" | "row" | "chip";
export type Tone = "neutral" | "intent" | "behaviour" | "data" | "decision" | "risk" | "rule";
export type HatMode = "card" | "quicklook" | "hidden";
export type FieldRole = "flow.start" | "flow.next" | "call" | "covers" | "realizes" | "effect.target" | "reference";

export interface KindView {
  readonly icon: string;
  readonly tone: Tone;
  readonly family: Family;
  readonly rank: number;
}

export interface FieldView {
  readonly role: FieldRole;
  readonly arrow: boolean;
  readonly word?: string;
}

export interface Hat {
  readonly id: string;
  readonly label: string;
  readonly key: string;
  readonly kinds: Readonly<Record<string, HatMode>>;
}

export interface ViewSpec {
  readonly id: string;
  readonly family: "page" | "canvas";
  readonly route: string;
  readonly fallback?: boolean;
}

/** A kind or field the registry does not declare still renders; `hint` says so and the page shows a mark. */
export type Hint = "declared" | "default";
export type ResolvedKind = KindView & { readonly hint: Hint };
export type ResolvedField = FieldView & { readonly hint: Hint };
