import { effect } from "@preact/signals-core";
import { render } from "lit-html";
import "./app.css";
import { inspectionLoader, standingLoader, watchVersions } from "./data/client";
import { createLive } from "./data/live";
import { registry } from "./registry/resolve";
import { shell } from "./shell/view";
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

effect(() => {
  render(shell(store.summary.value, store.error.value), host);
});
watchVersions((version) => void live.notify(version));
void live.refresh();
