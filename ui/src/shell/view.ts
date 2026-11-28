import { html, nothing, svg, type TemplateResult } from "lit-html";
import { repeat } from "lit-html/directives/repeat.js";
import type { AreaOverview, KindCount, Overview } from "../projections/overview";
import { iconPath } from "../registry/icons";
import { boardHref, homeHref } from "../model/links";

// The minimal shell: it proves the data path (documents in, registry applied, counts out). Every count carries a
// data attribute, so a check reads what the page shows without parsing prose.

const icon = (name: string): TemplateResult =>
  html`<svg class="icon" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">${svg`<path d=${iconPath(name)} fill="none" stroke="currentColor" stroke-width="1.6" />`}</svg>`;

const kindRow = (row: KindCount): TemplateResult => html`
  <li class="kind tone-${row.tone}" data-kind=${row.kind} data-count=${row.count} data-hint=${row.hint}>
    ${icon(row.icon)}<span class="kind-name">${row.kind}</span><span class="kind-count">${row.count}</span>
    ${row.hint === "default" ? html`<span class="no-hint" title="The registry has no row for this kind">no view hint</span>` : nothing}
  </li>`;

/** The area's board: `product/lending` and `software/lending` both open the board of `lending` (its layers stand together). */
const boardLink = (area: AreaOverview): TemplateResult | typeof nothing => {
  const [layer, name] = area.key.split("/");
  if (!layer || !name) return nothing;
  // an area with no card (only terms, as the shared areas often are) has no board to open: it says so instead of linking an empty page
  return area.cards > 0 && name !== "shared"
    ? html`<a class="board-link" href=${boardHref(name)} data-board=${name}>board</a>`
    : html`<span class="no-board" data-no-board=${name}>no cards</span>`;
};

const areaName = (area: AreaOverview): TemplateResult => {
  const [layer, name] = area.key.split("/");
  return layer && name && name !== "shared" && area.cards > 0
    ? html`<a class="area-link" href=${boardHref(name)}>${area.key}</a>`
    : html`${area.key}`;
};

const standingOf = (area: AreaOverview): TemplateResult | typeof nothing =>
  area.waiting === null || area.owed === null
    ? nothing
    : html`<span class="area-standing" data-waiting=${area.waiting} data-owed=${area.owed}>${area.waiting} waiting · ${area.owed} owed</span>`;

/** An address or route the page cannot open: said plainly, with the way home. */
export const notFound = (what: string): TemplateResult =>
  html`<main class="shell"><p class="error" role="alert" data-state="not-found">not found: ${what}</p><p><a class="home-link" href=${homeHref()}>home</a></p></main>`;

const areaCard = (area: AreaOverview): TemplateResult => html`
  <section class="area" data-area=${area.key} data-total=${area.total}>
    <h2>${areaName(area)} <span class="area-total">${area.total}</span>${standingOf(area)}${boardLink(area)}</h2>
    <ul>${repeat(area.kinds, (row) => row.kind, kindRow)}</ul>
  </section>`;

const totals = (table: Overview["totals"], note: string | null): TemplateResult =>
  table
    ? html`<dl class="totals">${Object.entries(table).map(([name, value]) => html`<div data-total-name=${name} data-total-value=${value}><dt>${name}</dt><dd>${value}</dd></div>`)}</dl>`
    : html`<p class="pending" data-standing=${note ? "unavailable" : "pending"}>${note ?? "standing facts pending"}</p>`;

export function shell(summary: Overview | null, error: string | null, note: string | null = null): TemplateResult {
  if (!summary) {
    return html`<main class="shell"><p class="loading" data-state=${error ? "error" : "loading"}>${error ?? "loading"}</p></main>`;
  }
  return html`
    <main class="shell" data-state="ready" data-version=${summary.version} data-nodes=${summary.nodes} data-edges=${summary.edges} data-dangling=${summary.dangling}>
      <h1>ogy board <span class="app-tag">app</span></h1>
      ${error ? html`<p class="error" role="alert">${error}</p>` : nothing}
      <p class="counts">${summary.nodes} nodes, ${summary.edges} links, ${summary.dangling} unresolved</p>
      ${totals(summary.totals, note)}
      ${summary.undeclared.length > 0 ? html`<p class="undeclared" data-undeclared=${summary.undeclared.join(" ")}>no view hint: ${summary.undeclared.join(", ")}</p>` : nothing}
      <p class="all-link"><a class="board-link" href="#/board/%2A" data-board="*">every area on one board</a></p>
      <div class="areas">${repeat(summary.areas, (area) => area.key, areaCard)}</div>
    </main>`;
}
