import type { ViewSpec } from "../registry/types";

// The URL is the view state: `#/flow/<address>` opens the flow view of a workflow. Views declare their route as a
// URLPattern pathname in the registry; the first canvas view whose pattern matches the hash wins and its captured groups
// are the view's params. A hash that matches nothing is the overview (`view: null`).

export interface Route {
  readonly view: string | null;
  readonly params: readonly string[];
}

export function routeOf(hash: string, views: readonly ViewSpec[]): Route {
  const pathname = hash.replace(/^#/, "") || "/";
  for (const spec of views) {
    if (spec.family !== "canvas") continue;
    const found = new URLPattern({ pathname: spec.route }).exec({ pathname });
    if (found) {
      return {
        view: spec.id,
        params: Object.values(found.pathname.groups).map((value) => decodeURIComponent(value ?? "")),
      };
    }
  }
  return { view: null, params: [] };
}
