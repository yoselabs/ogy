import type { BandName } from "../bands/bands";
import type { PerspectiveSpec } from "../registry/perspectiveTypes";
import type { ModelLink } from "./cards";

// Where one link of the model lands in one hat, layout and band (CONTRACT C14, nothing lost): an arrow or roll-up (a route
// of the layout carries it), a chip on a card, or a line in the quick look. Pure: the spec, the link, which cards the hat
// draws and which route carries which link; no DOM, no geometry. A link never vanishes: what the hat cannot draw is a line.

export type Landing =
  | { readonly kind: "edge"; readonly id: string }
  | { readonly kind: "chip"; readonly host: string }
  | { readonly kind: "ql" }
  /** Only the `drop-field:<word>` defect hook produces it: the link lands nowhere, so the harness can prove C14 bites. */
  | { readonly kind: "lost" };

export interface CardLike {
  readonly kind: string;
  readonly layer: string;
}

export interface LandingContext {
  readonly spec: PerspectiveSpec;
  readonly band: BandName;
  readonly card: (id: string) => CardLike | undefined;
  /** The route of the layout and band that carries a link key, if any. */
  readonly routeOf: (key: string) => string | undefined;
  readonly dropped: string | null;
}

/** Chips are too small to read at Names and Areas: the link lands in the quick look there. */
const NO_CHIPS: ReadonlySet<BandName> = new Set(["names", "areas"]);

/** How a kind shows in a hat (a per-layer entry first); a kind the spec does not list is hidden. */
const kindMode = (spec: PerspectiveSpec, card: CardLike): string =>
  spec.layerKinds[card.layer]?.[card.kind] ?? spec.kinds[card.kind] ?? "hidden";

/** A card stands on the board when the hat draws its kind as a card. */
export const isShown = (spec: PerspectiveSpec, card: CardLike | undefined): boolean =>
  card !== undefined && kindMode(spec, card) === "card";

export function landingOf(link: ModelLink, ctx: LandingContext): Landing {
  if (ctx.dropped === link.field) return { kind: "lost" };
  const [from, to] = [link.fromCard, link.toCard];
  const shown = (id: string | null) => id !== null && isShown(ctx.spec, ctx.card(id));
  const [va, vb] = [shown(from), shown(to)];
  const mode = ctx.spec.links[link.field] ?? "quicklook";
  if (mode === "arrow" || mode === "rollup" || mode === "inner") {
    if (!va || !vb) return { kind: "ql" };
    const id = ctx.routeOf(link.key);
    if (id) return { kind: "edge", id };
    // the same card, or no route in this band: a chip on the card says it
    return mode === "inner" || NO_CHIPS.has(ctx.band) ? { kind: "ql" } : { kind: "chip", host: from as string };
  }
  if (mode === "chip" && (va || vb) && !NO_CHIPS.has(ctx.band))
    return { kind: "chip", host: (va ? from : to) as string };
  return { kind: "ql" };
}

export function landingsOf(links: readonly ModelLink[], ctx: LandingContext): ReadonlyMap<string, Landing> {
  return new Map(links.map((link) => [link.key, landingOf(link, ctx)]));
}
