import { type ReactNode, useEffect, useMemo, useRef, useState } from "react";
import { useAnswer } from "../../api/queries";
import { reviewHref, waitingHref } from "../../engine/model/links";
import { Button } from "../../ui/button";
import { Em } from "../../ui/em";
import { Notice } from "../../ui/notice";
import { CardView, emptyForm, type Form } from "./CardView";
import {
  ADVANCE_AFTER_ANSWER,
  BREAK_AFTER_ANSWERS,
  DETAILS_OPEN_BY_DEFAULT,
  LATER_MOVES_TO_END,
  PROPOSAL_HIDDEN_UNTIL_ASKED,
  SIMILAR_MAX,
  SIMILAR_STRIP,
  SIMILAR_THRESHOLD,
} from "./config";
import {
  answered,
  cueOf,
  currentOf,
  type Deck,
  isDone,
  jumpTo,
  later,
  move,
  progressOf,
  startDeck,
  syncDeck,
  undo,
} from "./deck";
import { Help } from "./Help";
import { type KeyAction, keyAction } from "./keys";
import { prepare, type SimilarCandidate, similarTo } from "./similar";
import { SimilarStrip, stripItem } from "./SimilarStrip";
import { logTiming, timingRow } from "./timing";
import type { ReviewCard } from "./types";

// `/review`: the waiting decisions one at a time. The deck is the waiting list as it was when the sitting began (an answered
// decision stays in it), with next and back, a progress count, keys, and undo of the last answer. Only a click or a key press the
// owner makes answers, through the same endpoint as the answer form; the proposal is behind a button.

export interface ReviewProps {
  /** Every decision waiting now (the deck starts from them and takes new ones at its end). */
  readonly waiting: readonly ReviewCard[];
  /** The card of any decision, answered or not. */
  readonly lookup: (address: string) => ReviewCard | null;
  /** The inspection version the page read; an answer names it and the server refuses a stale one. */
  readonly version: string;
  readonly badge: (place: { layer: string; area: string }) => ReactNode;
  /** What an option leads to (the change chips and the words), the same for every option. */
  readonly detail: (card: ReviewCard, optionKey: string) => ReactNode;
  /** Every decision as the similarity scorer reads it, with the glossary words; the strip is hidden when this is empty. */
  readonly similar?:
    | { readonly candidates: readonly SimilarCandidate[]; readonly glossary: readonly string[] }
    | undefined;
}

const typingIn = (target: EventTarget | null): boolean =>
  target instanceof HTMLTextAreaElement ||
  target instanceof HTMLSelectElement ||
  (target instanceof HTMLInputElement && target.type !== "radio");
const controlIn = (target: EventTarget | null): boolean =>
  target instanceof HTMLElement && target.closest("button, a, summary") !== null;

export function ReviewDeck({ waiting, lookup, version, badge, detail, similar }: ReviewProps) {
  const addresses = useMemo(() => waiting.map((card) => card.address), [waiting]);
  const [held, setHeld] = useState<Deck | null>(null);
  const deck = useMemo(() => syncDeck(held ?? startDeck(addresses), addresses), [held, addresses]);
  const [form, setForm] = useState<Form>(() => emptyForm(!PROPOSAL_HIDDEN_UNTIL_ASKED));
  const [help, setHelp] = useState(false);
  const [recorded, setRecorded] = useState<{ address: string; label: string; said: string } | null>(null);
  const [own, setOwn] = useState<{ base: string; version: string } | null>(null);
  const opened = useRef(Date.now());
  const answer = useAnswer();
  const pool = useMemo(
    () => (SIMILAR_STRIP && similar ? prepare(similar.candidates, similar.glossary) : []),
    [similar],
  );

  const address = currentOf(deck);
  const card = address === null ? null : lookup(address);
  const open = card !== null && !isDone(deck, card.address);
  const cue = cueOf(deck);
  const cueCard = cue === null ? null : lookup(cue);
  const progress = progressOf(deck);
  const strip =
    !SIMILAR_STRIP || !card
      ? []
      : similarTo(card.address, pool, SIMILAR_THRESHOLD, SIMILAR_MAX).flatMap((row) => {
          const other = lookup(row.address);
          return other ? [stripItem(other, deck.done[row.address], row.why)] : [];
        });
  const sent = own && own.base === version ? own.version : version;

  // a new decision on screen (or this one reopened): a fresh form, the proposal hidden again, the clock restarted
  const onScreen = `${address}|${open}`;
  // biome-ignore lint/correctness/useExhaustiveDependencies: it runs when the decision on screen changes
  useEffect(() => {
    setForm({
      ...emptyForm(!PROPOSAL_HIDDEN_UNTIL_ASKED),
      open: DETAILS_OPEN_BY_DEFAULT && card ? card.options.map((option) => option.key) : [],
    });
    opened.current = Date.now();
    window.scrollTo(0, 0);
  }, [onScreen]);

  const update = (step: (current: Deck) => Deck) => setHeld(step(deck));

  const pick = (key: string) => {
    if (!card) return;
    const label = card.options.find((option) => option.key === key)?.label ?? "";
    setForm((now) => ({ ...now, choice: key, said: now.edited ? now.said : label }));
  };

  const submit = () => {
    if (!card || !open || form.choice === null || form.said.trim() === "" || answer.isPending) return;
    const choice = form.choice;
    const request = {
      decision: card.address,
      option: choice,
      said: form.said,
      version: sent,
      ...(form.note.trim() ? { note: form.note } : {}),
    };
    const proposed = card.proposal?.chose || null;
    const shown = form.revealed;
    answer.mutate(request, {
      onSuccess: (data) => {
        logTiming(
          timingRow({
            decision: card.address,
            option: choice,
            opened: opened.current,
            now: Date.now(),
            proposed,
            proposalShown: shown,
          }),
        );
        const label = card.options.find((option) => option.key === data.recorded.option)?.label ?? data.recorded.option;
        setOwn({ base: version, version: data.version });
        setRecorded({ address: card.address, label, said: data.recorded.said });
        setHeld(
          answered(
            deck,
            card.address,
            { option: data.recorded.option, said: data.recorded.said },
            ADVANCE_AFTER_ANSWER,
          ),
        );
      },
    });
  };

  const act = (action: KeyAction) => {
    if (action.kind === "move") update((current) => move(current, action.delta));
    else if (action.kind === "pick") {
      const option = open ? card?.options[action.number - 1] : undefined;
      if (option) pick(option.key);
    } else if (action.kind === "proposal") {
      if (open && PROPOSAL_HIDDEN_UNTIL_ASKED) setForm((now) => ({ ...now, revealed: !now.revealed }));
    } else if (action.kind === "details") {
      if (open && card)
        setForm((now) => ({
          ...now,
          open: now.open.length === card.options.length ? [] : card.options.map((option) => option.key),
        }));
    } else if (action.kind === "undo") {
      update(undo);
      setRecorded(null);
    } else if (action.kind === "later") update((current) => later(current, LATER_MOVES_TO_END));
    else if (action.kind === "submit") submit();
    else if (action.kind === "help") setHelp((now) => !now);
    else setHelp(false);
  };
  const latest = useRef(act);
  latest.current = act;

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const action = keyAction({
        key: event.key,
        ctrl: event.ctrlKey,
        meta: event.metaKey,
        alt: event.altKey,
        typing: typingIn(event.target),
        control: controlIn(event.target),
      });
      if (!action) return;
      event.preventDefault();
      latest.current(action);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const refused = answer.error && answer.variables?.decision === address ? answer.error.message : null;
  const tired = BREAK_AFTER_ANSWERS !== null && progress.answered >= BREAK_AFTER_ANSWERS;

  return (
    <main
      className={`mx-auto flex w-full ${strip.length > 0 ? "max-w-5xl" : "max-w-3xl"} flex-col gap-4 px-6 py-8`}
      data-state="ready"
      data-version={version}
      data-part="review"
      data-total={progress.total}
      data-answered={progress.answered}
    >
      <div className="flex flex-wrap items-center gap-2">
        <h1 className="mr-auto text-2xl font-semibold tracking-tight">Review</h1>
        <span className="text-sm text-muted-foreground" data-part="progress" aria-live="polite">
          {progress.total === 0
            ? "nothing waits"
            : `${progress.position} of ${progress.total}, ${progress.answered} answered`}
        </span>
        <div className="flex items-center gap-2 max-sm:w-full max-sm:justify-between">
          <Button
            size="sm"
            data-part="back"
            disabled={progress.position <= 1}
            onClick={() => act({ kind: "move", delta: -1 })}
          >
            Back
          </Button>
          <Button
            size="sm"
            data-part="next"
            disabled={progress.position >= progress.total}
            onClick={() => act({ kind: "move", delta: 1 })}
          >
            Next
          </Button>
          <Button size="sm" variant="ghost" data-part="later" disabled={!open} onClick={() => act({ kind: "later" })}>
            Later
          </Button>
          <Button
            size="sm"
            variant="ghost"
            data-part="undo"
            disabled={deck.log.length === 0}
            onClick={() => act({ kind: "undo" })}
          >
            Undo (U)
          </Button>
          <Button size="sm" variant="ghost" aria-label="Keyboard help" onClick={() => act({ kind: "help" })}>
            ?
          </Button>
        </div>
      </div>
      {help ? <Help onClose={() => setHelp(false)} /> : null}
      {recorded ? (
        <Notice tone="ok" role="status" data-part="recorded">
          Recorded: {recorded.label}. You said (paraphrased): {recorded.said}. Undo reopens it so you can answer again;
          the earlier answer stays in the record.
        </Notice>
      ) : null}
      {tired ? (
        <Notice data-part="break">{progress.answered} answered in this sitting; a good place to stop.</Notice>
      ) : null}
      {progress.total === 0 ? (
        <Notice data-part="none">
          nothing waits for you. <a href={waitingHref()}>Back to the waiting list</a>
        </Notice>
      ) : null}
      <div className="flex flex-col gap-4 lg:flex-row lg:items-start">
        {card ? (
          <div className="min-w-0 flex-1">
            <CardView
              card={card}
              form={
                open
                  ? form
                  : {
                      ...form,
                      choice: deck.done[card.address]?.option ?? null,
                      said: deck.done[card.address]?.said ?? "",
                    }
              }
              badge={badge(card)}
              detail={(key) => detail(card, key)}
              note={
                open && !card.waiting ? (
                  <Notice data-part="reopened">
                    Reopened: this decision is already answered
                    {card.said ? (
                      <>
                        {" "}
                        (you said, paraphrased: <Em>{card.said}</Em>)
                      </>
                    ) : null}
                    . A new answer is recorded after it.
                  </Notice>
                ) : open ? null : (
                  <Notice tone="ok" data-part="answered-here">
                    Answered in this sitting. Use Undo to answer it again.
                  </Notice>
                )
              }
              refusal={refused}
              pending={answer.isPending}
              onPick={pick}
              onForm={(change) => setForm((now) => ({ ...now, ...change }))}
              onSubmit={submit}
              onToggleProposal={() => act({ kind: "proposal" })}
              hideProposal={PROPOSAL_HIDDEN_UNTIL_ASKED}
            />
          </div>
        ) : null}
        <SimilarStrip
          items={strip}
          badge={(item) => badge(item)}
          onJump={(target) => update((current) => jumpTo(current, target))}
        />
      </div>
      {cueCard ? (
        <p className="text-sm text-muted-foreground" data-part="next-cue">
          Next: <Em>{cueCard.question}</Em> ({cueCard.area})
        </p>
      ) : progress.total > 0 && progress.open === 0 ? (
        <Notice tone="ok" data-part="all-done">
          Every decision of this sitting is answered. <a href={reviewHref()}>Check for more</a>, or{" "}
          <a href={waitingHref()}>see the waiting list</a>.
        </Notice>
      ) : null}
    </main>
  );
}
