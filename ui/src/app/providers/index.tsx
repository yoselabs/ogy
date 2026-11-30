import { QueryClientProvider } from "@tanstack/react-query";
import { type ReactNode, useEffect } from "react";
import { Router, useLocation } from "wouter";
import { createQueryClient, useVersionEvents } from "../../api/queries";
import { TooltipProvider } from "../../ui/tooltip";
import { ModelProvider } from "./model";

const client = createQueryClient();

/** An old `#/path` URL loads as `/path`: the address bar is rewritten before the first render, without a new history entry. */
export function adoptLegacyHash(): void {
  const { hash, pathname, search } = window.location;
  if (hash.startsWith("#/") && pathname === "/" && search === "") window.history.replaceState(null, "", hash.slice(1));
}
if (typeof window !== "undefined") adoptLegacyHash();

const OUTSIDE = /^\/(api|assets|mcp)\/|^\/icon\.svg$/;

/** A click on a link inside the app moves the router instead of reloading the page (the links are plain `<a href="/...">`). */
function Links() {
  const [, navigate] = useLocation();
  useEffect(() => {
    const onClick = (event: MouseEvent) => {
      if (
        event.defaultPrevented ||
        event.button !== 0 ||
        event.metaKey ||
        event.ctrlKey ||
        event.shiftKey ||
        event.altKey
      )
        return;
      const anchor = event.target instanceof Element ? event.target.closest("a[href]") : null;
      if (!anchor || (anchor.getAttribute("target") ?? "_self") !== "_self" || anchor.hasAttribute("download")) return;
      const url = new URL(anchor.getAttribute("href") ?? "", window.location.href); // an SVG anchor has no string .href
      if (url.origin !== window.location.origin || OUTSIDE.test(url.pathname)) return;
      event.preventDefault();
      navigate(url.pathname + url.search + url.hash);
    };
    document.addEventListener("click", onClick);
    return () => document.removeEventListener("click", onClick);
  }, [navigate]);
  return null;
}

function Live({ children }: { children: ReactNode }) {
  useVersionEvents(client);
  return children;
}

/** Everything the pages stand on: server data (TanStack Query, refreshed by /api/events), the history router, tooltips. */
export function Providers({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={client}>
      <Live>
        <ModelProvider>
          <Router>
            <Links />
            <TooltipProvider>{children}</TooltipProvider>
          </Router>
        </ModelProvider>
      </Live>
    </QueryClientProvider>
  );
}
