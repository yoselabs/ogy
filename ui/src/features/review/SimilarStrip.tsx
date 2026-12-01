import type { ReactNode } from "react";
import { decisionHref } from "../../engine/model/links";
import { Em } from "../../ui/em";
import type { Recorded } from "./deck";
import type { ReviewCard } from "./types";

// "Similar decisions": up to a few decisions that look like the one on screen, each kept apart (its own question, its own
// answer). An open one is a button that jumps to it in the deck; an answered one shows what the owner answered earlier and the
// paraphrase the record holds. Nothing here answers anything, and there is no way to answer several at once.

export interface StripItem {
  readonly address: string;
  readonly layer: string;
  readonly area: string;
  readonly question: string;
  readonly state: "open" | "answered";
  readonly label: string | null;
  readonly said: string | null;
  readonly why: readonly string[];
}

/** One strip row from a decision's card; `recorded` is what this sitting recorded for it, which wins over the standing facts. */
export function stripItem(card: ReviewCard, recorded: Recorded | undefined, why: readonly string[]): StripItem {
  const answered = recorded !== undefined || !card.waiting;
  const key = recorded?.option ?? card.chose;
  return {
    address: card.address,
    layer: card.layer,
    area: card.area,
    question: card.question,
    state: answered ? "answered" : "open",
    label: answered ? (card.options.find((option) => option.key === key)?.label ?? key) : null,
    said: answered ? (recorded?.said ?? card.said) : null,
    why,
  };
}

const short = (text: string, max = 90): string => (text.length > max ? `${text.slice(0, max - 1).trimEnd()}...` : text);

export function SimilarStrip({
  items,
  badge,
  onJump,
}: {
  items: readonly StripItem[];
  badge: (item: StripItem) => ReactNode;
  onJump: (address: string) => void;
}) {
  if (items.length === 0) return null;
  return (
    <aside className="flex flex-col gap-2 lg:w-64 lg:shrink-0" aria-label="Similar decisions" data-part="similar">
      <h2 className="text-sm font-semibold">Similar decisions</h2>
      <ul className="flex flex-col gap-2">
        {items.map((item) => (
          <li
            key={item.address}
            data-part="similar-item"
            data-state={item.state}
            data-decision={item.address}
            className="flex flex-col gap-1 rounded-md border border-border px-3 py-2 text-sm"
          >
            {badge(item)}
            {item.state === "open" ? (
              <button
                type="button"
                className="min-h-[40px] rounded-md text-left font-medium leading-snug outline-none hover:underline focus-visible:ring-2 focus-visible:ring-ring sm:min-h-0"
                data-part="similar-jump"
                onClick={(event) => {
                  if (event.detail > 0) event.currentTarget.blur(); // a mouse click: Enter then records, it does not press this again
                  onJump(item.address);
                }}
              >
                <Em>{short(item.question)}</Em>
              </button>
            ) : (
              <a
                href={decisionHref(item.address)}
                className="min-h-[40px] font-medium leading-snug hover:underline max-sm:flex max-sm:items-center sm:min-h-0"
                data-part="similar-open"
              >
                <Em>{short(item.question)}</Em>
              </a>
            )}
            {item.state === "open" ? (
              <span className="text-xs text-muted-foreground">Still waiting. Opens in the deck.</span>
            ) : (
              <p className="text-xs text-muted-foreground" data-part="similar-answered">
                <span className="font-medium">You answered earlier: </span>
                {item.label ?? "an option"}
                {item.said && item.said !== item.label ? (
                  <>
                    {" "}
                    (you said, paraphrased: <Em>{short(item.said, 120)}</Em>)
                  </>
                ) : null}
              </p>
            )}
            <span className="text-xs text-muted-foreground" data-part="similar-why">
              {item.why.join("; ")}
            </span>
          </li>
        ))}
      </ul>
    </aside>
  );
}
