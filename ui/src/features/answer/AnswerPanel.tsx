import { Em } from "../../ui/em";
import { type FormEvent, useState } from "react";
import { useAnswer } from "../../api/queries";
import { hrefOf } from "../../engine/model/links";
import { Button } from "../../ui/button";
import { Label } from "../../ui/label";
import { Notice } from "../../ui/notice";
import { RadioGroup, RadioGroupItem } from "../../ui/radio-group";
import { Textarea } from "../../ui/textarea";

// The answer form of one waiting decision. Only a click answers: no option is selected until the person picks one (words that
// fit two options, or a bare "no", are theirs to place), and the paraphrase is pre-filled with the option's label and theirs
// to edit. What the server recorded is shown back under the form's place. A refusal says why and writes nothing.

export interface AnswerChoice {
  readonly key: string;
  readonly label: string;
}

type Answer = ReturnType<typeof useAnswer>;

function AnswerForm({
  decision,
  version,
  choices,
  answer,
}: {
  decision: string;
  version: string;
  choices: readonly AnswerChoice[];
  answer: Answer;
}) {
  const [choice, setChoice] = useState<string | null>(null);
  const [said, setSaid] = useState("");
  const [edited, setEdited] = useState(false);
  const [note, setNote] = useState("");
  const refused = answer.error && answer.variables?.version === version ? answer.error : null;
  const ready = choice !== null && said.trim() !== "" && !answer.isPending;

  const pick = (key: string) => {
    setChoice(key);
    if (!edited) setSaid(choices.find((item) => item.key === key)?.label ?? "");
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (choice === null || !ready) return;
    answer.mutate({ decision, option: choice, said, version, ...(note.trim() ? { note } : {}) });
  };

  return (
    <form onSubmit={submit} className="flex flex-col gap-3 border-t border-border pt-3" data-part="answer-form">
      <fieldset className="flex flex-col gap-2">
        <legend className="text-sm font-medium">Your answer</legend>
        <p className="text-xs text-muted-foreground">
          Nothing is chosen for you. If your words fit two options, or are a bare no, pick the option yourself.
        </p>
        <RadioGroup aria-label="Option" value={choice ?? ""} onValueChange={pick}>
          {choices.map((item) => (
            <div key={item.key} className="flex items-start gap-2 max-sm:min-h-[40px] max-sm:items-center">
              <RadioGroupItem id={`option-${item.key}`} value={item.key} />
              <Label htmlFor={`option-${item.key}`}>
                <Em>{item.label}</Em>
              </Label>
            </div>
          ))}
        </RadioGroup>
      </fieldset>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="said">What you said, in a line (a paraphrase; edit it if it is not what you meant)</Label>
        <Textarea
          id="said"
          rows={2}
          value={said}
          onChange={(event) => {
            setSaid(event.target.value);
            setEdited(true);
          }}
        />
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="note">A hedge or condition, if you gave one (optional)</Label>
        <Textarea id="note" rows={1} value={note} onChange={(event) => setNote(event.target.value)} />
      </div>
      {refused ? (
        <Notice tone="error" role="alert" data-part="refused">
          {refused.message}. Nothing was recorded.
        </Notice>
      ) : null}
      <div>
        <Button type="submit" variant="default" disabled={!ready}>
          {answer.isPending ? "Recording" : "Record my answer"}
        </Button>
      </div>
    </form>
  );
}

function ReadBack({
  recorded,
  label,
  changed,
}: {
  recorded: NonNullable<Answer["data"]>["recorded"];
  label: string;
  changed: readonly string[];
}) {
  return (
    <div
      className="flex flex-col gap-1 rounded-lg border border-ok-line bg-ok-soft px-3 py-2 text-sm"
      role="status"
      data-part="read-back"
    >
      <p className="font-medium">Recorded: {label}</p>
      <p>
        You said (paraphrased): <span data-part="said">{recorded.said}</span>
      </p>
      {recorded.note ? <p>Note: {recorded.note}</p> : null}
      {changed.length > 0 ? (
        <p>
          Changed:{" "}
          {changed.map((address) => (
            <a
              key={address}
              href={hrefOf(address)}
              className="mr-2 break-all font-mono text-xs text-primary hover:underline"
            >
              {address}
            </a>
          ))}
        </p>
      ) : null}
    </div>
  );
}

/** The form while the decision waits; the read-back of what the server recorded once it was answered. */
export function AnswerPanel({
  decision,
  version,
  waiting,
  choices,
}: {
  decision: string;
  version: string;
  waiting: boolean;
  choices: readonly AnswerChoice[];
}) {
  const answer = useAnswer();
  if (answer.data) {
    const label =
      choices.find((item) => item.key === answer.data.recorded.option)?.label ?? answer.data.recorded.option;
    return <ReadBack recorded={answer.data.recorded} label={label} changed={answer.data.changed} />;
  }
  if (!waiting) return null;
  return <AnswerForm key={version} decision={decision} version={version} choices={choices} answer={answer} />;
}
