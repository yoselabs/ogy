import { ArrowLeft, CornerDownLeft, PhoneForwarded, RotateCcw } from "lucide-react";
import { Fragment, useMemo, useState } from "react";
import type { Snapshot } from "../../contracts/snapshot";
import type { Graph } from "../../engine/graph/toGraph";
import { entryHref, hrefOf } from "../../engine/model/links";
import { Badge } from "../../ui/badge";
import { Button } from "../../ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../../ui/card";
import { Notice } from "../../ui/notice";
import { makeWalker, type Position, type Way, type Window } from "./walker";

// The walk (#/walk/<workflow>): the current step's words in a window, one button per way out, a hop into a called
// workflow (and back out of it when that one ends), a back button and the path walked so far. The path is state of the
// page: a new address starts a new walk. Nothing is executed; a button follows what the document declares.

const ICONS = { call: PhoneForwarded, return: CornerDownLeft, restart: RotateCcw } as const;

function Choice({ way, onWalk }: { way: Way; onWalk: (to: Position) => void }) {
  const Icon = way.kind === "call" || way.kind === "return" || way.kind === "restart" ? ICONS[way.kind] : null;
  const { to } = way;
  return (
    <li className="way flex flex-col gap-1" data-way={way.kind}>
      <Button
        variant={way.kind === "choice" || way.kind === "call" || way.kind === "return" ? "default" : "outline"}
        className="h-auto min-h-9 justify-start py-1.5 whitespace-normal"
        disabled={to === null}
        onClick={() => to && onWalk(to)}
      >
        {Icon ? <Icon /> : null}
        {way.label}
      </Button>
      {way.sub ? <span className="text-xs text-muted-foreground">{way.sub}</span> : null}
      {way.effects.length > 0 ? (
        <span className="effects text-xs text-muted-foreground">Changes: {way.effects.join("; ")}</span>
      ) : null}
      {way.problem ? <span className="text-xs text-fail">{way.problem}</span> : null}
    </li>
  );
}

function StepWindow({ window, onWalk }: { window: Window; onWalk: (to: Position) => void }) {
  return (
    <Card data-window={window.kind} data-at={window.at}>
      <CardHeader>
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <Badge>{window.kind}</Badge>
          {window.kind === "end" ? null : window.actor ? (
            <a className="actor hover:underline" href={entryHref(window.actor.address)}>
              {window.actor.title} acts
            </a>
          ) : (
            <span>the product acts</span>
          )}
          {window.result ? <Badge variant={window.result === "success" ? "ok" : "warn"}>{window.result}</Badge> : null}
        </div>
        <CardTitle className="text-xl">
          <a className="hover:underline" href={entryHref(window.at)}>
            {window.title}
          </a>
        </CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {window.says ? <p className="says m-0 text-base">{window.says}</p> : null}
        {window.servedBy.length > 0 ? (
          <p className="served m-0 text-sm text-muted-foreground">
            Served by{" "}
            {window.servedBy.map((served, index) => (
              <Fragment key={served.address}>
                {index > 0 ? ", " : ""}
                <a className="text-primary hover:underline" href={entryHref(served.address)}>
                  {served.title}
                </a>
              </Fragment>
            ))}
          </p>
        ) : null}
        {window.after.length > 0 ? (
          <div className="after text-sm text-muted-foreground">
            <div className="font-medium">When it comes back</div>
            <ul className="m-0 list-none p-0">
              {window.after.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>
        ) : null}
        {window.ways.length === 0 ? (
          <Notice tone="warn" className="dead-end">
            This step has no way on in the document.
          </Notice>
        ) : (
          <ul className="ways m-0 flex list-none flex-col gap-3 p-0">
            {window.ways.map((way) => (
              <Choice key={way.id} way={way} onWalk={onWalk} />
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}

export function WalkView({ workflow, snapshot, graph }: { workflow: string; snapshot: Snapshot; graph: Graph }) {
  const walker = useMemo(
    () => makeWalker(graph, (kind) => snapshot.inspection.ontology.kinds[kind]?.parts ?? []),
    [graph, snapshot],
  );
  const first = useMemo(() => walker.start(workflow), [walker, workflow]);
  const [path, setPath] = useState<readonly Position[]>(() => (first ? [first] : []));
  const here = path.at(-1) ?? first;
  const window = here ? walker.window(here) : null;
  const title = walker.link(workflow).title;
  const walk = (to: Position) => setPath((before) => [...before, to]);
  return (
    <main
      className="shell mx-auto flex w-full max-w-3xl flex-col gap-4 px-6 py-8"
      data-state="ready"
      data-workflow={workflow}
      data-steps={path.length}
      data-depth={here?.stack.length ?? 0}
    >
      <header className="flex flex-col gap-1">
        <h1 className="m-0 text-2xl font-semibold tracking-tight">Walk: {title}</h1>
        <p className="m-0 text-sm text-muted-foreground">
          Step through it as a person would. Nothing runs; every button follows what the knowledge base declares.{" "}
          <a className="text-primary hover:underline" href={entryHref(workflow)}>
            Details of the workflow
          </a>
          {" · "}
          <a className="text-primary hover:underline" href={hrefOf(workflow)}>
            Show on the board
          </a>
        </p>
      </header>
      <nav aria-label="Path walked" className="path">
        <ol className="m-0 flex list-none flex-wrap items-center gap-1 p-0 text-sm">
          {path.map((position, index) => {
            const crumb = walker.link(position.at);
            const workflowName = walker.workflowOf(position.at)?.title;
            const before = index > 0 ? walker.workflowOf((path[index - 1] as Position).at)?.title : null;
            const current = index === path.length - 1;
            return (
              // biome-ignore lint/suspicious/noArrayIndexKey: the same step can be walked twice; its place in the path is its identity
              <li key={index} className="crumb flex items-center gap-1" data-at={position.at}>
                {index > 0 ? <span aria-hidden="true">›</span> : null}
                {workflowName && workflowName !== before ? (
                  <span className="text-muted-foreground">{workflowName}:</span>
                ) : null}
                <a
                  className={current ? "font-medium text-foreground" : "text-primary hover:underline"}
                  href={entryHref(position.at)}
                  aria-current={current ? "step" : undefined}
                >
                  {crumb.title}
                </a>
              </li>
            );
          })}
        </ol>
      </nav>
      {window ? (
        <StepWindow window={window} onWalk={walk} />
      ) : (
        <Notice tone="warn" className="no-start" role="status">
          {first
            ? "This position is not in the document."
            : `${title} declares no first step, so there is nothing to walk.`}
        </Notice>
      )}
      <div className="flex gap-2">
        <Button
          className="back"
          variant="outline"
          disabled={path.length < 2}
          onClick={() => setPath(path.slice(0, -1))}
        >
          <ArrowLeft /> Back
        </Button>
        <Button
          className="restart"
          variant="ghost"
          disabled={path.length < 2}
          onClick={() => setPath(first ? [first] : [])}
        >
          <RotateCcw /> Start over
        </Button>
      </div>
    </main>
  );
}
