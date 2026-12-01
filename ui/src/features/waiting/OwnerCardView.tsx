import { Em } from "../../ui/em";
import type { ReactNode } from "react";
import { decisionHref, hrefOf } from "../../engine/model/links";
import { Card, CardContent, CardHeader, CardTitle } from "../../ui/card";
import { AreaBadge } from "./AreaBadge";
import { ChangeSketch } from "./ChangeSketch";
import type { MadeTrue, OwnerCard, OwnerOption } from "./ownerCard";

// One decision as a card that reads alone: why it comes up, the question, EVERY option with what it makes true, and the
// proposal. Every address is a real link. `children` is the slot under the options (the answer form, or nothing).

function Address({ address, href }: { address: string; href: string }) {
  return (
    <a
      href={href}
      className="break-all font-mono text-xs text-primary underline-offset-2 hover:underline max-sm:flex max-sm:min-h-[40px] max-sm:items-center"
    >
      {address}
    </a>
  );
}

function MakesTrue({ item }: { item: MadeTrue }) {
  return (
    <li data-made={item.address} className="text-sm">
      <Address address={item.address} href={hrefOf(item.address)} />
      {item.sentence ? (
        <span className="text-muted-foreground">
          {" "}
          (<Em>{item.sentence}</Em>)
        </span>
      ) : null}
      <span className="font-medium">: {item.says}</span>
      {item.change === "removes" ? <LinkedBy linkedBy={item.linkedBy} /> : null}
    </li>
  );
}

/** What still links to an entry the option removes: each becomes work to re-point or remove once the answer is in force. */
function LinkedBy({ linkedBy }: { linkedBy: readonly string[] }) {
  if (linkedBy.length === 0) return <span className="text-xs text-muted-foreground">; nothing links to it</span>;
  return (
    <span className="text-xs text-muted-foreground" data-linked-by={linkedBy.length}>
      ; {linkedBy.length} {linkedBy.length === 1 ? "entry links" : "entries link"} to it:{" "}
      {linkedBy.map((address, index) => (
        <span key={address}>
          {index > 0 ? ", " : ""}
          <Address address={address} href={hrefOf(address)} />
        </span>
      ))}
    </span>
  );
}

function Reach({ option }: { option: OwnerOption }) {
  if (option.reachCount === 0) return null;
  return (
    <details className="mt-1 text-xs text-muted-foreground" data-reach={option.reachCount}>
      <summary className="cursor-pointer max-sm:flex max-sm:min-h-[40px] max-sm:items-center">
        potentially affected: {option.reachCount}
      </summary>
      <ul className="mt-1 flex flex-col gap-0.5 pl-3">
        {option.reach.map((address) => (
          <li key={address}>
            <Address address={address} href={hrefOf(address)} />
          </li>
        ))}
      </ul>
    </details>
  );
}

/** What an option leads to: the change sketch, what it makes true in words, the reach. The caller gives the heading. */
export function OwnerOptionDetail({ option }: { option: OwnerOption }) {
  return (
    <>
      <ChangeSketch option={option} />
      {option.makesTrue.length > 0 ? (
        <>
          <p className="mt-2 text-xs text-muted-foreground">then, in words</p>
          <ul className="flex flex-col gap-0.5 pl-3">
            {option.makesTrue.map((item) => (
              <MakesTrue key={item.address} item={item} />
            ))}
          </ul>
        </>
      ) : (
        <p className="mt-1 text-xs text-muted-foreground">then nothing else changes; the answer is only recorded</p>
      )}
      <Reach option={option} />
    </>
  );
}

function Option({ option }: { option: OwnerOption }) {
  return (
    <li className="rounded-md border border-border px-3 py-2" data-option={option.key} data-proposed={option.proposed}>
      <p className="text-sm font-medium">
        <Em>{option.label}</Em>
        {option.proposed ? <span className="ml-2 text-xs font-normal text-ok">(proposed)</span> : null}
      </p>
      <OwnerOptionDetail option={option} />
    </li>
  );
}

export function OwnerCardView({
  card,
  link = false,
  children,
}: {
  card: OwnerCard;
  /** The title is a link to the decision's own page (the list); on that page it is plain text. */
  link?: boolean;
  children?: ReactNode;
}) {
  const proposed = card.options.find((option) => option.key === card.proposal?.chose);
  return (
    <Card className="flex flex-col" data-decision={card.address} data-waiting={card.waiting}>
      <CardHeader>
        <div className="flex flex-wrap items-center gap-2" data-part="where">
          <AreaBadge layer={card.layer} area={card.area} />
          {card.waiting ? null : <span className="text-xs text-muted-foreground">answered</span>}
        </div>
        <CardTitle>
          <Em>{card.question}</Em>
        </CardTitle>
        {link ? (
          <Address address={card.address} href={decisionHref(card.address)} />
        ) : (
          <span className="break-all font-mono text-xs text-muted-foreground">{card.address}</span>
        )}
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {card.context ? (
          <p className="text-sm" data-part="why">
            <span className="font-medium">Why it comes up: </span>
            <Em>{card.context}</Em>
          </p>
        ) : null}
        <ul className="flex flex-col gap-2" data-part="options">
          {card.options.map((option) => (
            <Option key={option.key} option={option} />
          ))}
        </ul>
        {card.proposal ? (
          <p className="text-sm" data-part="proposal">
            <span className="font-medium">Proposed: </span>
            {proposed?.label ?? card.proposal.chose}
            {card.proposal.why ? (
              <>
                . <Em>{card.proposal.why}</Em>
              </>
            ) : (
              ""
            )}
            {card.proposal.heard ? ` You said (paraphrased): ${card.proposal.heard}.` : ""}
          </p>
        ) : null}
        {card.said ? (
          <p className="text-sm" data-part="said">
            <span className="font-medium">You said (paraphrased): </span>
            <Em>{card.said}</Em>
          </p>
        ) : null}
        {children}
      </CardContent>
    </Card>
  );
}
