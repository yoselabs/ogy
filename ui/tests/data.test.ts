import * as v from "valibot";
import { describe, expect, it } from "vitest";
import { DataError, inspectionLoader, standingLoader, watchVersions } from "../src/data/client";
import { fieldIssues } from "../src/data/derive";
import { createLive, type Snapshot } from "../src/data/live";
import { inspectionSchema, standingSchema } from "../src/data/schema";
import { inspection, rawInspection, rawStanding, standing } from "./fixtures";

const json = (body: unknown, headers: Record<string, string> = {}, status = 200) =>
  new Response(JSON.stringify(body), { status, headers });

describe("schemas", () => {
  it("accept the real inspection and standing documents of the tool library", () => {
    expect(v.safeParse(inspectionSchema, rawInspection()).success).toBe(true);
    expect(v.safeParse(standingSchema, rawStanding()).success).toBe(true);
  });

  it("reject a broken shape and name the path", async () => {
    const broken = structuredClone(rawInspection()) as { entries: { address?: unknown }[] };
    broken.entries[3] = { ...broken.entries[3], address: 7 };
    const parsed = v.safeParse(inspectionSchema, broken);
    expect(parsed.success).toBe(false);
    const load = inspectionLoader(async () => json(broken));
    await expect(load()).rejects.toThrow(/entries\.3\.address/);
    await expect(inspectionLoader(async () => json({ ...(rawInspection() as object), schema: 3 }))()).rejects.toThrow(
      DataError,
    );
    await expect(standingLoader(async () => json({ totals: {} }))()).rejects.toThrow(/\/api\/standing/);
  });

  it("derive per-kind field checks from the document's own ontology", () => {
    expect(fieldIssues(inspection())).toEqual([]);
    const broken = structuredClone(inspection());
    const actor = broken.entries.find((entry) => entry.kind === "actor");
    if (!actor) throw new Error("fixture has no actor");
    (actor.fields as Record<string, unknown>).nature = "robot";
    expect(fieldIssues(broken)).toEqual([`${actor.address}: nature`]);
  });
});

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

describe("live reload", () => {
  const doc = inspection();
  const facts = standing();
  const setup = (versions: { inspection: string[]; standing: string[] }) => {
    const calls: string[] = [];
    const snapshots: Snapshot[] = [];
    const errors: unknown[] = [];
    const live = createLive({
      loadInspection: async () => {
        calls.push("inspection");
        return { ...doc, snapshot: { ...doc.snapshot, version: versions.inspection.shift() ?? "v1" } };
      },
      loadStanding: async () => {
        calls.push("standing");
        return { ...facts, version: versions.standing.shift() ?? "v1" };
      },
      onSnapshot: (snapshot) => snapshots.push(snapshot),
      onError: (error) => errors.push(error),
    });
    return { live, calls, snapshots, errors };
  };

  it("reloads the inspection first, then the standing facts, on a version event", async () => {
    const { live, calls, snapshots } = setup({ inspection: ["v2"], standing: ["v2"] });
    await live.notify("v2");
    expect(calls).toEqual(["inspection", "standing"]);
    expect(snapshots[0]).toMatchObject({ version: "v2" });
    expect(snapshots[0]?.standing?.version).toBe("v2");
  });

  it("does not reload for the version it already holds", async () => {
    const { live, calls } = setup({ inspection: ["v1"], standing: ["v1"] });
    await live.refresh();
    await live.notify("v1");
    expect(calls).toEqual(["inspection", "standing"]);
  });

  it("shows the structure without standing facts when the standing route fails, and says why", async () => {
    const snapshots: Snapshot[] = [];
    const live = createLive({
      loadInspection: async () => doc,
      loadStanding: async () => {
        throw new DataError("/api/standing", "HTTP 400, ogy.yml names no land branch");
      },
      onSnapshot: (snapshot) => snapshots.push(snapshot),
      onError: () => undefined,
    });
    await live.refresh();
    expect(snapshots[0]?.standing).toBeNull();
    expect(snapshots[0]?.standingNote).toBe(
      "standing unavailable: /api/standing: HTTP 400, ogy.yml names no land branch",
    );
  });

  it("reads the reason the server gives for a refused route", async () => {
    const refused = standingLoader(async () => json({ error: ["ogy.yml names no land branch"] }, {}, 400));
    await expect(refused()).rejects.toThrow("HTTP 400, ogy.yml names no land branch");
  });

  it("withholds standing facts of another version than the entries", async () => {
    const { live, snapshots } = setup({ inspection: ["v1"], standing: ["v0"] });
    await live.refresh();
    expect(snapshots[0]?.standing).toBeNull();
  });

  it("loads once more when a version arrives mid-load, and not forever", async () => {
    const { live, calls, snapshots } = setup({ inspection: ["v1", "v2"], standing: ["v1", "v2"] });
    const first = live.notify("v1");
    void live.notify("v2");
    await first;
    expect(calls).toEqual(["inspection", "standing", "inspection", "standing"]);
    expect(snapshots.map((snapshot) => snapshot.version)).toEqual(["v1", "v2"]);
    const stuck = setup({ inspection: ["v1", "v1", "v1"], standing: ["v1", "v1", "v1"] });
    void stuck.live.notify("v9");
    await stuck.live.notify("v9");
    expect(stuck.snapshots.length).toBeLessThanOrEqual(2);
  });

  it("reports a failed load and keeps going on the next event", async () => {
    let fail = true;
    const errors: unknown[] = [];
    const snapshots: Snapshot[] = [];
    const live = createLive({
      loadInspection: async () => {
        if (fail) throw new Error("down");
        return doc;
      },
      loadStanding: async () => facts,
      onSnapshot: (snapshot) => snapshots.push(snapshot),
      onError: (error) => errors.push(error),
    });
    await live.refresh();
    fail = false;
    await live.refresh();
    expect(errors).toHaveLength(1);
    expect(snapshots).toHaveLength(1);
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
