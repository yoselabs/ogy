import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import { vi } from "vitest";
import { Router } from "wouter";
import { memoryLocation } from "wouter/memory-location";
import { ModelProvider } from "../../src/app/providers/model";
import { Routes } from "../../src/app/routes";
import { TooltipProvider } from "../../src/ui/tooltip";
import { rawInspection, rawStanding } from "../fixtures";

// The real routes over a stubbed `fetch` that serves the tool-library documents the way the server does (the entry
// route answers 404 `{error}` for an address it does not know). Each test gets its own query client and location.

interface Served {
  readonly entry?: "ok" | "broken";
  /** Fields laid over the served standing document (e.g. a `start` for a knowledge base at zero). */
  readonly standing?: Record<string, unknown>;
}

function serve(options: Served): typeof fetch {
  const inspection = rawInspection() as { snapshot: { version: string }; entries: { address: string }[] };
  const standing = { ...(rawStanding() as object), ...options.standing, version: inspection.snapshot.version };
  const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status });
  return vi.fn(async (input: RequestInfo | URL) => {
    const path = String(input);
    if (path === "/api/inspection") return json(inspection);
    if (path === "/api/standing") return json(standing);
    if (path.startsWith("/api/entry/")) {
      if (options.entry === "broken") return json({ address: 3 });
      const address = decodeURIComponent(path.slice("/api/entry/".length));
      const found = inspection.entries.find((entry) => entry.address === address);
      return found ? json(found) : json({ error: "entry not found" }, 404);
    }
    return json({ error: "no route" }, 404);
  }) as unknown as typeof fetch;
}

export function renderAt(path: string, options: Served = {}) {
  vi.stubGlobal("fetch", serve(options));
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const { hook, history } = memoryLocation({ path, record: true });
  const rendered = render(
    <QueryClientProvider client={client}>
      <ModelProvider>
        <Router hook={hook}>
          <TooltipProvider>
            <Routes />
          </TooltipProvider>
        </Router>
      </ModelProvider>
    </QueryClientProvider>,
  );
  return Object.assign(rendered, { history });
}
