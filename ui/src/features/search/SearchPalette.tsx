import { Search } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useLocation } from "wouter";
import { useModel } from "../../app/providers/model";
import type { Graph } from "../../engine/graph/toGraph";
import { hrefOf } from "../../engine/model/links";
import { iconPath } from "../../engine/registry/icons";
import { Button } from "../../ui/button";
import { CommandDialog, CommandGroup, CommandInput, CommandItem, CommandList } from "../../ui/command";
import { toneText } from "../../ui/tone";
import { buildIndex, groupByKind, type Hit } from "./searchIndex";

// The search palette: "/" or Ctrl/Cmd+K (or the header button) opens it over the board; the words search every entry of
// the loaded snapshot, grouped by kind; Enter or a click opens the entry on its area's board (`/board/<area>/<address>`).
// The index is built once per snapshot (a memo on its graph), never per keystroke. Each result is a real link.

const TYPING = "input,textarea,select,[contenteditable]";

/** "/" or Ctrl/Cmd+K, except while the person types somewhere else. */
function opensPalette(event: KeyboardEvent): boolean {
  if (event.altKey || event.defaultPrevented) return false;
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") return true;
  if (event.ctrlKey || event.metaKey || event.key !== "/") return false;
  return !(event.target as Element | null)?.closest?.(TYPING);
}

function Row({ hit, close }: { hit: Hit; close: () => void }) {
  const href = hrefOf(hit.address);
  const [, navigate] = useLocation();
  return (
    <CommandItem
      asChild
      value={hit.address}
      onSelect={() => {
        navigate(href);
        close();
      }}
    >
      <a href={href} data-address={hit.address} data-area={hit.area}>
        <span className="min-w-0 flex-1">
          <span className="block truncate font-medium">{hit.label}</span>
          {hit.says && hit.says !== hit.label ? (
            <span className="block truncate text-xs text-muted-foreground">{hit.says}</span>
          ) : null}
        </span>
        <span className="shrink-0 pt-0.5 text-xs text-muted-foreground">{hit.area}</span>
      </a>
    </CommandItem>
  );
}

function Results({ hits, query, close }: { hits: readonly Hit[]; query: string; close: () => void }) {
  const groups = useMemo(() => groupByKind(hits), [hits]);
  if (query.trim() === "")
    return <p className="px-4 py-8 text-center text-sm text-muted-foreground">Type to search every entry.</p>;
  if (hits.length === 0)
    return (
      <p className="px-4 py-8 text-center text-sm text-muted-foreground" data-empty>
        Nothing matches “{query.trim()}”.
      </p>
    );
  return groups.map((group) => (
    <CommandGroup
      key={group.kind}
      data-kind={group.kind}
      heading={
        <span className="flex items-center gap-1.5">
          <svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true" className={toneText(group.tone)}>
            <path d={iconPath(group.icon)} fill="none" stroke="currentColor" strokeWidth="1.8" />
          </svg>
          {group.kind}
          <span className="tabular-nums">
            {group.hits.length === group.total ? group.total : `${group.hits.length} of ${group.total}`}
          </span>
        </span>
      }
    >
      {group.hits.map((hit) => (
        <Row key={hit.address} hit={hit} close={close} />
      ))}
    </CommandGroup>
  ));
}

/** The palette over a graph (null while the document loads): the page's model is read in `SearchPalette`. */
export function SearchView({ graph }: { graph: Graph | null }) {
  const index = useMemo(() => (graph ? buildIndex(graph) : null), [graph]);
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const hits = useMemo(() => index?.search(query) ?? [], [index, query]);
  const change = useCallback((next: boolean) => {
    setOpen(next);
    if (!next) setQuery("");
  }, []);
  const close = useCallback(() => change(false), [change]);

  // a new query reads from its first row (cmdk would otherwise keep the old scroll offset)
  const list = useRef<HTMLDivElement>(null);
  // biome-ignore lint/correctness/useExhaustiveDependencies: the query is the trigger, not a value read
  useEffect(() => {
    list.current?.scrollTo?.({ top: 0 });
  }, [query]);
  useEffect(() => {
    const onKey = (event: KeyboardEvent): void => {
      if (!opensPalette(event)) return;
      event.preventDefault();
      change(true);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [change]);

  return (
    <>
      <Button
        variant="outline"
        className="w-44 justify-start text-muted-foreground max-sm:w-[40px] max-sm:justify-center max-sm:px-0"
        aria-label="Search entries"
        aria-keyshortcuts="/ Control+K Meta+K"
        onClick={() => change(true)}
      >
        <Search />
        <span className="flex-1 text-left max-sm:hidden">Search</span>
        <kbd className="rounded border border-border px-1 text-xs max-sm:hidden">/</kbd>
      </Button>
      <CommandDialog label="Search entries" open={open} onOpenChange={change} shouldFilter={false} loop>
        <CommandInput
          value={query}
          onValueChange={setQuery}
          placeholder={index ? `Search ${index.size} entries by name, kind or address` : "Loading the knowledge base"}
          disabled={!index}
        />
        <CommandList ref={list}>
          <Results hits={hits} query={query} close={close} />
        </CommandList>
        <p className="sr-only" role="status">
          {query.trim() === "" ? "" : `${hits.length} results`}
        </p>
      </CommandDialog>
    </>
  );
}

export function SearchPalette() {
  const model = useModel();
  return <SearchView graph={model.status === "ready" ? model.graph : null} />;
}
