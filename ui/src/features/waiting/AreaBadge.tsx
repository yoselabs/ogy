import { areaBadgeText, areaToneClass } from "../../engine/model/areaTone";
import { boardHref } from "../../engine/model/links";

// Which product (layer) and which area a decision belongs to: a pill in the area's own colour, the same colour the board
// gives that area, and a link to the area's board.

export function AreaBadge({ layer, area }: { layer: string; area: string }) {
  return (
    <a
      href={boardHref(area)}
      data-area-badge={area}
      data-layer={layer}
      title={`the board of ${area}`}
      className={`${areaToneClass(area)} inline-flex w-fit items-center gap-1 rounded-full border border-(--a) bg-(--a-bg) px-2 py-0.5 text-xs font-semibold text-foreground no-underline max-sm:min-h-[40px] max-sm:px-3 hover:underline`}
    >
      <span className="size-2 rounded-full bg-(--a)" aria-hidden="true" />
      {areaBadgeText(layer, area)}
    </a>
  );
}
