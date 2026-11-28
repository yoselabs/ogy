// Glyph names to SVG path data on a 24 by 24 grid. A kind names its glyph in kinds.ts; an unknown glyph draws "dot".
const ICONS: Readonly<Record<string, string>> = {
  dot: "M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8z",
  diamond: "M12 3l9 9l-9 9l-9-9z",
  target: "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zm0 5a4 4 0 1 1 0 8a4 4 0 1 1 0-8z",
  bolt: "M13 2L5 14h6l-1 8l8-12h-6z",
  person: "M12 4a4 4 0 1 0 0 8a4 4 0 1 0 0-8zM4 21a8 8 0 0 1 16 0z",
  box: "M4 5h16v14H4z",
  flow: "M4 6h6v4H4zM14 14h6v4h-6zM10 8h4v8",
  stop: "M7 7h10v10H7z",
  fork: "M12 3v6M12 9L6 21M12 9l6 12",
  clock: "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18zM12 7v5l4 2",
  table: "M3 5h18v14H3zM3 10h18M9 5v14",
  list: "M5 6h14M5 12h14M5 18h14",
  number: "M9 4L7 20M17 4l-2 16M4 9h16M3 15h16",
  frame: "M3 5h18v14H3z",
  question: "M8 9a4 4 0 1 1 6 3.4c-1.3.9-2 1.5-2 3.1M12 19.2v.4",
};

export function iconPath(name: string): string {
  return ICONS[name] ?? ICONS.dot ?? "";
}
