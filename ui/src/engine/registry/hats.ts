import { HAT_IDS, SPECS } from "./perspectives";
import type { Hat, HatMode } from "./types";

// A hat says how each kind shows on the canvas: the rows are DATA derived from the PerspectiveSpec tables (`perspectives.ts`),
// where the same data also says where each link lands. A kind a hat does not list opens as a quick look. Add a hat: add a spec.
const LABELS: Readonly<Record<string, string>> = {
  business: "Business",
  design: "Design",
  build: "Build",
  operate: "Operate",
  all: "All",
};
const modeOf = (mode: string): HatMode =>
  mode === "card" || mode === "row" ? "card" : mode === "hidden" ? "hidden" : "quicklook";

export const HATS: readonly Hat[] = HAT_IDS.map((id, i) => ({
  id,
  label: LABELS[id] ?? id,
  key: String(i + 1),
  kinds: Object.fromEntries(Object.entries(SPECS[id].kinds).map(([kind, mode]) => [kind, modeOf(mode)])),
}));
