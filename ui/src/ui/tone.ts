/** The text colour class of each tone (full class names, so Tailwind sees them); an unknown tone reads as neutral. */
const TONE_TEXT: Readonly<Record<string, string>> = {
  neutral: "text-tone-neutral",
  intent: "text-tone-intent",
  behaviour: "text-tone-behaviour",
  data: "text-tone-data",
  decision: "text-tone-decision",
  risk: "text-tone-risk",
  rule: "text-tone-rule",
};

export const toneText = (tone: string): string => TONE_TEXT[tone] ?? "text-tone-neutral";
