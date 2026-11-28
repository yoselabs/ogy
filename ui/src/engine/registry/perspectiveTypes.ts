// The shape of a PerspectiveSpec (CONTRACT section 1): data only, no behaviour.

type KindMode = "card" | "row" | "chip" | "hidden";
type LinkMode = "arrow" | "rollup" | "chip" | "quicklook" | "inner";
type LayoutId = "product" | "joined";
type LensId = "coverage" | "waiting" | "work" | "workflow" | "impact";

interface LensEffect {
  readonly recolours: string;
  readonly on: readonly string[];
}

export interface PerspectiveSpec {
  hat: string;
  layout: LayoutId;
  /** Kind to how it shows; a kind a spec does not list is read as hidden (its links stay in the quick look). */
  kinds: Record<string, KindMode>;
  /** Per layer: a kind that differs there (software `rule` is not product `rule`). */
  layerKinds: Record<string, Record<string, KindMode>>;
  /** One landing per field word; a word it does not list opens in the quick look. */
  links: Record<string, LinkMode>;
  cardItems: Record<string, Record<string, readonly string[]>>;
  emphasis: readonly string[];
  colourBy: string;
  greyWhen: string | null;
  lenses: readonly LensId[];
  lensEffect: Record<string, LensEffect>;
}
