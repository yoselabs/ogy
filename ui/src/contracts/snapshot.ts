import type { Inspection } from "./inspection";
import type { Standing } from "./standing";

/** One immutable pair: the standing facts are present only when they describe the inspection's own version. */
export interface Snapshot {
  readonly version: string;
  readonly inspection: Inspection;
  readonly standing: Standing | null;
  /** Why the standing facts are missing (the structure still shows): `standing unavailable: <reason>`, else null. */
  readonly standingNote: string | null;
  /** Attempts made while the repository lock was held by another ogy process (0 or absent: none): a quiet retry, no error. */
  readonly standingRetry?: number;
}
