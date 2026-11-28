import { inspectionClient, standingClient } from "./api.js";
import { createStore } from "./state.js";
import { mountBreadcrumb } from "./shell/breadcrumb.js";
import { mountHeader } from "./shell/header.js";
import { createLive } from "./shell/live.js";
import { mountRail } from "./shell/rail.js";
import { createRouter } from "./shell/router.js";
import { followSystemTheme } from "./shell/theme.js";
import { createSpotlight } from "./spotlight/controller.js";
import { mountStatusStrip } from "./shell/status-strip.js";
import { words } from "./ui/words.js";
import { areaRoute } from "./views/area.js";
import { decisionRoute } from "./views/decision.js";
import { lifecycleRoute } from "./views/lifecycle.js";
import { owedRoute } from "./views/owed.js";
import { flowRoute } from "./views/flow.js";
import { mountNotFound } from "./views/not-found.js";
import { waitingRoute } from "./views/waiting.js";
import { mapRoutes } from "./views/map.js";
import { mountSearch } from "./views/search.js";
import { sketchRoute } from "./sketch/view.js";

export const store = createStore();
const inspection = { error: null };
const loadInspection = inspectionClient();
const loadStanding = standingClient();
// One reload brings the inspection and the standing facts of the same version together, so the waiting and owed facts stay on screen.
const live = createLive(async () => {
  const document = await loadInspection();
  if (document.snapshot.version !== store.getState().version) {
    inspection.error = null;
    store.dispatch({ type: "applyDocument", document });
  }
  return loadStanding();
});
const board = [{ text: words.board, href: "#/" }];
// Every page of the board is one entry here; a route no entry claims is the not-found page.
const routes = [...mapRoutes, decisionRoute, waitingRoute, areaRoute, lifecycleRoute, owedRoute, flowRoute, sketchRoute];
const fallback = { layer: null, mount: mountNotFound, crumbs: () => [...board, { text: words.notFound }] };
const router = createRouter(routes, fallback);

followSystemTheme();
const part = (id) => document.getElementById(id);
const spotlight = createSpotlight({ router, main: part("main"), onVersion: (version) => live.notify(version) });
const context = { router, live, store, inspection, spotlight };
mountHeader(part("header"), context);
mountStatusStrip(part("strip"), context);
mountBreadcrumb(part("crumb"), context);
mountRail(part("rail"), context);
mountSearch(context);

let path = null;
let unmount = null;
function show(route) {
  if (route.path === path) return;
  path = route.path;
  unmount?.();
  unmount = router.resolve(route.path).mount(part("main"), { ...context, route }) || null;
}
router.subscribe(show);
show(router.current());

// The inspection document goes first: the standing facts hold the repository lock for as long as the KB takes to count.
try {
  store.dispatch({ type: "applyDocument", document: await loadInspection() });
} catch (error) {
  inspection.error = error;
  path = null;
  show(router.current());
}
live.start();
