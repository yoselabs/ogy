import { useBoard } from "../../app/providers/board";
import { Card } from "../../ui/card";
import { ScrollArea } from "../../ui/scroll-area";

// What the active lens found, as a short list over the board's lower left corner; a row selects its card.

export function LensPanel() {
  const panel = useBoard((state) => state.view.chrome?.panel ?? null);
  const commands = useBoard((state) => state.commands);
  if (!panel || !commands) return null;
  return (
    <Card id="lens-panel" className="absolute bottom-4 left-4 z-10 w-72 max-w-[calc(100%-2rem)] shadow-panel">
      <ScrollArea className="max-h-[40vh] px-3 py-2 text-sm">
        <div className="lp-h mb-1 font-semibold">{panel.title}</div>
        {panel.sections.map((section) => (
          <div key={section.title}>
            <div className="lp-s mt-2 mb-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
              {section.title}
            </div>
            {section.rows.length === 0 ? (
              <div className="lp-none text-muted-foreground">{section.none ?? "none"}</div>
            ) : null}
            {section.rows.map((row) => (
              <button
                type="button"
                key={`${row.card}/${row.name}`}
                className="lp-row block w-full rounded px-1 py-0.5 text-left hover:bg-accent"
                data-goto={row.card}
                onClick={() => commands.select(row.card)}
              >
                {row.name}
                {row.why ? <span className="lp-why text-muted-foreground"> {row.why}</span> : null}
              </button>
            ))}
          </div>
        ))}
      </ScrollArea>
    </Card>
  );
}
