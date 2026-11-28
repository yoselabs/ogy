import type { AreaLine, ChromeView } from "./chrome";

// What a front end draws around the board, as plain data in one store the engine writes. The front end sends commands
// back (`BoardCommands`) and never sets the hat, the lens, the selection or the camera itself.

export interface QuickLink {
  readonly key: string;
  readonly field: string;
  readonly dir: "in" | "out";
  readonly name: string;
  readonly href: string;
}

/** The card as the panel's band shows it: an svg to paint into (`paint` fills a given `<svg>` element). */
export interface QuickPicture {
  readonly width: number;
  readonly height: number;
  readonly viewBox: string;
  readonly paint: (svg: SVGSVGElement) => void;
}

export interface QuickView {
  readonly address: string;
  readonly title: string;
  /** One band deeper than the canvas (after Detail: `facts`). */
  readonly band: string;
  readonly kind: string | null;
  readonly status: string | null;
  readonly says: string | null;
  readonly lines: readonly { readonly word: string | null; readonly text: string }[];
  readonly links: readonly QuickLink[];
  readonly pinned: boolean;
  readonly picture: QuickPicture | null;
}

type BoardStatus = "building" | "ready" | "missing" | "not-found";

export interface BoardView {
  readonly status: BoardStatus;
  /** The sentence that says why there is no board (status missing or not-found). */
  readonly message: string | null;
  readonly chrome: ChromeView | null;
  readonly quick: QuickView | null;
  readonly area: AreaLine | null;
  /** A followed link whose card this board does not draw: `<address> has no card on this board`. */
  readonly notice: string | null;
}

export interface BoardCommands {
  fit(): void;
  hat(id: string): void;
  lens(id: string | null): void;
  /** Select a card (the quick look opens); a name in the lens panel goes through here. */
  select(card: string): void;
  quickStep(direction: -1 | 1): void;
  quickZoom(): void;
  quickPin(): void;
  quickClose(): void;
}

export const EMPTY_VIEW: BoardView = {
  status: "building",
  message: null,
  chrome: null,
  quick: null,
  area: null,
  notice: null,
};
