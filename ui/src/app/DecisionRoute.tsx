import { AnswerPanel } from "../features/answer/AnswerPanel";
import { NotFound } from "../features/links/NotFound";
import { OwnerCardView } from "../features/waiting/OwnerCardView";
import { ownerCard } from "../features/waiting/ownerCard";
import { Notice } from "../ui/notice";
import { useModel } from "./providers/model";

// `#/decision/<address>`: one decision as its card, with the answer form while it waits. The two slices (the card, the form)
// are composed here and only here.

export function DecisionRoute({ address }: { address: string }) {
  const model = useModel();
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
  const card = ownerCard(address, model.snapshot, model.graph);
  if (!card) return <NotFound what={`not a decision: ${address}`} />;
  return (
    <main
      className="mx-auto flex w-full max-w-3xl flex-col gap-4 px-6 py-8"
      data-state="ready"
      data-version={model.snapshot.version}
    >
      {model.error ? (
        <Notice tone="error" role="alert">
          {model.error}
        </Notice>
      ) : null}
      {model.snapshot.standing === null ? (
        <Notice tone={model.snapshot.standingRetry ? "info" : "warn"} data-standing="unavailable">
          {model.snapshot.standingNote ?? "standing facts pending"}: whether it waits is not known, so no answer is
          offered.
        </Notice>
      ) : null}
      <OwnerCardView card={card}>
        <AnswerPanel
          decision={card.address}
          version={model.snapshot.version}
          waiting={card.waiting}
          choices={card.options.map(({ key, label }) => ({ key, label }))}
        />
      </OwnerCardView>
    </main>
  );
}
