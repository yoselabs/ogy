import * as v from "valibot";

// GET /api/events (server-sent events): a `version` frame names the snapshot the server now holds.

export const versionEventSchema = v.object({ version: v.string() });
