// The deck of one sitting, as plain data and pure steps: the waiting decisions in the order they were first seen, where the
// owner stands, what was answered in this sitting (in order, so the last one can be reopened). Nothing here writes anything.

export interface Recorded {
  readonly option: string;
  readonly said: string;
}

export interface Deck {
  readonly order: readonly string[];
  readonly index: number;
  readonly done: Readonly<Record<string, Recorded>>;
  /** The decisions answered in this sitting, oldest first; the last is the one undo reopens. */
  readonly log: readonly string[];
}

export const startDeck = (addresses: readonly string[]): Deck => ({ order: addresses, index: 0, done: {}, log: [] });

/** Waiting decisions that appeared after the deck started join its end; none is ever dropped (an answered one stays). */
export function syncDeck(deck: Deck, addresses: readonly string[]): Deck {
  const known = new Set(deck.order);
  const fresh = addresses.filter((address) => !known.has(address));
  return fresh.length === 0 ? deck : { ...deck, order: [...deck.order, ...fresh] };
}

export const currentOf = (deck: Deck): string | null => deck.order[deck.index] ?? null;

export const isDone = (deck: Deck, address: string): boolean => address in deck.done;

export function move(deck: Deck, delta: 1 | -1): Deck {
  const index = Math.min(Math.max(deck.index + delta, 0), Math.max(deck.order.length - 1, 0));
  return index === deck.index ? deck : { ...deck, index };
}

/** The deck stands on `address` (a decision of the deck); unchanged when it is not in it. */
export function jumpTo(deck: Deck, address: string): Deck {
  const index = deck.order.indexOf(address);
  return index < 0 || index === deck.index ? deck : { ...deck, index };
}

/** The index of the next decision not answered yet, looking forward from `from` and then from the start; null when none is left. */
export function nextOpen(deck: Deck, from: number): number | null {
  const count = deck.order.length;
  for (let step = 1; step <= count; step++) {
    const index = (from + step) % count;
    if (!isDone(deck, deck.order[index] ?? "")) return index;
  }
  return null;
}

/** The address `nextOpen` points at, for the "next" cue; null when nothing else is open. */
export function cueOf(deck: Deck): string | null {
  const index = nextOpen(deck, deck.index);
  return index === null || index === deck.index ? null : (deck.order[index] ?? null);
}

/** One answer recorded by the server: the deck remembers it and, when asked, steps to the next open decision. */
export function answered(deck: Deck, address: string, recorded: Recorded, advance: boolean): Deck {
  const next: Deck = {
    ...deck,
    done: { ...deck.done, [address]: recorded },
    log: [...deck.log.filter((entry) => entry !== address), address],
  };
  const to = advance ? nextOpen(next, next.index) : null;
  return to === null ? next : { ...next, index: to };
}

/** The last answer of this sitting reopened: the deck stands on it again and offers its form. */
export function undo(deck: Deck): Deck {
  const address = deck.log.at(-1);
  if (address === undefined) return deck;
  const done = Object.fromEntries(Object.entries(deck.done).filter(([key]) => key !== address));
  return { ...deck, done, log: deck.log.slice(0, -1), index: Math.max(deck.order.indexOf(address), 0) };
}

/** "Later": the decision on screen goes to the end of the deck and the next one takes its place. */
export function later(deck: Deck, toEnd: boolean): Deck {
  const address = currentOf(deck);
  if (address === null || deck.order.length < 2) return deck;
  if (!toEnd) return move(deck, 1);
  const order = [...deck.order.filter((entry) => entry !== address), address];
  return { ...deck, order, index: Math.min(deck.index, order.length - 1) };
}

export interface Progress {
  readonly position: number;
  readonly total: number;
  readonly answered: number;
  readonly open: number;
}

export function progressOf(deck: Deck): Progress {
  const count = Object.keys(deck.done).length;
  return {
    position: Math.min(deck.index + 1, deck.order.length),
    total: deck.order.length,
    answered: count,
    open: deck.order.length - count,
  };
}
