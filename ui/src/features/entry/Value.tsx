import type { Graph } from "../../engine/graph/toGraph";
import { cardOf, entryHref } from "../../engine/model/links";

// A field value as the entry page shows it: text as text, an address of an entry as a real link to that entry's page, a
// list as a list and an object as its own pairs. Nothing is cut: the value is the one the server sent.

const LAYERS = /^(product|software|constitution)\//;

function Leaf({ value, graph }: { value: string; graph: Graph }) {
  const card = LAYERS.test(value) ? cardOf(value, (c) => graph.node(c) !== undefined) : null;
  const known = graph.node(value) !== undefined ? value : card;
  if (!known) return <span className="break-words">{value}</span>;
  return (
    <a className="mention break-all text-primary hover:underline" href={entryHref(known)}>
      {value}
    </a>
  );
}

export function Value({ value, graph }: { value: unknown; graph: Graph }) {
  if (typeof value === "string") return <Leaf value={value} graph={graph} />;
  if (Array.isArray(value)) {
    return (
      <ul className="m-0 flex list-none flex-col gap-1 p-0">
        {value.map((item, index) => (
          // biome-ignore lint/suspicious/noArrayIndexKey: a list value has no id; its order is its identity
          <li key={index}>
            <Value value={item} graph={graph} />
          </li>
        ))}
      </ul>
    );
  }
  if (typeof value === "object" && value !== null) {
    return (
      <dl className="m-0 grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5">
        {Object.entries(value).map(([key, item]) => (
          <div className="contents" key={key}>
            <dt className="text-muted-foreground">{key}</dt>
            <dd className="m-0">
              <Value value={item} graph={graph} />
            </dd>
          </div>
        ))}
      </dl>
    );
  }
  return <span>{String(value)}</span>;
}
