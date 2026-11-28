import type { Hat, ViewSpec } from "./types";

// A hat says how each kind shows on the canvas; a kind it does not list opens as a quick look. Add a hat: add a row.
export const HATS: readonly Hat[] = [
  {
    id: "business",
    label: "Business",
    key: "1",
    kinds: { goal: "card", pain: "card", actor: "card", capability: "card", workflow: "card", decision: "card" },
  },
  {
    id: "software",
    label: "Software",
    key: "2",
    kinds: { workflow: "card", interface: "card", handler: "card", dependency: "card", entity: "card", rule: "card" },
  },
  { id: "everything", label: "Everything", key: "3", kinds: {} },
];

// Views are declared, not wired. The generic entry view is the fallback for any kind and route.
export const VIEWS: readonly ViewSpec[] = [
  { id: "overview", family: "page", route: "/" },
  { id: "area", family: "page", route: "/:layer/:area" },
  { id: "entry", family: "page", route: "/:layer/:area/:kind/:key", fallback: true },
  { id: "canvas", family: "canvas", route: "/canvas" },
  { id: "board", family: "canvas", route: "/board/:area" },
  { id: "flow", family: "canvas", route: "/flow/*" },
];
