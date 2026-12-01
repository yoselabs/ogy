// What the deck needs of one decision. The shape matches the owner card of `features/waiting` field for field, so the app
// layer hands a card over as it is; this slice imports no sibling (its own small types, structurally the same).

interface ReviewOption {
  readonly key: string;
  readonly label: string;
  /** How many links to the entries it removes stay behind (decision removal-cost-on-card); 0 when it removes nothing used. */
  readonly removalCost?: number;
}

export interface ReviewCard {
  readonly address: string;
  readonly layer: string;
  readonly area: string;
  readonly question: string;
  readonly context: string | null;
  readonly options: readonly ReviewOption[];
  readonly proposal: { readonly chose: string; readonly why: string | null; readonly heard: string | null } | null;
  readonly said: string | null;
  /** The key of the option its answer in force chose; null while it waits. */
  readonly chose: string | null;
  readonly waiting: boolean;
}
