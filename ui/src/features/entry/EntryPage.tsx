import type { ReactNode } from "react";
import { DataError } from "../../api/client";
import { useEntry } from "../../api/queries";
import { useModel } from "../../app/providers/model";
import { Notice } from "../../ui/notice";
import { EntryView } from "./EntryView";

// The entry page's container: the entry from `/api/entry/<address>` (parsed by its contract), the document and standing
// facts from the model. An address the server does not know is a refusal, said by the shell's `not found` with the way home.

function Pending({ state, children }: { state: "loading" | "error"; children: ReactNode }) {
  return (
    <main className="shell mx-auto w-full max-w-5xl px-6 py-8" data-state={state}>
      <Notice tone={state === "error" ? "error" : "info"} role={state === "error" ? "alert" : "status"}>
        {children}
      </Notice>
    </main>
  );
}

export function EntryPage({
  address,
  refusal,
}: {
  address: string;
  refusal: (message: string, state: string) => ReactNode;
}) {
  const model = useModel();
  const entry = useEntry(address);
  if (entry.error instanceof DataError && entry.error.status === 404)
    return refusal(`not found: ${address}`, "not-found");
  if (entry.error) return <Pending state="error">{entry.error.message}</Pending>;
  if (model.status === "failed") return <Pending state="error">{model.error}</Pending>;
  if (!entry.data || model.status !== "ready") return <Pending state="loading">loading</Pending>;
  return <EntryView entry={entry.data} snapshot={model.snapshot} graph={model.graph} />;
}
