import type { ViewSpec } from "../registry/types";

// The URL is the view state: `#/flow/<address>` opens the flow view of a workflow. Views declare their route as a
// URLPattern pathname in the registry; the first canvas view whose pattern matches the hash wins and its captured groups
// are the view's params. A hash that matches nothing is the overview (`view: null`).

export interface Route {
  readonly view: string | null;
  readonly params: readonly string[];
  /** The hash matched no route (and is not the overview): the page says `not found`. */
  readonly unknown?: string;
}

/** The groups in the order the pattern names them (a wildcard is `0`, `1`, ...): integer-like keys would otherwise sort first. */
function groupNames(route: string): string[] {
  let wildcard = 0;
  return [...route.matchAll(/:(\w+)|\*/g)].map((match) => match[1] ?? String(wildcard++));
}

export function routeOf(hash: string, views: readonly ViewSpec[]): Route {
  const pathname = hash.replace(/^#/, "") || "/";
  for (const spec of views) {
    if (spec.family !== "canvas") continue;
    const found = new URLPattern({ pathname: spec.route }).exec({ pathname });
    if (found) {
      return {
        view: spec.id,
        params: groupNames(spec.route).map((name) => decodeURIComponent(found.pathname.groups[name] ?? "")),
      };
    }
  }
  return pathname === "/" ? { view: null, params: [] } : { view: null, params: [], unknown: pathname };
}
