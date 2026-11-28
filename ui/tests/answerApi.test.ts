import { describe, expect, it, vi } from "vitest";
import { answerPoster } from "../src/api/client";

// The answer request is checked before it is sent and the refusal lines of the server reach the caller.

const request = { decision: "product/a/decision/d", option: "yes", said: "Yes", version: "v1" };
const json = (status: number, body: unknown) =>
  Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));

describe("answer poster", () => {
  it("sends nothing for a blank paraphrase", async () => {
    const fetcher = vi.fn();
    await expect(answerPoster(fetcher)({ ...request, said: "  " })).rejects.toThrow(/say in a line/);
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("raises the lines of a refusal", async () => {
    const fetcher = vi.fn(() => json(409, { error: ["the knowledge base changed since this page was read"] }));
    await expect(answerPoster(fetcher)(request)).rejects.toMatchObject({
      status: 409,
      message: expect.stringContaining("changed since"),
    });
  });

  it("names the status when the refusal has no lines", async () => {
    const fetcher = vi.fn(() => Promise.resolve(new Response("boom", { status: 500 })));
    await expect(answerPoster(fetcher)(request)).rejects.toMatchObject({ status: 500, message: "HTTP 500" });
  });

  it("parses the reply and refuses a malformed one", async () => {
    const reply = {
      version: "v2",
      recorded: { decision: request.decision, option: "yes", said: "Yes", note: null },
      changed: [],
      removed: [],
    };
    await expect(answerPoster(vi.fn(() => json(200, reply)))(request)).resolves.toMatchObject({ version: "v2" });
    await expect(answerPoster(vi.fn(() => json(200, { version: 1 })))(request)).rejects.toThrow(/api\/answer/);
  });
});
