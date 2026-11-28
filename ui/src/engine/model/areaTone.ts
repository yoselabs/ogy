// The one colour of an area, the same on the board and on every page: a stable pick of one of AREA_TONES by the area's name.
// Colours themselves live in theme.css (`--area-N`, `--area-N-bg`); this file only says which number an area is.

export const AREA_TONES = 8;

/** The tone number (0 to AREA_TONES - 1) of an area key such as `lending`; the same key always gets the same number. */
export function areaTone(area: string): number {
  let hash = 0;
  for (const char of area) hash = (hash * 31 + char.charCodeAt(0)) % 1_000_003;
  return hash % AREA_TONES;
}

/** The tone word of a board part (`t-area-3` is its class). */
export const areaToneKey = (area: string): string => `area-${areaTone(area)}`;

/** The class a page puts on an area mark; theme.css maps it to `--a` and `--a-bg`. */
export const areaToneClass = (area: string): string => `area-tone-${areaTone(area)}`;

/** `product / lending`: the words the badge reads. */
export const areaBadgeText = (layer: string, area: string): string => `${layer} / ${area}`;
