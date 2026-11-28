import { QueryClient, queryOptions, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { answerPoster, entryLoader, inspectionLoader, standingLoader, watchVersions } from "./client";
import type { Snapshot } from "../contracts/snapshot";
import { loadSnapshot, standingBackoff } from "./snapshot";

// Server data as queries. The snapshot is one query over both endpoints (the inspection, then the standing facts of the
// same version); `/api/events` frames invalidate it, and only when the announced version is not the one held.

const queryKeys = { snapshot: ["snapshot"] as const, entry: ["entry"] as const };

const loaders = { loadInspection: inspectionLoader(), loadStanding: standingLoader() };

const snapshotQuery = queryOptions({
  queryKey: queryKeys.snapshot,
  queryFn: ({ client }) => loadSnapshot(loaders, client.getQueryData<Snapshot>(queryKeys.snapshot)),
  staleTime: Number.POSITIVE_INFINITY,
  retry: false,
  refetchOnWindowFocus: false,
  // the repository lock is held by another ogy process: ask again after a short backoff, keeping the last good facts
  refetchInterval: (query) => {
    const attempt = query.state.data?.standingRetry ?? 0;
    return attempt > 0 ? standingBackoff(attempt) : false;
  },
});

/** One entry of `/api/entry/<address>`; reloaded with the snapshot when the version moves. */
export const useEntry = (address: string) =>
  useQuery({
    queryKey: [...queryKeys.entry, address],
    queryFn: entryLoader(address),
    staleTime: Number.POSITIVE_INFINITY,
    retry: false,
    refetchOnWindowFocus: false,
  });

export const createQueryClient = (): QueryClient => new QueryClient();

const postAnswer = answerPoster();

/** Records one answer; on success the snapshot is read again, so the decision leaves the waiting list. */
export function useAnswer() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: postAnswer,
    onSuccess: () => client.invalidateQueries({ queryKey: queryKeys.snapshot }),
  });
}

export const useSnapshot = () => useQuery(snapshotQuery);

/** Listens to /api/events for the life of the page: a version other than the held one reloads the snapshot. */
export function useVersionEvents(client: QueryClient): void {
  useEffect(
    () =>
      watchVersions((version) => {
        // before the first load there is nothing held: that load reads the newest version anyway
        const held = client.getQueryData(snapshotQuery.queryKey);
        if (held && held.version !== version) {
          void client.invalidateQueries({ queryKey: queryKeys.snapshot });
          void client.invalidateQueries({ queryKey: queryKeys.entry });
        }
      }),
    [client],
  );
}
