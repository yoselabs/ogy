import { describe, expect, it } from "vitest";
import { DataError, inspectionLoader, standingLoader, watchVersions } from "../src/api/client";
import { isLockBusy, loadSnapshot, standingBackoff } from "../src/api/snapshot";
import { inspection, rawInspection, standing } from "./fixtures";

const json = (body: unknown, headers: Record<string, string> = {}, status = 200) =>
  new Response(JSON.stringify(body), { status, headers });

describe("loader", () => {
  it("sends the ETag back and keeps the parsed document on a 304", async () => {
    const seen: (string | undefined)[] = [];
    const load = inspectionLoader(async (_path, init) => {
      seen.push((init.headers as Record<string, string>)["If-None-Match"]);
      return seen.length === 1 ? json(rawInspection(), { ETag: '"a"' }) : new Response(null, { status: 304 });
    });
    const first = await load();
    expect(await load()).toBe(first);
    expect(seen).toEqual([undefined, '"a"']);
  });
});

describe("snapshot", () => {
  const doc = inspection();
  const facts = standing();

  it("loads the inspection first, then the standing facts of the same version", async () => {
    const calls: string[] = [];
    const snapshot = await loadSnapshot({
      loadInspection: async () => {
        calls.push("inspection");
        return doc;
      },
      loadStanding: async () => {
        calls.push("standing");
        return { ...facts, version: doc.snapshot.version };
      },
    });
    expect(calls).toEqual(["inspection", "standing"]);
    expect(snapshot.version).toBe(doc.snapshot.version);
    expect(snapshot.standing?.version).toBe(doc.snapshot.version);
    expect(snapshot.standingNote).toBeNull();
  });

  it("shows the structure without standing facts when the standing route fails, and says why", async () => {
    const snapshot = await loadSnapshot({
      loadInspection: async () => doc,
      loadStanding: async () => {
        throw new DataError("/api/standing", "HTTP 400, ogy.yml names no land branch");
      },
    });
    expect(snapshot.standing).toBeNull();
    expect(snapshot.standingNote).toBe("standing unavailable: /api/standing: HTTP 400, ogy.yml names no land branch");
  });

  it("treats the held repository lock as a quiet retry and keeps the last good standing facts", async () => {
    const busy = standingLoader(async () =>
      json({ error: ["refused: another ogy operation holds the repository lock; retry after it finishes"] }, {}, 400),
    );
    const loaders = { loadInspection: async () => doc, loadStanding: busy };
    const first = await loadSnapshot(loaders);
    expect(first.standing).toBeNull();
    expect(first.standingRetry).toBe(1);
    expect(first.standingNote).toContain("retrying");
    expect(first.standingNote).not.toContain("unavailable");
    const good = { ...first, standing: { ...facts, version: doc.snapshot.version }, standingNote: null };
    const second = await loadSnapshot(loaders, good);
    expect(second.standing).toBe(good.standing);
    expect(second.standingNote).toBeNull();
    expect(second.standingRetry).toBe(2);
    const other = await loadSnapshot(loaders, { ...good, standing: { ...facts, version: "older" } });
    expect(other.standing).toBeNull();
  });

  it("backs off from half a second to five", () => {
    expect([1, 2, 3, 4, 5, 9].map(standingBackoff)).toEqual([500, 1000, 2000, 4000, 5000, 5000]);
    expect(isLockBusy(new Error("/api/standing: HTTP 400, ogy.yml names no land branch"))).toBe(false);
  });

  it("reads the reason the server gives for a refused route", async () => {
    const refused = standingLoader(async () => json({ error: ["ogy.yml names no land branch"] }, {}, 400));
    await expect(refused()).rejects.toThrow("HTTP 400, ogy.yml names no land branch");
  });

  it("withholds standing facts of another version than the entries", async () => {
    const snapshot = await loadSnapshot({
      loadInspection: async () => doc,
      loadStanding: async () => ({ ...facts, version: "other" }),
    });
    expect(snapshot.standing).toBeNull();
    expect(snapshot.standingNote).toBeNull();
  });

  it("fails when the inspection does", async () => {
    await expect(
      loadSnapshot({
        loadInspection: async () => {
          throw new Error("down");
        },
        loadStanding: async () => facts,
      }),
    ).rejects.toThrow("down");
  });
});

describe("event stream", () => {
  it("passes a version frame on and ignores a malformed one", () => {
    const listeners: ((event: MessageEvent<string>) => void)[] = [];
    let closed = false;
    const got: string[] = [];
    const stop = watchVersions(
      (version) => got.push(version),
      () => ({
        addEventListener: (_type, listener) => void listeners.push(listener),
        close: () => {
          closed = true;
        },
      }),
    );
    listeners[0]?.({ data: '{"version":"abc"}' } as MessageEvent<string>);
    listeners[0]?.({ data: '{"nope":1}' } as MessageEvent<string>);
    stop();
    expect(got).toEqual(["abc"]);
    expect(closed).toBe(true);
  });
});
