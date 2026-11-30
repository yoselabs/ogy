// Links are values: every address the page shows is `hrefOf(address)`, a real `<a href="#/...">` that opens the owning
// area's board with that entry in focus. One place builds them (here) and the router reads them back.

const HOME = "#/";

const encodeAddress = (address: string): string => address.split("/").map(encodeURIComponent).join("/");

/** The area an address belongs to: `product/lending/workflow/borrow` is the area `lending`; a bare area key `product/lending` too. */
export function areaOf(address: string): string | null {
  const [layer, area] = address.split("/");
  return (layer === "product" || layer === "software") && area ? area : null;
}

/** The board of an area (its layers stand together). */
export const boardHref = (area: string): string => `#/board/${encodeURIComponent(area)}`;

/** The page of one entry: its says, fields, links both ways, standing and proof. */
export const entryHref = (address: string): string => `#/entry/${encodeAddress(address)}`;

/** The walk of a workflow, step by step as a person would meet it. */
export const walkHref = (address: string): string => `#/walk/${encodeAddress(address)}`;

/** Where an address lives: its area's board focused on it, or the overview when no area owns it. */
export function hrefOf(address: string): string {
  const area = areaOf(address);
  return area ? `${boardHref(area)}/${encodeAddress(address)}` : HOME;
}

export const homeHref = (): string => HOME;

/** The card an address is drawn as: the address itself, else its nearest ancestor (a step opens its workflow). */
export function cardOf(address: string, has: (candidate: string) => boolean): string | null {
  for (let parts = address.split("/"); parts.length > 2; parts = parts.slice(0, -1)) {
    const candidate = parts.join("/");
    if (has(candidate)) return candidate;
  }
  return null;
}

/** The page of what waits for the owner. */
export const waitingHref = (): string => "#/waiting";

/** The review deck: the waiting decisions one at a time. */
export const reviewHref = (): string => "#/review";

/** The page of one decision (its card and, while it waits, the answer form): a real link, the address as written. */
export const decisionHref = (address: string): string => `#/decision/${encodeAddress(address)}`;
