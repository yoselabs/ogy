// Hover and focus, as the contract says (section 3): they change CLASSES and nothing else, never a node or another
// attribute. Hover lights the arrow (or the card) with `on`, no dimming. A click focuses: `sel` on the target, `on` on what
// is related to it, `dim` on every other card, arrow and label. Esc clears all three and leaves the camera where it is.

interface Target {
  readonly card?: string;
  readonly edge?: string;
}

export interface Focus {
  select(address: string | null): string | null;
  selection(): string | null;
  hover(): string | null;
  clear(): void;
  /** Paint the classes again on what is in the viewport now (after a band change put a new layer in). */
  reapply(): void;
  onChange(listener: (selection: string | null) => void): void;
}

const targetOf = (el: Element | null): Target | null => {
  const hit = el?.closest(".edge-hit");
  if (hit) return { edge: hit.getAttribute("data-edge") ?? "" };
  const card = el?.closest(".card");
  return card ? { card: card.getAttribute("data-node") ?? "" } : null;
};

export function createFocus(stage: SVGSVGElement, viewport: SVGGElement): Focus {
  let selected: Target | null = null;
  let hovered: Target | null = null;
  const listeners: ((selection: string | null) => void)[] = [];
  const key = (t: Target | null): string | null => (t ? (t.card ?? t.edge ?? null) : null);

  /** The edges and the cards a target lights up: its incident arrows and their other ends. */
  const relatedOf = (t: Target): { edges: Set<string>; cards: Set<string> } => {
    const edges = new Set<string>();
    const cards = new Set<string>();
    if (t.edge) edges.add(t.edge);
    for (const e of viewport.querySelectorAll(".edges .edge")) {
      const [from, to, id] = [
        e.getAttribute("data-from-node"),
        e.getAttribute("data-to-node"),
        e.getAttribute("data-edge"),
      ];
      const incident = (t.card !== undefined && (from === t.card || to === t.card)) || id === t.edge;
      if (!incident || !id) continue;
      edges.add(id);
      if (from) cards.add(from);
      if (to) cards.add(to);
    }
    return { edges, cards };
  };

  const apply = (): void => {
    const sel = selected ? relatedOf(selected) : null;
    const hov = hovered ? relatedOf(hovered) : null;
    for (const el of viewport.querySelectorAll(".card,.edge,.label")) {
      const isCard = el.classList.contains("card");
      const id = (isCard ? el.getAttribute("data-node") : el.getAttribute("data-edge")) ?? "";
      let [isSel, on, dim] = [false, false, false];
      if (selected && sel) {
        isSel = isCard ? selected.card === id : selected.edge === id && el.classList.contains("edge");
        on = !isSel && (isCard ? sel.cards.has(id) : sel.edges.has(id));
        dim = !isSel && !on;
      }
      if (hovered && hov) {
        const self = isCard ? hovered.card === id : hovered.edge === id;
        if (self || (!isCard && hov.edges.has(id))) on = true;
      }
      el.classList.toggle("sel", isSel);
      el.classList.toggle("on", on);
      el.classList.toggle("dim", dim);
    }
  };
  const changed = (): void => {
    apply();
    for (const l of listeners) l(selected?.card ?? null);
  };
  const setSelected = (t: Target | null): void => {
    selected = t;
    changed();
  };
  const setHover = (t: Target | null): void => {
    if (key(t) === key(hovered)) return;
    hovered = t;
    apply();
  };

  let down: { x: number; y: number; target: Target | null } | null = null;
  // d3-zoom stops the propagation of a press, so the press and the release are caught on the way down (capture on the window).
  addEventListener(
    "mousedown",
    (e) => {
      if (stage.contains(e.target as Node))
        down = { x: e.clientX, y: e.clientY, target: targetOf(e.target as Element) };
    },
    true,
  );
  addEventListener(
    "mouseup",
    (e) => {
      const start = down;
      down = null;
      if (!start || Math.abs(e.clientX - start.x) + Math.abs(e.clientY - start.y) > 3) return;
      setSelected(start.target);
    },
    true,
  );
  stage.addEventListener("mouseover", (e) => setHover(targetOf(e.target as Element)));
  stage.addEventListener("mouseleave", () => setHover(null));
  addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      selected = null;
      hovered = null;
      changed();
    }
    const focused = document.activeElement?.closest(".card");
    if (
      e.key === "Enter" &&
      focused &&
      viewport.contains(focused) &&
      !document.getElementById("quicklook")?.matches(":popover-open")
    ) {
      e.preventDefault();
      setSelected({ card: focused.getAttribute("data-node") ?? "" });
    }
  });
  return {
    select(address) {
      setSelected(address ? { card: address } : null);
      return selected?.card ?? null;
    },
    selection: () => selected?.card ?? null,
    hover: () => key(hovered),
    clear() {
      selected = null;
      hovered = null;
      changed();
    },
    reapply: apply,
    onChange: (listener) => void listeners.push(listener),
  };
}
