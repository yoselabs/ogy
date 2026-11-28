import type { Inspection } from "../contracts/inspection";
import type { Snapshot } from "../contracts/snapshot";
import type { Standing } from "../contracts/standing";

export interface SnapshotLoaders {
  loadInspection(): Promise<Inspection>;
  loadStanding(): Promise<Standing>;
}

/**
 * One snapshot: the inspection first, then the standing facts, so a page never shows facts of a newer version than its
 * entries. A standing document of another version, or one that fails, leaves the structure showing (with a note).
 */
export async function loadSnapshot(loaders: SnapshotLoaders): Promise<Snapshot> {
  const inspection = await loaders.loadInspection();
  const version = inspection.snapshot.version;
  let standing: Standing | null = null;
  let standingNote: string | null = null;
  try {
    const facts = await loaders.loadStanding();
    standing = facts.version === version ? facts : null;
  } catch (failure) {
    standingNote = `standing unavailable: ${failure instanceof Error ? failure.message : String(failure)}`;
  }
  return { version, inspection, standing, standingNote };
}
