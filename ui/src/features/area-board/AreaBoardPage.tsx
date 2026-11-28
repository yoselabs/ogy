import type { ReactNode } from "react";
import { useBoard } from "../../app/providers/board";
import { useModel } from "../../app/providers/model";
import { Notice } from "../../ui/notice";
import { BoardCanvas } from "./BoardCanvas";
import { LensPanel } from "./LensPanel";
import { Toolbar } from "./Toolbar";

// The area board page: the toolbar over the canvas the engine draws, the lens panel and the notes on it. `overlay` is
// drawn over the canvas too and `refusal` says why there is no board (the page route supplies both: slices do not import
// one another).

export function AreaBoardPage({
  area,
  target,
  overlay,
  refusal,
}: {
  area: string;
  target: string | null;
  overlay?: ReactNode;
  refusal: (message: string, state: string) => ReactNode;
}) {
  const model = useModel();
  const view = useBoard((state) => state.view);
  if (model.status !== "ready") {
    return (
      <main
        className="shell mx-auto w-full max-w-2xl px-6 py-12"
        data-state={model.status === "failed" ? "error" : "loading"}
      >
        <Notice tone={model.status === "failed" ? "error" : "info"} role="status">
          {model.error ?? "loading"}
        </Notice>
      </main>
    );
  }
  const refused = view.status === "missing" || view.status === "not-found";
  const note = view.chrome?.note ?? null;
  return (
    <div className="flex min-h-0 flex-1 flex-col">
      {refused ? refusal(view.message ?? "", view.status) : <Toolbar />}
      <div className="relative min-h-0 flex-1">
        <BoardCanvas area={area} target={target} snapshot={model.snapshot} graph={model.graph} hidden={refused} />
        {refused ? null : <LensPanel />}
        {note ? (
          <div className="ql-note absolute top-3 left-1/2 z-20 max-w-[min(560px,70vw)] -translate-x-1/2 rounded-lg border border-warn-line bg-warn-soft px-3 py-1.5 text-xs text-foreground shadow-panel">
            {note}
          </div>
        ) : null}
        {model.snapshot.standingNote ? (
          <Notice
            tone={model.snapshot.standingRetry ? "info" : "warn"}
            className="notice absolute bottom-3 left-1/2 z-10 -translate-x-1/2 text-xs"
            data-notice="standing"
            role="status"
          >
            {model.snapshot.standingNote}
          </Notice>
        ) : null}
        {view.notice ? (
          <Notice
            tone="warn"
            className="notice absolute top-14 left-1/2 z-10 -translate-x-1/2 text-xs"
            data-notice="no-card"
            role="status"
          >
            {view.notice}
          </Notice>
        ) : null}
        {refused ? null : overlay}
      </div>
    </div>
  );
}
