import type { ReactNode } from "react";
import { flushSync } from "react-dom";
import { createRoot, type Root } from "react-dom/client";

// The one place that hands paint to the DOM: a React root per host element (an svg or a `g`), kept so a second paint into
// the same host reconciles against the first by key instead of redrawing it. Paint into a host is synchronous (the board's
// layers and the harness read the DOM right after), except where the caller is itself inside a React effect.

const roots = new WeakMap<Element, Root>();

export function mountInto(host: Element, node: ReactNode, sync = true): void {
  let root = roots.get(host);
  if (!root) {
    root = createRoot(host);
    roots.set(host, root);
  }
  const target = root;
  if (sync) flushSync(() => target.render(node));
  else target.render(node);
}

export function unmountFrom(host: Element): void {
  const root = roots.get(host);
  if (!root) return;
  roots.delete(host);
  root.unmount();
}
