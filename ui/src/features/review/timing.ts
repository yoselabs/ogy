import { LOG_TIMING, TIMING_KEEP, TIMING_KEY } from "./config";

// A local timing log: per answer, how long the decision was open and whether the answer differs from the proposal. It lives in
// this browser only (memory, and localStorage when it works) and nothing reads it yet; it never leaves the page.

export interface TimingRow {
  readonly decision: string;
  readonly option: string;
  /** Milliseconds from the decision shown to the answer sent. */
  readonly ms: number;
  /** The option the proposal named; null when the decision had no proposal. */
  readonly proposed: string | null;
  /** True when the answer is not the proposed option; null when there was no proposal. */
  readonly changedFromProposal: boolean | null;
  readonly proposalShown: boolean;
  readonly at: string;
}

let memory: TimingRow[] = [];

function stored(): TimingRow[] | null {
  try {
    const raw = globalThis.localStorage?.getItem(TIMING_KEY);
    const parsed: unknown = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? (parsed as TimingRow[]) : null;
  } catch {
    return null;
  }
}

/** Every row kept so far: those in localStorage when it works, else those held in memory. */
export const timingRows = (): readonly TimingRow[] => {
  const kept = stored();
  return kept !== null && kept.length > 0 ? kept : memory;
};

export function logTiming(row: TimingRow): void {
  if (!LOG_TIMING) return;
  memory = [...memory, row].slice(-TIMING_KEEP);
  try {
    globalThis.localStorage?.setItem(TIMING_KEY, JSON.stringify([...(stored() ?? []), row].slice(-TIMING_KEEP)));
  } catch {
    // storage is blocked or full: the memory copy stands
  }
}

/** The row for one answer; `changedFromProposal` is null without a proposal. */
export function timingRow(args: {
  decision: string;
  option: string;
  opened: number;
  now: number;
  proposed: string | null;
  proposalShown: boolean;
}): TimingRow {
  return {
    decision: args.decision,
    option: args.option,
    ms: Math.max(0, Math.round(args.now - args.opened)),
    proposed: args.proposed,
    changedFromProposal: args.proposed === null ? null : args.proposed !== args.option,
    proposalShown: args.proposalShown,
    at: new Date(args.now).toISOString(),
  };
}
