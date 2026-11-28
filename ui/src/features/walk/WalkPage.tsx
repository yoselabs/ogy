import type { ReactNode } from "react";
import { useModel } from "../../app/providers/model";
import { Notice } from "../../ui/notice";
import { WalkView } from "./WalkView";

// The walk's container: the workflow must be an entry of kind workflow in the loaded document; anything else is a
// refusal, said by the shell's `not found` with the way home.

export function WalkPage({
  address,
  refusal,
}: {
  address: string;
  refusal: (message: string, state: string) => ReactNode;
}) {
  const model = useModel();
  if (model.status !== "ready") {
    return (
      <main
        className="shell mx-auto w-full max-w-3xl px-6 py-8"
        data-state={model.status === "failed" ? "error" : "loading"}
      >
        <Notice
          tone={model.status === "failed" ? "error" : "info"}
          role={model.status === "failed" ? "alert" : "status"}
        >
          {model.error ?? "loading"}
        </Notice>
      </main>
    );
  }
  const node = model.graph.node(address);
  if (!node) return refusal(`not found: ${address}`, "not-found");
  if (node.kind !== "workflow" || node.part) return refusal(`not a workflow: ${address}`, "not-found");
  return <WalkView key={address} workflow={address} snapshot={model.snapshot} graph={model.graph} />;
}
