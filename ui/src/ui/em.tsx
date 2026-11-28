import { createContext, type ReactNode, useContext } from "react";
import { emphasize } from "./emphasis";

// `<Em>` draws a prose line with its glossary terms in bold. The terms come from the nearest `GlossaryProvider` (the app
// feeds it from the inspection's `term` entries); outside one a line is drawn as it is.

const none: readonly string[] = [];
const Context = createContext<readonly string[]>(none);

export function GlossaryProvider({ terms, children }: { terms: readonly string[]; children: ReactNode }) {
  return <Context value={terms}>{children}</Context>;
}

export function Em({ children }: { children: string }) {
  const terms = useContext(Context);
  const runs = emphasize(children, terms);
  if (runs.every((run) => !run.strong)) return <>{children}</>;
  let offset = 0;
  return (
    <>
      {runs.map((run) => {
        const key = offset;
        offset += run.text.length;
        return run.strong ? (
          <strong key={key} className="font-semibold text-foreground" data-term="">
            {run.text}
          </strong>
        ) : (
          <span key={key}>{run.text}</span>
        );
      })}
    </>
  );
}
