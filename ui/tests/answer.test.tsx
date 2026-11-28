// @vitest-environment happy-dom
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AnswerPanel } from "../src/features/answer/AnswerPanel";

// The answer form's states, in a DOM: nothing selected disables the submit, a selection enables it, the paraphrase is
// pre-filled and editable, a recorded answer is read back, a refusal is shown and nothing is recorded.

const choices = [
  { key: "two-days", label: "Two days" },
  { key: "a-week", label: "A week" },
];

const reply = (status: number, body: unknown) =>
  Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));

const recorded = (said: string) => ({
  version: "v2",
  recorded: { decision: "product/lending/decision/reply-wait", option: "two-days", said, note: null },
  changed: ["product/lending/quantity/reply-wait"],
  removed: [],
});

function mount(fetcher: ReturnType<typeof vi.fn>) {
  vi.stubGlobal("fetch", fetcher);
  const client = new QueryClient({ defaultOptions: { mutations: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <AnswerPanel decision="product/lending/decision/reply-wait" version="v1" waiting choices={choices} />
    </QueryClientProvider>,
  );
}

const submit = () => screen.getByRole("button", { name: /record my answer/i }) as HTMLButtonElement;
const said = () => screen.getByLabelText(/what you said/i) as HTMLTextAreaElement;

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("answer form", () => {
  it("selects nothing by default and cannot be submitted", async () => {
    const fetcher = vi.fn();
    mount(fetcher);
    for (const radio of screen.getAllByRole("radio")) expect(radio.getAttribute("aria-checked")).toBe("false");
    expect(submit().disabled).toBe(true);
    expect(said().value).toBe("");
    await userEvent.click(submit());
    expect(fetcher).not.toHaveBeenCalled();
  });

  it("enables the submit on a selection and pre-fills the paraphrase with the option label", async () => {
    mount(vi.fn());
    await userEvent.click(screen.getByRole("radio", { name: "Two days" }));
    expect(submit().disabled).toBe(false);
    expect(said().value).toBe("Two days");
  });

  it("keeps what the person typed when another option is picked, and sends it", async () => {
    const fetcher = vi.fn(() => reply(200, recorded("Two days, but only until spring")));
    mount(fetcher);
    await userEvent.click(screen.getByRole("radio", { name: "A week" }));
    await userEvent.clear(said());
    await userEvent.type(said(), "Two days, but only until spring");
    await userEvent.click(screen.getByRole("radio", { name: "Two days" }));
    expect(said().value).toBe("Two days, but only until spring");
    await userEvent.click(submit());
    await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(1));
    const call = fetcher.mock.calls[0] as unknown as [string, RequestInit];
    expect(call[0]).toBe("/api/answer");
    expect(call[1].method).toBe("POST");
    expect(JSON.parse(String(call[1].body))).toEqual({
      decision: "product/lending/decision/reply-wait",
      option: "two-days",
      said: "Two days, but only until spring",
      version: "v1",
    });
  });

  it("disables the submit again when the paraphrase is emptied", async () => {
    mount(vi.fn());
    await userEvent.click(screen.getByRole("radio", { name: "Two days" }));
    await userEvent.clear(said());
    expect(submit().disabled).toBe(true);
  });

  it("shows back what the server recorded, in its words", async () => {
    mount(vi.fn(() => reply(200, recorded("Two days it is"))));
    await userEvent.click(screen.getByRole("radio", { name: "Two days" }));
    await userEvent.click(submit());
    const status = await screen.findByRole("status");
    expect(status.textContent).toContain("Recorded: Two days");
    expect(status.textContent).toContain("You said (paraphrased): Two days it is");
    expect(status.querySelector("a")?.getAttribute("href")).toMatch(/^#\/board\/lending\//);
    expect(screen.queryByRole("button", { name: /record my answer/i })).toBeNull();
  });

  it("shows a refusal with its reason, records nothing and keeps the form", async () => {
    mount(
      vi.fn(() =>
        reply(409, {
          error: ["the knowledge base changed since this page was read; reload and look again before answering"],
        }),
      ),
    );
    await userEvent.click(screen.getByRole("radio", { name: "Two days" }));
    await userEvent.click(submit());
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("changed since this page was read");
    expect(alert.textContent).toContain("Nothing was recorded");
    expect(screen.queryByRole("status")).toBeNull();
    expect(submit().disabled).toBe(false);
  });

  it("offers no form for a decision that does not wait", () => {
    vi.stubGlobal("fetch", vi.fn());
    render(
      <QueryClientProvider client={new QueryClient()}>
        <AnswerPanel decision="d" version="v1" waiting={false} choices={choices} />
      </QueryClientProvider>,
    );
    expect(screen.queryByRole("button")).toBeNull();
  });
});
