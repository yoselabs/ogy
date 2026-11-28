// The five bands of the board (CONTRACT section 2). Only `flow` has content in this slice; the table is complete so the
// next band is a row of data and a geometry recipe, not a change here.

export type BandName = "areas" | "names" | "map" | "flow" | "detail";

export interface Band {
  readonly name: BandName;
  readonly lo: number;
  readonly hi: number;
  /** World units per layout pixel: layout is done once at the band's lo scale. */
  readonly u: number;
}

const row = (name: BandName, lo: number, hi: number): Band => ({ name, lo, hi, u: 1 / lo });

export const BANDS: readonly Band[] = [
  row("areas", 0.05, 0.2),
  row("names", 0.2, 0.45),
  row("map", 0.45, 0.75),
  row("flow", 0.75, 1.35),
  row("detail", 1.35, 3.0),
];

export function bandByName(name: BandName): Band {
  const found = BANDS.find((band) => band.name === name);
  if (!found) throw new Error(`no band ${name}`);
  return found;
}

/** Stay in the previous band unless the scale is 5 % past its edge; with no previous band use the nominal edges. */
export function bandOf(scale: number, previous?: BandName): Band {
  const first = BANDS[0] as Band;
  const last = BANDS[BANDS.length - 1] as Band;
  let index = previous ? BANDS.findIndex((band) => band.name === previous) : -1;
  if (index < 0) return BANDS.find((band) => scale >= band.lo && scale < band.hi) ?? (scale < first.lo ? first : last);
  for (;;) {
    const band = BANDS[index] as Band;
    if (scale >= band.hi * 1.05 && index < BANDS.length - 1) index += 1;
    else if (scale < band.lo * 0.95 && index > 0) index -= 1;
    else return band;
  }
}
