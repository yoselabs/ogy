import type { ReactNode } from "react";
import { Route, Switch } from "wouter";
import { AreaBoardPage } from "../features/area-board/AreaBoardPage";
import { EntryPage } from "../features/entry/EntryPage";
import { NotFound } from "../features/links/NotFound";
import { WaitingPage } from "../features/waiting/WaitingPage";
import { OverviewPage } from "../features/overview/OverviewPage";
import { QuickLookPanel } from "../features/quick-look/QuickLookPanel";
import { WalkPage } from "../features/walk/WalkPage";
import { DecisionRoute } from "./DecisionRoute";
import { ReviewRoute } from "./ReviewRoute";
import { OpenOnStart } from "./Start";
import { useModel } from "./providers/model";

// The URL is the view state, as hash routes: `/` the overview, `/board/<area>` an area's board (`*` every area),
// `/board/<area>/<address>` the board with that entry in focus, `/flow/<address>` the board of a workflow's area with the
// workflow selected, `/waiting` what waits for the owner, `/review` those decisions one at a time, `/decision/<address>` one decision and its answer form, `/entry/<address>` the page of one entry, `/walk/<workflow>` a walk through a workflow. Anything else says `not found` with the way home. The slices are composed here and only here.

/** A path segment as written in an address: each `%xx` escape decoded once. */
const decoded = (value: string | undefined): string => {
  try {
    return decodeURIComponent(value ?? "");
  } catch {
    return value ?? "";
  }
};

const refusal = (message: string, state: string): ReactNode => <NotFound what={message} state={state} />;

function Board({ area, target }: { area: string; target: string | null }) {
  return <AreaBoardPage area={area} target={target} overlay={<QuickLookPanel />} refusal={refusal} />;
}

function Flow({ address }: { address: string }) {
  const model = useModel();
  const area = model.status === "ready" ? (model.graph.node(address)?.area ?? "") : "";
  return <Board area={area} target={address} />;
}

export function Routes() {
  return (
    <>
      <OpenOnStart />
      <Pages />
    </>
  );
}

function Pages() {
  return (
    <Switch>
      <Route path="/">
        <OverviewPage />
      </Route>
      <Route path="/board/:area">{(params) => <Board area={decoded(params.area)} target={null} />}</Route>
      <Route path="/board/:area/*">
        {(params) => <Board area={decoded(params.area)} target={decoded(params["*"])} />}
      </Route>
      <Route path="/flow/*">{(params) => <Flow address={decoded(params["*"])} />}</Route>
      <Route path="/entry/*">{(params) => <EntryPage address={decoded(params["*"])} refusal={refusal} />}</Route>
      <Route path="/walk/*">{(params) => <WalkPage address={decoded(params["*"])} refusal={refusal} />}</Route>
      <Route path="/waiting">
        <WaitingPage />
      </Route>
      <Route path="/review">
        <ReviewRoute />
      </Route>
      <Route path="/decision/*">{(params) => <DecisionRoute address={decoded(params["*"])} />}</Route>
      <Route path="*?">{(params) => <NotFound what={`not found: /${decoded(params["*"])}`} />}</Route>
    </Switch>
  );
}
