// The board's chrome as data: what the toolbar (band, zoom, hats, lenses), the lens panel and the note say. The engine
// writes it into the board's view store; a front end draws it. Nothing here touches the DOM.

interface PanelRow {
  readonly card: string;
  readonly name: string;
  readonly why?: string;
}

export interface PanelSection {
  readonly title: string;
  readonly rows: readonly PanelRow[];
  readonly none?: string;
}

export interface ChromeView {
  readonly band: string;
  readonly scale: number;
  readonly hats: readonly { readonly id: string; readonly label: string; readonly key: string }[];
  readonly hat: string;
  readonly lenses: readonly { readonly id: string; readonly label: string; readonly offered: boolean }[];
  readonly lens: string | null;
  /** Why the last lens request was refused, or null. */
  readonly refusal: string | null;
  readonly panel: { readonly title: string; readonly sections: readonly PanelSection[] } | null;
  /** A selected card the hat hides: the note names it. */
  readonly note: string | null;
}

/** The area under the toolbar: its name and the areas it says it is unlike (the `unlike` of its area entries), each a link to that board. */
export interface AreaLine {
  readonly name: string;
  readonly unlike: readonly string[];
}

export interface Chrome {
  update(view: ChromeView): void;
}
