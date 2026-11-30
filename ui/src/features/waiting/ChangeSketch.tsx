import { ArrowRight } from "lucide-react";
import { hrefOf } from "../../engine/model/links";
import { Em } from "../../ui/em";
import type { MadeTrue, OwnerOption } from "./ownerCard";

// What an option leads to, drawn from the entries its `sets` touch: a flow line (option -> chips, one chip per entry, each a
// real link, with a verb and a colour for adds, changes or removes) and, under it, the before/after of every field. Only
// what the snapshot holds is drawn; nothing is invented.

const verbTone = {
  adds: "border-ok-line bg-ok-soft text-ok",
  changes: "border-warn-line bg-warn-soft text-warn",
  removes: "border-fail bg-fail-soft text-fail",
} as const;

const tail = (address: string): string => address.slice(address.lastIndexOf("/") + 1);

function Chip({ item }: { item: MadeTrue }) {
  return (
    <a
      href={hrefOf(item.address)}
      data-chip={item.address}
      data-change={item.change}
      title={item.address}
      className={`inline-flex max-w-full items-center gap-1 rounded-full border px-2 py-0.5 text-xs no-underline max-sm:min-h-[40px] hover:underline ${verbTone[item.change]}`}
    >
      <span className="font-semibold">{item.change}</span>
      <span className="opacity-70">{item.kind}</span>
      <span className="truncate font-mono">{tail(item.address)}</span>
      {item.fields.length > 0 ? <span className="opacity-70">[{item.fields.join(", ")}]</span> : null}
    </a>
  );
}

function Flow({ option }: { option: OwnerOption }) {
  return (
    <div className="mt-1 flex flex-wrap items-center gap-1.5" data-part="flow">
      <span className="rounded-md border border-border bg-muted px-2 py-0.5 text-xs">
        <Em>{option.label}</Em>
      </span>
      <ArrowRight className="size-3.5 text-muted-foreground" aria-hidden="true" />
      {option.makesTrue.map((item) => (
        <Chip key={item.address} item={item} />
      ))}
    </div>
  );
}

function Before({ value }: { value: string | null }) {
  if (value === null) return <span className="text-muted-foreground italic">not set</span>;
  return <span className="text-muted-foreground line-through decoration-1">{value}</span>;
}

function Changes({ item }: { item: MadeTrue }) {
  return (
    <div className="rounded-md border border-border px-2 py-1" data-diff={item.address}>
      <p className="m-0 text-xs text-muted-foreground">
        {item.sentence ? <Em>{item.sentence}</Em> : `a new ${item.kind}`}
      </p>
      <ul className="m-0 flex list-none flex-col gap-0.5 p-0 text-xs">
        {item.diff.map((row) => (
          <li key={row.field} className="flex flex-wrap items-baseline gap-1.5" data-field={row.field}>
            <span className="font-mono text-muted-foreground">{row.field}</span>
            {row.before === row.after ? null : <Before value={row.before} />}
            {row.before === row.after ? null : (
              <ArrowRight className="size-3 self-center text-muted-foreground" aria-hidden="true" />
            )}
            {row.before === row.after ? <span className="text-muted-foreground">stays </span> : null}
            {row.after === null ? (
              <span className="font-medium text-fail">removed</span>
            ) : (
              <span className="font-medium">
                <Em>{row.after}</Em>
              </span>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** The flow and the before/after of one option; the before/after is open (a person can fold it). */
export function ChangeSketch({ option }: { option: OwnerOption }) {
  if (option.makesTrue.length === 0) return null;
  return (
    <div data-part="sketch">
      <Flow option={option} />
      <details className="mt-1.5" open data-part="before-after">
        <summary className="cursor-pointer text-xs text-muted-foreground max-sm:flex max-sm:min-h-[40px] max-sm:items-center">
          what changes, before and after
        </summary>
        <div className="mt-1 flex flex-col gap-1">
          {option.makesTrue.map((item) => (
            <Changes key={item.address} item={item} />
          ))}
        </div>
      </details>
    </div>
  );
}
