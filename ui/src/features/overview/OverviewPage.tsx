import { LayoutGrid } from "lucide-react";
import { useMemo } from "react";
import type { Snapshot } from "../../contracts/snapshot";
import type { Graph } from "../../engine/graph/toGraph";
import { overview } from "../../engine/projections/overview";
import { registry } from "../../engine/registry/resolve";
import { useModel } from "../../app/providers/model";
import { Button } from "../../ui/button";
import { Notice } from "../../ui/notice";
import { AreaCard } from "./AreaCard";

// The overview: every area as a card with its counts and its waiting and owed standing, and the way to the one board of
// every area. Loading and a refused document are said in the same place, with the same `data-state` word.

function Totals({ totals, note }: { totals: Record<string, number> | null; note: string | null }) {
  if (!totals) {
    return (
      <Notice tone={note ? "warn" : "info"} className="pending" data-standing={note ? "unavailable" : "pending"}>
        {note ?? "standing facts pending"}
      </Notice>
    );
  }
  return (
    <dl className="totals grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
      {Object.entries(totals).map(([name, value]) => (
        <div
          key={name}
          className="rounded-lg border border-border bg-card px-3 py-2 shadow-card"
          data-total-name={name}
          data-total-value={value}
        >
          <dt className="text-xs capitalize text-muted-foreground">{name}</dt>
          <dd className="m-0 text-xl font-semibold tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

export function OverviewView({ snapshot, graph, error }: { snapshot: Snapshot; graph: Graph; error: string | null }) {
  const summary = useMemo(() => overview(snapshot, graph, registry), [snapshot, graph]);
  return (
    <main
      className="shell mx-auto flex w-full max-w-6xl flex-col gap-6 px-6 py-8"
      data-state="ready"
      data-version={summary.version}
      data-nodes={summary.nodes}
      data-edges={summary.edges}
      data-dangling={summary.dangling}
    >
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Areas</h1>
          <p className="counts mt-1 text-sm text-muted-foreground">
            {summary.nodes} nodes, {summary.edges} links, {summary.dangling} unresolved
          </p>
        </div>
        <Button asChild variant="outline">
          <a className="board-link" href="#/board/%2A" data-board="*">
            <LayoutGrid /> Every area on one board
          </a>
        </Button>
      </div>
      {error ? (
        <Notice tone="error" role="alert">
          {error}
        </Notice>
      ) : null}
      <Totals totals={summary.totals} note={snapshot.standingNote} />
      {summary.undeclared.length > 0 ? (
        <Notice tone="warn" className="undeclared" data-undeclared={summary.undeclared.join(" ")}>
          no view hint: {summary.undeclared.join(", ")}
        </Notice>
      ) : null}
      <div className="areas grid grid-cols-[repeat(auto-fill,minmax(18rem,1fr))] gap-4">
        {summary.areas.map((area) => (
          <AreaCard key={area.key} area={area} />
        ))}
      </div>
    </main>
  );
}

export function OverviewPage() {
  const model = useModel();
  if (model.status === "ready")
    return <OverviewView snapshot={model.snapshot} graph={model.graph} error={model.error} />;
  return (
    <main
      className="shell mx-auto w-full max-w-6xl px-6 py-8"
      data-state={model.status === "failed" ? "error" : "loading"}
    >
      <Notice
        tone={model.status === "failed" ? "error" : "info"}
        className="loading"
        role={model.status === "failed" ? "alert" : "status"}
      >
        {model.error ?? "loading"}
      </Notice>
    </main>
  );
}
