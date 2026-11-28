import { ArrowRight } from "lucide-react";
import { boardHref } from "../../engine/model/links";
import type { AreaOverview } from "../../engine/projections/overview";
import { iconPath } from "../../engine/registry/icons";
import { Badge } from "../../ui/badge";
import { Button } from "../../ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../../ui/card";
import { cn } from "../../ui/cn";

// One area as a card: its name (a link to the board), what waits and what is owed, and its kinds with their counts. Every
// number carries a data attribute, so a check reads what the page shows without parsing prose.

const TONE_TEXT: Readonly<Record<string, string>> = {
  neutral: "text-tone-neutral",
  intent: "text-tone-intent",
  behaviour: "text-tone-behaviour",
  data: "text-tone-data",
  decision: "text-tone-decision",
  risk: "text-tone-risk",
  rule: "text-tone-rule",
};

function KindRow({ row }: { row: AreaOverview["kinds"][number] }) {
  return (
    <li
      className="flex items-center gap-2 py-1 text-sm"
      data-kind={row.kind}
      data-count={row.count}
      data-hint={row.hint}
    >
      <svg
        viewBox="0 0 24 24"
        width="16"
        height="16"
        aria-hidden="true"
        className={cn("size-4 shrink-0", TONE_TEXT[row.tone] ?? TONE_TEXT.neutral)}
      >
        <path d={iconPath(row.icon)} fill="none" stroke="currentColor" strokeWidth="1.6" />
      </svg>
      <span className="flex-1 truncate">{row.kind}</span>
      {row.hint === "default" ? (
        <Badge variant="dashed" title="The registry has no row for this kind">
          no view hint
        </Badge>
      ) : null}
      <span className="tabular-nums text-muted-foreground">{row.count}</span>
    </li>
  );
}

/** The board of an area opens from `product/lending` and `software/lending` alike: the layers stand together. */
function boardOf(area: AreaOverview): string | null {
  const [layer, name] = area.key.split("/");
  return layer && name && name !== "shared" && area.cards > 0 ? name : null;
}

export function AreaCard({ area }: { area: AreaOverview }) {
  const board = boardOf(area);
  return (
    <Card className="flex flex-col" data-area={area.key} data-total={area.total}>
      <CardHeader>
        <div className="flex items-start justify-between gap-2">
          <CardTitle className="min-w-0 break-words">
            {board ? (
              <a className="area-link rounded-sm hover:underline" href={boardHref(board)}>
                {area.key}
              </a>
            ) : (
              area.key
            )}
          </CardTitle>
          <Badge title="entries and parts">{area.total}</Badge>
        </div>
        {area.waiting !== null && area.owed !== null ? (
          <div className="area-standing flex flex-wrap gap-1.5" data-waiting={area.waiting} data-owed={area.owed}>
            <Badge variant={area.waiting > 0 ? "warn" : "default"}>{area.waiting} waiting</Badge>
            <Badge variant={area.owed > 0 ? "warn" : "default"}>{area.owed} owed</Badge>
          </div>
        ) : null}
      </CardHeader>
      <CardContent className="flex flex-1 flex-col gap-3">
        <ul className="divide-y divide-border">
          {area.kinds.map((row) => (
            <KindRow key={row.kind} row={row} />
          ))}
        </ul>
        <div className="mt-auto pt-1">
          {board ? (
            <Button asChild size="sm" variant="outline">
              <a className="board-link" href={boardHref(board)} data-board={board}>
                Open board <ArrowRight />
              </a>
            </Button>
          ) : (
            <Badge variant="dashed" data-no-board={area.key.split("/")[1] ?? area.key}>
              no cards
            </Badge>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
