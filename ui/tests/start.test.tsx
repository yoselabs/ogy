// @vitest-environment happy-dom
import { cleanup, waitFor } from "@testing-library/react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { WaitingLink } from "../src/app/Header";
import { renderAt } from "./support/app";

// Decision product/inspection/decision/board-at-zero: with only the person's first sentence, the header says what was
// heard and how many questions wait, linked to the starter card, and the board opens on that card from the front page.

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const CARD = "product/lending/decision/reply-wait";
const START = { heard: 1, questions: 1, open: CARD, line: "Heard: 1 sentence. 1 question for you" };

describe("the board at zero", () => {
  it("shows what was heard, linked to the starter card, in place of the waiting count", () => {
    const markup = renderToStaticMarkup(<WaitingLink waiting={0} start={START} />);
    expect(markup).toContain('data-part="start-line"');
    expect(markup).toContain(`href="/decision/${CARD}"`);
    expect(markup).toContain("Heard: 1 sentence. 1 question for you");
    expect(markup).not.toContain("data-waiting");
  });

  it("shows the waiting count when the knowledge base is past its start", () => {
    const markup = renderToStaticMarkup(<WaitingLink waiting={3} start={null} />);
    expect(markup).toContain('data-part="waiting-link"');
    expect(markup).toContain("Waiting (3)");
  });

  it("opens on the starter card from the front page, replacing the entry so Back is not trapped", async () => {
    const { history } = renderAt("/", { standing: { start: START } });
    await waitFor(() => expect(history.at(-1)).toBe(`/decision/${CARD}`));
    expect(history).toEqual([`/decision/${CARD}`]);
  });

  it("stays where it was opened anywhere else", async () => {
    const { container, history } = renderAt("/waiting", { standing: { start: START } });
    await waitFor(() => expect(container.querySelector('[data-state="ready"]')).not.toBeNull());
    expect(history).toEqual(["/waiting"]);
  });

  it("stays on the overview when the knowledge base is past its start", async () => {
    const { container, history } = renderAt("/");
    await waitFor(() => expect(container.querySelector('main[data-state="ready"]')).not.toBeNull());
    expect(history).toEqual(["/"]);
  });
});
