import { useMemo } from "react";
import type { Graph } from "../engine/graph/toGraph";
import type { SimilarCandidate } from "../features/review/similar";
import { ReviewDeck } from "../features/review/ReviewPage";
import { AreaBadge } from "../features/waiting/AreaBadge";
import { OwnerOptionDetail } from "../features/waiting/OwnerCardView";
import { ownerCard, waitingCards } from "../features/waiting/ownerCard";
import { Notice } from "../ui/notice";
import { useModel } from "./providers/model";

// `/review`: the review deck (features/review) given the owner cards and the pieces drawn by features/waiting (the area badge,
// the change chips of an option). The two slices meet here and only here.

/** Every decision as the similarity scorer reads it, and the glossary's words (the terms of the inspection). */
function similarInput(graph: Graph): { candidates: SimilarCandidate[]; glossary: string[] } {
  const nodes = [...graph.nodes.values()];
  const text = (value: unknown): string | null => (typeof value === "string" && value.trim() !== "" ? value : null);
  const candidates = nodes
    .filter((node) => node.kind === "decision" && !node.part)
    .map((node) => {
      const fields = (node.fields ?? {}) as Record<string, unknown>;
      return {
        address: node.id,
        area: `${node.layer}/${node.area}`,
        question: text(fields.question) ?? node.sentence ?? node.id,
        context: text(fields.context),
        optionLabels: nodes
          .filter((child) => child.parent === node.id && child.kind === "option")
          .map((child) => text((child.fields as Record<string, unknown> | undefined)?.label) ?? ""),
        sets: [...new Set(graph.settled(node.id).map((row) => row.target))],
      };
    });
  const glossary = nodes
    .filter((node) => node.kind === "term")
    .flatMap((node) => text((node.fields as Record<string, unknown> | undefined)?.word) ?? []);
  return { candidates, glossary };
}

export function ReviewRoute() {
  const model = useModel();
  const waiting = useMemo(() => (model.status === "ready" ? waitingCards(model.snapshot, model.graph) : []), [model]);
  const similar = useMemo(() => (model.status === "ready" ? similarInput(model.graph) : undefined), [model]);
  if (model.status !== "ready") {
    return (
      <main className="mx-auto w-full max-w-3xl px-6 py-8" data-state={model.status === "failed" ? "error" : "loading"}>
        <Notice
          tone={model.status === "failed" ? "error" : "info"}
          role={model.status === "failed" ? "alert" : "status"}
        >
          {model.error ?? "loading"}
        </Notice>
      </main>
    );
  }
  const { snapshot, graph } = model;
  if (snapshot.standing === null) {
    return (
      <main className="mx-auto w-full max-w-3xl px-6 py-8" data-state="ready" data-standing="unavailable">
        <Notice tone={snapshot.standingRetry ? "info" : "warn"}>
          {snapshot.standingNote ?? "standing facts pending"}: what waits is not known, so no answer is offered.
        </Notice>
      </main>
    );
  }
  return (
    <ReviewDeck
      waiting={waiting}
      lookup={(address) => ownerCard(address, snapshot, graph)}
      version={snapshot.version}
      similar={similar}
      badge={(card) => <AreaBadge layer={card.layer} area={card.area} />}
      detail={(card, key) => {
        const option = ownerCard(card.address, snapshot, graph)?.options.find((item) => item.key === key);
        return option ? <OwnerOptionDetail option={option} /> : null;
      }}
    />
  );
}
