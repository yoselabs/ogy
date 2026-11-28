import type { Inspection, Standing } from "./schema";

/** One immutable pair: the standing facts are present only when they describe the inspection's own version. */
export interface Snapshot {
  readonly version: string;
  readonly inspection: Inspection;
  readonly standing: Standing | null;
}

export interface Live {
  /** The server announced a version; reload only when it is not the one held. */
  notify(version: string): Promise<void>;
  refresh(): Promise<void>;
}

export interface LiveDeps {
  loadInspection(): Promise<Inspection>;
  loadStanding(): Promise<Standing>;
  onSnapshot(snapshot: Snapshot): void;
  onError(error: unknown): void;
}

/**
 * Reload on `version` events: the inspection first, then the standing facts, so a page never shows facts of a newer
 * version than its entries. One load runs at a time; a version announced meanwhile triggers one more.
 */
export function createLive(deps: LiveDeps): Live {
  let loaded: string | null = null;
  let latest: string | null = null;
  let running: Promise<void> | null = null;

  async function load(): Promise<void> {
    const asked = latest;
    try {
      const inspection = await deps.loadInspection();
      const standing = await deps.loadStanding();
      const version = inspection.snapshot.version;
      loaded = version;
      deps.onSnapshot({ version, inspection, standing: standing.version === version ? standing : null });
    } catch (error) {
      deps.onError(error);
      return;
    }
    // A newer version came in while this one loaded; one more pass, never a loop on a version the server cannot serve.
    if (latest !== null && latest !== asked && latest !== loaded) await load();
  }

  function refresh(): Promise<void> {
    running ??= load().finally(() => {
      running = null;
    });
    return running;
  }

  return {
    refresh,
    notify(version) {
      latest = version;
      return version === loaded ? Promise.resolve() : refresh();
    },
  };
}
