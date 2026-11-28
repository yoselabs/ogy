import { Em } from "../../ui/em";
import { LayoutGrid, Route as RouteIcon } from "lucide-react";
import type { ReactNode } from "react";
import type { Entry } from "../../contracts/entry";
import type { Snapshot } from "../../contracts/snapshot";
import type { Graph } from "../../engine/graph/toGraph";
import { entryHref, hrefOf, walkHref } from "../../engine/model/links";
import { Badge } from "../../ui/badge";
import { Button } from "../../ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../../ui/card";
import { Notice } from "../../ui/notice";
import { type EntryFacts, factsOf, type Mention } from "./facts";
import { Value } from "./Value";

// The entry page (#/entry/<address>): everything the document and the standing facts say about one entry, in sections a
// reader asks for in turn: what it says, where it stands, why it exists, its fields, what it links to and what links to it,
// what settles it, how it is proven and where it is stored. Every address is a real link to that entry's page.

function Section({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  return (
    <Card data-section={id}>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent className="text-sm">{children}</CardContent>
    </Card>
  );
}

const none = (what: string) => <p className="m-0 text-muted-foreground">{what}</p>;

function MentionLink({ mention }: { mention: Mention }) {
  if (mention.address === "") return <span className="text-fail">{mention.problem}</span>;
  return (
    <>
      <a className="mention font-medium text-primary hover:underline" href={entryHref(mention.address)}>
        {mention.title}
      </a>
      {mention.kind ? <span className="text-muted-foreground"> ({mention.kind})</span> : null}
      {mention.problem ? <span className="text-fail"> {mention.problem}</span> : null}
      {mention.sentence ? <div className="text-muted-foreground">{mention.sentence}</div> : null}
    </>
  );
}

function Mentions({ list, empty, section }: { list: readonly Mention[]; empty: string; section: string }) {
  const fields = [...new Set(list.map((item) => item.field))].sort();
  if (fields.length === 0) return none(empty);
  return (
    <dl className="m-0 flex flex-col gap-3" data-section-list={section}>
      {fields.map((field) => (
        <div key={field} data-field={field}>
          <dt className="mb-1 text-xs font-medium tracking-wide text-muted-foreground uppercase">{field}</dt>
          <dd className="m-0">
            <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
              {list
                .filter((item) => item.field === field)
                .map((item) => (
                  <li key={`${item.address}/${item.part ?? ""}/${item.title}`}>
                    <MentionLink mention={item} />
                  </li>
                ))}
            </ul>
          </dd>
        </div>
      ))}
    </dl>
  );
}

function Standing({ facts }: { facts: EntryFacts }) {
  const { standing } = facts;
  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap gap-2">
        {standing.words.map((item) => (
          <Badge
            key={`${item.word}/${item.note}`}
            data-status={item.word}
            variant={
              item.word === "agreed" || item.word === "answered" ? "ok" : item.word === "not agreed" ? "dashed" : "warn"
            }
          >
            {item.word}
            {item.note ? `: ${item.note}` : ""}
          </Badge>
        ))}
      </div>
      {standing.agreed?.said ? (
        <p className="m-0 text-muted-foreground">
          You said (paraphrased): {standing.agreed.said}
          {standing.agreed.where ? ` (${standing.agreed.where})` : ""}
        </p>
      ) : null}
      {standing.unavailable ? (
        <Notice tone="warn" data-standing="unavailable">
          {standing.unavailable}
        </Notice>
      ) : null}
    </div>
  );
}

function Fields({ facts, graph }: { facts: EntryFacts; graph: Graph }) {
  return (
    <div className="flex flex-col divide-y divide-border">
      {facts.fields.map((row) => (
        <div
          key={row.name}
          className="field grid gap-1 py-2 first:pt-0 last:pb-0 sm:grid-cols-[11rem_1fr] sm:gap-4"
          data-field={row.name}
          data-set={row.set}
        >
          <div>
            <div className="font-medium">{row.name}</div>
            <div className="meaning text-xs text-muted-foreground">{row.meaning}</div>
            {row.because.map((reason) => (
              <a key={reason} className="block text-xs text-primary hover:underline" href={entryHref(reason)}>
                because {reason.slice(reason.lastIndexOf("/") + 1)}
              </a>
            ))}
          </div>
          <div className="min-w-0">
            {row.set ? (
              <Value value={row.value} graph={graph} />
            ) : (
              <span className="text-muted-foreground">not set</span>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}

/** One step in per depth of the chain; whole class names, so Tailwind sees them. */
const INDENT = ["", "ml-5", "ml-10", "ml-14"] as const;

function Why({ facts }: { facts: EntryFacts }) {
  if (facts.why.length === 0) return none("Purpose not recorded: this entry cites no reason and serves nothing.");
  return (
    <ol className="why m-0 flex list-none flex-col gap-1.5 p-0">
      {facts.why.map((hop) => (
        <li key={hop.address} data-depth={hop.depth} data-field={hop.field} className={INDENT[hop.depth - 1]}>
          <span className="text-muted-foreground">{hop.field} </span>
          <MentionLink mention={hop} />
        </li>
      ))}
    </ol>
  );
}

function Where({ facts }: { facts: EntryFacts }) {
  return (
    <div className="flex flex-col gap-3">
      <div data-part="proof">
        <div className="mb-1 text-xs font-medium tracking-wide text-muted-foreground uppercase">Proof</div>
        {facts.proof.length === 0 ? (
          none("No proof recorded.")
        ) : (
          <ul className="m-0 list-none p-0 font-mono text-xs">
            {facts.proof.map((line) => (
              <li key={line} className="break-all">
                {line}
              </li>
            ))}
          </ul>
        )}
      </div>
      <div data-part="src">
        <div className="mb-1 text-xs font-medium tracking-wide text-muted-foreground uppercase">Comes from</div>
        {facts.src.length === 0 ? (
          none("No source recorded.")
        ) : (
          <ul className="m-0 list-none p-0 font-mono text-xs">
            {facts.src.map((line) => (
              <li key={line} className="break-all">
                {line}
              </li>
            ))}
          </ul>
        )}
      </div>
      <div data-part="file">
        <div className="mb-1 text-xs font-medium tracking-wide text-muted-foreground uppercase">
          Knowledge base file
        </div>
        <code className="font-mono text-xs break-all">{facts.file}</code>
      </div>
    </div>
  );
}

function Settled({ facts }: { facts: EntryFacts }) {
  if (facts.settledBy.length === 0) return none("No decision sets this entry.");
  return (
    <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
      {facts.settledBy.map((item) => (
        <li key={`${item.decision}/${item.option}`} data-chosen={item.chosen}>
          <a className="mention font-medium text-primary hover:underline" href={entryHref(item.decision)}>
            {item.title}
          </a>{" "}
          <span className="text-muted-foreground">
            option {item.option}:{" "}
            {item.chosen ? "chosen" : item.status === "waiting" ? "question waiting" : "not chosen"}
          </span>
        </li>
      ))}
    </ul>
  );
}

export function EntryView({ entry, snapshot, graph }: { entry: Entry; snapshot: Snapshot; graph: Graph }) {
  const facts = factsOf(entry, snapshot, graph);
  return (
    <main
      className="shell mx-auto flex w-full max-w-5xl flex-col gap-4 px-6 py-8"
      data-state="ready"
      data-address={facts.address}
      data-kind={facts.kind}
    >
      <header className="flex flex-col gap-2">
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          <Badge>{facts.kind}</Badge>
          <span className="font-mono break-all">{facts.address}</span>
        </div>
        <h1 className="m-0 text-2xl font-semibold tracking-tight">{facts.title}</h1>
        {facts.says ? (
          <p className="says m-0 text-base">
            <Em>{facts.says}</Em>
          </p>
        ) : null}
        {facts.kindAbout ? (
          <p className="m-0 text-sm text-muted-foreground">
            A {facts.kind} is {facts.kindAbout}
          </p>
        ) : null}
        <div className="flex flex-wrap gap-2 pt-1">
          <Button asChild variant="outline" size="sm">
            <a className="board-link" href={hrefOf(facts.address)}>
              <LayoutGrid /> Show on the board
            </a>
          </Button>
          {facts.kind === "workflow" ? (
            <Button asChild variant="outline" size="sm">
              <a className="walk-link" href={walkHref(facts.address)}>
                <RouteIcon /> Walk this workflow
              </a>
            </Button>
          ) : null}
        </div>
      </header>
      <Section id="standing" title="Where it stands">
        <Standing facts={facts} />
      </Section>
      <Section id="why" title="Why it exists">
        <Why facts={facts} />
      </Section>
      <Section id="fields" title="Fields and what they mean">
        <Fields facts={facts} graph={graph} />
      </Section>
      <div className="grid gap-4 md:grid-cols-2">
        <Section id="links-out" title="It links to">
          <Mentions list={facts.out} empty="It links to nothing." section="out" />
        </Section>
        <Section id="links-in" title="Linked from">
          <Mentions list={facts.into} empty="Nothing links here." section="in" />
        </Section>
      </div>
      {facts.parts.length > 0 ? (
        <Section id="parts" title="Parts">
          <ul className="m-0 flex list-none flex-col gap-1.5 p-0">
            {facts.parts.map((part) => (
              <li key={`${part.kind}/${part.address ?? part.title}`}>
                {part.address ? (
                  <a className="mention font-medium text-primary hover:underline" href={entryHref(part.address)}>
                    {part.title}
                  </a>
                ) : (
                  <span className="font-medium">{part.title}</span>
                )}
                <span className="text-muted-foreground"> ({part.kind})</span>
                {part.sentence ? <div className="text-muted-foreground">{part.sentence}</div> : null}
              </li>
            ))}
          </ul>
        </Section>
      ) : null}
      <Section id="settled" title="Decisions that settle it">
        <Settled facts={facts} />
      </Section>
      <Section id="where" title="Proof and where it lives">
        <Where facts={facts} />
      </Section>
    </main>
  );
}
