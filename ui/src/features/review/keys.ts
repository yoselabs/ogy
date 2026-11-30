// The key map of the deck, as a pure function of one key press. Only keys the owner presses; nothing answers by itself.
//   left / right  back / next      1..9  pick that option      p  show or hide the proposal
//   d  open or close the details of every option   u  undo the last answer        l  later                     Enter  record the picked answer (Ctrl+Enter inside a field)
//   ?  help                        Escape  close help
// There is no key that answers every decision at once.

export type KeyAction =
  | { readonly kind: "move"; readonly delta: 1 | -1 }
  | { readonly kind: "pick"; readonly number: number }
  | { readonly kind: "proposal" }
  | { readonly kind: "undo" }
  | { readonly kind: "later" }
  | { readonly kind: "details" }
  | { readonly kind: "submit" }
  | { readonly kind: "help" }
  | { readonly kind: "close" };

export interface KeyPress {
  readonly key: string;
  readonly ctrl: boolean;
  readonly meta: boolean;
  readonly alt: boolean;
  /** The focus is in a text field, where letters and digits belong to the text. */
  readonly typing: boolean;
  /** The focus is on a button, link or summary, which Enter already activates. */
  readonly control: boolean;
}

export function keyAction(press: KeyPress): KeyAction | null {
  if (press.alt) return null;
  if (press.key === "Enter" && (press.ctrl || press.meta)) return { kind: "submit" };
  if (press.key === "Escape") return { kind: "close" };
  if (press.ctrl || press.meta || press.typing) return null;
  if (press.key === "ArrowRight") return { kind: "move", delta: 1 };
  if (press.key === "ArrowLeft") return { kind: "move", delta: -1 };
  if (press.key === "?") return { kind: "help" };
  if (/^[1-9]$/.test(press.key)) return { kind: "pick", number: Number(press.key) };
  if (press.key === "Enter") return press.control ? null : { kind: "submit" };
  const letter = press.key.toLowerCase();
  if (letter === "p") return { kind: "proposal" };
  if (letter === "u") return { kind: "undo" };
  if (letter === "l") return { kind: "later" };
  if (letter === "d") return { kind: "details" };
  return null;
}
