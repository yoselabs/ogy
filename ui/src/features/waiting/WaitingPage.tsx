import { useMemo } from "react";
import { useModel } from "../../app/providers/model";
import type { Snapshot } from "../../contracts/snapshot";
import type { Graph } from "../../engine/graph/toGraph";
import { reviewHref } from "../../engine/model/links";
import { Notice } from "../../ui/notice";
import { OwnerCardView } from "./OwnerCardView";
import { waitingCards } from "./ownerCard";

// What waits for the owner: every decision still waiting, as a card that reads alone, each with its own page to answer on.
// Browsing never answers; the form is on the decision's page.

export function WaitingView({ snapshot, graph, error }: { snapshot: Snapshot; graph: Graph; error: string | null }) {
  const cards = useMemo(() => waitingCards(snapshot, graph), [snapshot, graph]);
  return (
    <main
      className="mx-auto flex w-full max-w-3xl flex-col gap-4 px-6 py-8"
      data-state="ready"
      data-version={snapshot.version}
      data-waiting={cards.length}
    >
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Waiting for you</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          {cards.length} {cards.length === 1 ? "decision waits" : "decisions wait"} for your answer. Open one to answer
          it.{" "}
          {cards.length > 0 ? (
            <a href={reviewHref()} data-part="review-link" className="text-primary underline-offset-2 hover:underline">
              Review them one at a time
            </a>
          ) : null}
        </p>
      </div>
      {error ? (
        <Notice tone="error" role="alert">
          {error}
        </Notice>
      ) : null}
      {snapshot.standing === null ? (
        <Notice tone={snapshot.standingRetry ? "info" : "warn"} data-standing="unavailable">
          {snapshot.standingNote ?? "standing facts pending"}
        </Notice>
      ) : null}
      {snapshot.standing && cards.length === 0 ? <Notice data-part="none">nothing waits for you</Notice> : null}
      {cards.map((card) => (
        <OwnerCardView key={card.address} card={card} link />
      ))}
    </main>
  );
}

export function WaitingPage() {
  const model = useModel();
  if (model.status === "ready")
    return <WaitingView snapshot={model.snapshot} graph={model.graph} error={model.error} />;
  return (
    <main className="mx-auto w-full max-w-3xl px-6 py-8" data-state={model.status === "failed" ? "error" : "loading"}>
      <Notice tone={model.status === "failed" ? "error" : "info"} role={model.status === "failed" ? "alert" : "status"}>
        {model.error ?? "loading"}
      </Notice>
    </main>
  );
}
