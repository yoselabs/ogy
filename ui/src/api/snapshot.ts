import type { Inspection } from "../contracts/inspection";
import type { Snapshot } from "../contracts/snapshot";
import type { Standing } from "../contracts/standing";

export interface SnapshotLoaders {
  loadInspection(): Promise<Inspection>;
  loadStanding(): Promise<Standing>;
}

/** The server's transient refusal while another ogy process holds the repository lock: wait and ask again, it is no fault. */
export function isLockBusy(failure: unknown): boolean {
  return failure instanceof Error && /HTTP 400/.test(failure.message) && /repository lock/.test(failure.message);
}

/** Milliseconds to wait before attempt `n` (1-based) of the standing facts: 0.5 s, doubling, at most 5 s. */
export const standingBackoff = (attempt: number): number => Math.min(500 * 2 ** Math.max(0, attempt - 1), 5000);

/**
 * One snapshot: the inspection first, then the standing facts, so a page never shows facts of a newer version than its
 * entries. A standing document of another version, or one that fails, leaves the structure showing (with a note).
 * When the standing facts are refused only because the repository lock is held, that is a quiet retry (`standingRetry`
 * counts the attempts) and the last good facts of the same version, `previous`, keep showing meanwhile.
 */
export async function loadSnapshot(loaders: SnapshotLoaders, previous?: Snapshot | null): Promise<Snapshot> {
  const inspection = await loaders.loadInspection();
  const version = inspection.snapshot.version;
  let standing: Standing | null = null;
  let standingNote: string | null = null;
  let standingRetry = 0;
  try {
    const facts = await loaders.loadStanding();
    standing = facts.version === version ? facts : null;
  } catch (failure) {
    if (isLockBusy(failure)) {
      standingRetry = (previous?.standingRetry ?? 0) + 1;
      standing = previous?.standing && previous.standing.version === version ? previous.standing : null;
      standingNote = standing
        ? null
        : "standing facts are loading: another ogy operation holds the repository, retrying";
    } else {
      standingNote = `standing unavailable: ${failure instanceof Error ? failure.message : String(failure)}`;
    }
  }
  return { version, inspection, standing, standingNote, standingRetry };
}
