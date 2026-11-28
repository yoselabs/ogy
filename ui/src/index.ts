import "./app.css";
import "./area.css";
import "./hats.css";
import { inspectionLoader, standingLoader, watchVersions } from "./data/client";
import { createLive } from "./data/live";
import { registry } from "./registry/resolve";
import { startHost } from "./shell/host";
import { createStore } from "./store/store";

const host = document.getElementById("app");
if (!host) throw new Error("index.html has no #app");

const store = createStore(registry);
const live = createLive({
  loadInspection: inspectionLoader(),
  loadStanding: standingLoader(),
  onSnapshot: store.accept,
  onError: store.fail,
});

startHost(host, store, registry);
watchVersions((version) => void live.notify(version));
void live.refresh();
