import { QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { Router } from "wouter";
import { useHashLocation } from "wouter/use-hash-location";
import { createQueryClient, useVersionEvents } from "../../api/queries";
import { TooltipProvider } from "../../ui/tooltip";
import { ModelProvider } from "./model";

const client = createQueryClient();

function Live({ children }: { children: ReactNode }) {
  useVersionEvents(client);
  return children;
}

/** Everything the pages stand on: server data (TanStack Query, refreshed by /api/events), the hash router, tooltips. */
export function Providers({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={client}>
      <Live>
        <ModelProvider>
          <Router hook={useHashLocation}>
            <TooltipProvider>{children}</TooltipProvider>
          </Router>
        </ModelProvider>
      </Live>
    </QueryClientProvider>
  );
}
