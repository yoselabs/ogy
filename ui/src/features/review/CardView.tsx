import type { ReactNode } from "react";
import { Button } from "../../ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../../ui/card";
import { Em } from "../../ui/em";
import { Label } from "../../ui/label";
import { Notice } from "../../ui/notice";
import { Textarea } from "../../ui/textarea";
import { PROPOSAL_AFTER_SAID_LINE } from "./config";
import type { ReviewCard } from "./types";

// One decision of the deck: the same fields for every option (its number, its label, what it leads to), then the proposal behind
// a button, the owner's own words and the buttons. No option is picked until the owner picks it.

export interface Form {
  readonly choice: string | null;
  readonly said: string;
  readonly edited: boolean;
  readonly note: string;
  readonly revealed: boolean;
  /** The options whose details (change sketch, in words, reach) are open; none by default. */
  readonly open: readonly string[];
}

export const emptyForm = (revealed: boolean): Form => ({
  choice: null,
  said: "",
  edited: false,
  note: "",
  revealed,
  open: [],
});

function Proposal({ card }: { card: ReviewCard }) {
  const chose = card.options.find((option) => option.key === card.proposal?.chose);
  if (!card.proposal) return <p className="text-xs text-muted-foreground">No proposal was made for this decision.</p>;
  return (
    <p className="rounded-md border border-border bg-muted px-3 py-2 text-sm" data-part="proposal">
      <span className="font-medium">Proposed: </span>
      {chose?.label ?? card.proposal.chose}
      {card.proposal.why ? (
        <>
          . <Em>{card.proposal.why}</Em>
        </>
      ) : null}
      {card.proposal.heard ? ` You said (paraphrased): ${card.proposal.heard}.` : ""}
    </p>
  );
}

function ProposalSlot({
  card,
  revealed,
  toggle,
}: {
  card: ReviewCard;
  revealed: boolean;
  /** The button that shows or hides the proposal; null when the proposal is always shown. */
  toggle: (() => void) | null;
}) {
  return (
    <div className="flex flex-col gap-2" data-part="proposal-slot" data-revealed={revealed}>
      {toggle ? (
        <div>
          <Button
            type="button"
            size="sm"
            variant="outline"
            aria-expanded={revealed}
            onClick={(event) => {
              if (event.detail > 0) event.currentTarget.blur(); // a mouse click: Enter then records, it does not press this again
              toggle();
            }}
          >
            {revealed ? "Hide proposal (P)" : "Show proposal (P)"}
          </Button>
        </div>
      ) : null}
      {revealed ? <Proposal card={card} /> : null}
    </div>
  );
}

export function CardView({
  card,
  form,
  badge,
  detail,
  note,
  refusal,
  pending,
  onPick,
  onForm,
  onSubmit,
  onToggleProposal,
  hideProposal,
}: {
  card: ReviewCard;
  form: Form;
  badge: ReactNode;
  detail: (optionKey: string) => ReactNode;
  /** A line above the options (the answer in force when it is reopened). */
  note: ReactNode;
  refusal: string | null;
  pending: boolean;
  onPick: (key: string) => void;
  onForm: (change: Partial<Form>) => void;
  onSubmit: () => void;
  onToggleProposal: () => void;
  hideProposal: boolean;
}) {
  const ready = form.choice !== null && form.said.trim() !== "" && !pending;
  const slot = <ProposalSlot card={card} revealed={form.revealed} toggle={hideProposal ? onToggleProposal : null} />;
  return (
    <Card className="flex flex-col" data-decision={card.address} data-part="review-card">
      <CardHeader>
        <div className="flex flex-wrap items-center gap-2" data-part="where">
          {badge}
        </div>
        <CardTitle>
          <Em>{card.question}</Em>
        </CardTitle>
        <span className="break-all font-mono text-xs text-muted-foreground">{card.address}</span>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {card.context ? (
          <p className="text-sm" data-part="why">
            <span className="font-medium">Why it comes up: </span>
            <Em>{card.context}</Em>
          </p>
        ) : null}
        {note}
        <fieldset className="flex flex-col gap-2" data-part="options">
          <legend className="sr-only">Options</legend>
          {card.options.map((option, index) => (
            <div
              key={option.key}
              data-option={option.key}
              data-picked={form.choice === option.key}
              className="rounded-md border border-border px-3 py-2 data-[picked=true]:border-primary data-[picked=true]:bg-accent"
            >
              <div className="flex items-start gap-2">
                <input
                  type="radio"
                  name="review-option"
                  id={`review-option-${option.key}`}
                  className="mt-3 size-4 accent-primary sm:mt-1"
                  checked={form.choice === option.key}
                  onChange={() => onPick(option.key)}
                />
                <Label
                  htmlFor={`review-option-${option.key}`}
                  className="block min-h-[40px] flex-1 py-2.5 font-medium leading-snug sm:min-h-0 sm:py-0"
                >
                  <kbd className="mr-2 rounded border border-border px-1 font-mono text-xs">{index + 1}</kbd>
                  <Em>{option.label}</Em>
                  {form.revealed && card.proposal?.chose === option.key ? (
                    <span className="ml-2 text-xs font-normal text-ok">(proposed)</span>
                  ) : null}
                  {option.removalCost ? (
                    <span className="ml-2 text-xs font-normal text-muted-foreground" data-part="removal-cost">
                      (removes what {option.removalCost} {option.removalCost === 1 ? "link" : "links"} name)
                    </span>
                  ) : null}
                </Label>
                <button
                  type="button"
                  className="inline-flex min-h-[40px] shrink-0 items-center rounded-md px-2 text-xs text-muted-foreground outline-none hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring sm:min-h-7"
                  aria-expanded={form.open.includes(option.key)}
                  aria-controls={`review-detail-${option.key}`}
                  data-part="details-toggle"
                  onClick={(event) => {
                    if (event.detail > 0) event.currentTarget.blur(); // a mouse click: Enter then records
                    onForm({
                      open: form.open.includes(option.key)
                        ? form.open.filter((key) => key !== option.key)
                        : [...form.open, option.key],
                    });
                  }}
                >
                  {form.open.includes(option.key) ? "Hide details" : "Details"}
                </button>
              </div>
              {form.open.includes(option.key) ? (
                <div id={`review-detail-${option.key}`} data-part="details">
                  {detail(option.key)}
                </div>
              ) : null}
            </div>
          ))}
        </fieldset>
        {PROPOSAL_AFTER_SAID_LINE ? null : slot}
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="review-said">
            In your words, one line (a paraphrase; edit it if it is not what you meant)
          </Label>
          <Textarea
            id="review-said"
            rows={2}
            value={form.said}
            onChange={(event) => onForm({ said: event.target.value, edited: true })}
          />
        </div>
        {PROPOSAL_AFTER_SAID_LINE ? slot : null}
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="review-note">A hedge or condition, if you gave one (optional)</Label>
          <Textarea
            id="review-note"
            rows={1}
            value={form.note}
            onChange={(event) => onForm({ note: event.target.value })}
          />
        </div>
        {refusal ? (
          <Notice tone="error" role="alert" data-part="refused">
            {refusal}. Nothing was recorded.
          </Notice>
        ) : null}
        <div className="flex items-center gap-3">
          <Button type="button" variant="default" disabled={!ready} onClick={onSubmit} data-part="record">
            {pending ? "Recording" : "Record my answer (Enter)"}
          </Button>
          <span className="text-xs text-muted-foreground">Pick an option first; nothing is chosen for you.</span>
        </div>
      </CardContent>
    </Card>
  );
}
