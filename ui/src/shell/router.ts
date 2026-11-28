import type { ViewSpec } from "../registry/types";

// The URL is the view state: `#/flow/<address>` opens the flow view of a workflow. Views declare their route as a
// URLPattern pathname in the registry; the first canvas view whose pattern matches the hash wins, anything else is the overview.

export type Route = { readonly view: "overview" } | { readonly view: "flow"; readonly address: string };

export function routeOf(hash: string, views: readonly ViewSpec[]): Route {
  const pathname = hash.replace(/^#/, "") || "/";
  for (const spec of views) {
    if (spec.family !== "canvas") continue;
    const found = new URLPattern({ pathname: spec.route }).exec({ pathname });
    const address = found?.pathname.groups["0"];
    if (spec.id === "flow" && address) return { view: "flow", address: decodeURIComponent(address) };
  }
  return { view: "overview" };
}
