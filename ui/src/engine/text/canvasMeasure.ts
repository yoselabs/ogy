import type { Measurer } from "../model/types";

/** The page's measurer: canvas `measureText` with the same family the SVG text is drawn in (CSS: `var(--font)`). */
export function canvasMeasurer(family: string): Measurer {
  const context = document.createElement("canvas").getContext("2d");
  if (!context) throw new Error("no 2d canvas to measure text with");
  const cache = new Map<string, number>();
  return (text, px, bold) => {
    const key = `${bold ? 1 : 0}|${px}|${text}`;
    let width = cache.get(key);
    if (width === undefined) {
      context.font = `${bold ? 600 : 400} ${px}px ${family}`;
      width = context.measureText(text).width;
      cache.set(key, width);
    }
    return width;
  };
}
