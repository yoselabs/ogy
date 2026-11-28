import * as v from "valibot";
import {
  type AnswerRequest,
  type AnswerResponse,
  answerRequestSchema,
  answerResponseSchema,
} from "../contracts/answer";
import { describe } from "../contracts/common";
import { type Entry, entrySchema } from "../contracts/entry";
import { versionEventSchema } from "../contracts/events";
import { type Inspection, inspectionSchema } from "../contracts/inspection";
import { type Standing, standingSchema } from "../contracts/standing";

export type Fetcher = (path: string, init: RequestInit) => Promise<Response>;

export class DataError extends Error {
  constructor(
    readonly source: string,
    message: string,
    readonly status?: number,
  ) {
    super(`${source}: ${message}`);
  }
}

/** The status and, when the server sent `{"error": [lines]}`, its first line: the reason a page can show. */
async function failure(response: Response): Promise<string> {
  const code = `HTTP ${response.status}`;
  try {
    const body: unknown = await response.json();
    const lines = typeof body === "object" && body !== null ? (body as { error?: unknown }).error : undefined;
    const line = Array.isArray(lines) ? lines[0] : lines;
    return typeof line === "string" ? `${code}, ${line}` : code;
  } catch {
    return code;
  }
}

/** One conditional-GET loader per route: an unchanged ETag (304) returns the document already parsed. */
function loader<S extends v.GenericSchema>(path: string, schema: S, fetcher: Fetcher = (p, i) => fetch(p, i)) {
  let document: v.InferOutput<S> | null = null;
  let etag: string | null = null;
  return async (): Promise<v.InferOutput<S>> => {
    const headers: Record<string, string> = etag ? { "If-None-Match": etag } : {};
    const response = await fetcher(path, { credentials: "same-origin", cache: "no-cache", headers });
    if (response.status === 304 && document) return document;
    if (!response.ok) throw new DataError(path, await failure(response), response.status);
    const parsed = v.safeParse(schema, await response.json());
    if (!parsed.success) throw new DataError(path, describe(parsed.issues));
    document = parsed.output;
    etag = response.headers.get("ETag");
    return document;
  };
}

export const inspectionLoader = (fetcher?: Fetcher): (() => Promise<Inspection>) =>
  loader("/api/inspection", inspectionSchema, fetcher);
export const standingLoader = (fetcher?: Fetcher): (() => Promise<Standing>) =>
  loader("/api/standing", standingSchema, fetcher);

/** One entry by address (the address keeps its slashes, each segment escaped). A 404 is a `DataError` with `status` 404. */
export const entryLoader = (address: string, fetcher?: Fetcher): (() => Promise<Entry>) =>
  loader(`/api/entry/${address.split("/").map(encodeURIComponent).join("/")}`, entrySchema, fetcher);

export interface EventStream {
  addEventListener(type: string, listener: (event: MessageEvent<string>) => void): void;
  close(): void;
}

/** Listens for `version` frames on /api/events. The server sends one at once on every (re)connect, so no timer is needed. */
export function watchVersions(
  onVersion: (version: string) => void,
  open: () => EventStream = () => new EventSource("/api/events"),
): () => void {
  const stream = open();
  stream.addEventListener("version", (event) => {
    const parsed = v.safeParse(versionEventSchema, JSON.parse(event.data));
    if (parsed.success) onVersion(parsed.output.version);
  });
  return () => stream.close();
}

/** The server refused an answer (409: the page is stale, 400: a field is wrong): its lines, and nothing was written. */
class AnswerRefused extends Error {
  constructor(
    readonly lines: readonly string[],
    readonly status: number,
  ) {
    super(lines.join(" "));
  }
}

/** The error lines of a refusal body, else the bare status. */
async function refusalLines(response: Response): Promise<string[]> {
  try {
    const body: unknown = await response.json();
    const lines = typeof body === "object" && body !== null ? (body as { error?: unknown }).error : undefined;
    const list = (Array.isArray(lines) ? lines : [lines]).filter((line): line is string => typeof line === "string");
    if (list.length > 0) return list;
  } catch {
    // not JSON: the status says it
  }
  return [`HTTP ${response.status}`];
}

/** POST /api/answer: the request is checked by its contract first (nothing is sent for a blank paraphrase), the reply parsed. */
export function answerPoster(
  fetcher: Fetcher = (p, i) => fetch(p, i),
): (request: AnswerRequest) => Promise<AnswerResponse> {
  return async (request) => {
    const checked = v.safeParse(answerRequestSchema, request);
    if (!checked.success) throw new AnswerRefused([describe(checked.issues)], 400);
    const response = await fetcher("/api/answer", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(checked.output),
    });
    if (!response.ok) throw new AnswerRefused(await refusalLines(response), response.status);
    const parsed = v.safeParse(answerResponseSchema, await response.json());
    if (!parsed.success) throw new DataError("/api/answer", describe(parsed.issues));
    return parsed.output;
  };
}
