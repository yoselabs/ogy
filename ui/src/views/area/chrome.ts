import { html, nothing, render } from "lit-html";

// The board's chrome, outside the svg: the toolbar (band, zoom, Fit, hats, lenses), the lens panel and the note that says a
// hat hides the selected card. lit-html templates only; every colour is a class mapped to a board token, no style attribute.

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

export interface ChromeHandlers {
  fit(): void;
  hat(id: string): void;
  lens(id: string | null): void;
  goto(card: string): void;
}

/** The area under the toolbar: its name and the areas it says it is unlike (the `unlike` of its area entries), each a link to that board. */
export interface AreaLine {
  readonly name: string;
  readonly unlike: readonly string[];
}

export interface Chrome {
  update(view: ChromeView): void;
}

const base = (lens: string | null): string | null => (lens ? (lens.split(":")[0] as string) : null);

export function createChrome(host: HTMLElement, on: ChromeHandlers, area: AreaLine | null = null): Chrome {
  const top = document.createElement("div");
  top.id = "top";
  const panel = document.createElement("div");
  panel.id = "lens-panel";
  panel.hidden = true;
  host.append(top, panel);
  // the note exists only while a hat hides the selected card (the harness reads its presence)
  let note: HTMLElement | null = null;
  panel.addEventListener("click", (e) => {
    const row = (e.target as Element).closest<HTMLElement>("[data-goto]");
    if (row) on.goto(row.dataset.goto ?? "");
  });
  return {
    update(view) {
      render(
        html`<span id="bandlab" title="Zoom band">${view.band}</span><span id="zoom">${Math.round(view.scale * 100)}%</span>
          <button id="fit" class="ib" title="Zoom to the whole board (F)" @click=${() => on.fit()}>Fit</button>
          <span id="hatbar">
            ${view.hats.map(
              (
                h,
              ) => html`<button class=${`ib hat${h.id === view.hat ? " active" : ""}`} data-hat=${h.id} title=${`${h.label} hat (key ${h.key})`}
                @click=${() => on.hat(h.id)}>${h.label}</button>`,
            )}
            <span class="sep"></span>
            ${view.lenses.map(
              (
                l,
              ) => html`<button class=${`ib lens${base(view.lens) === l.id ? " active" : ""}`} data-lens=${l.id} ?disabled=${!l.offered}
                title=${`${l.label} lens`} @click=${() => on.lens(base(view.lens) === l.id ? null : l.id)}>${l.label}</button>`,
            )}
          </span>
          ${view.refusal ? html`<span class="lens-why" role="status">${view.refusal}</span>` : nothing}
          ${
            area
              ? html`<div id="arealine"><a class="area-home" href="#/" title="All areas">areas</a><span class="area-name">${area.name}</span>
                  ${area.unlike.map(
                    (other) =>
                      html`<a class="area-pill" data-unlike=${other} href=${`#/board/${encodeURIComponent(other)}`} title=${`${area.name} is not ${other}: see its board`}>not ${other}</a>`,
                  )}</div>`
              : nothing
          }`,
        top,
      );
      panel.hidden = view.panel === null;
      render(
        view.panel
          ? html`<div class="lp-h">${view.panel.title}</div>${view.panel.sections.map(
              (section) => html`<div class="lp-s">${section.title}</div>
                ${section.rows.length === 0 ? html`<div class="lp-none">${section.none ?? "none"}</div>` : nothing}
                ${section.rows.map((row) => html`<div class="lp-row" data-goto=${row.card}>${row.name}${row.why ? html` <span class="lp-why">${row.why}</span>` : nothing}</div>`)}`,
            )}`
          : nothing,
        panel,
      );
      if (view.note && !note) {
        note = document.createElement("div");
        note.className = "ql-note";
        host.append(note);
      }
      if (note && view.note) note.textContent = view.note;
      if (note && !view.note) {
        note.remove();
        note = null;
      }
    },
  };
}
