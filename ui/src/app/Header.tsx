import { ChevronRight, Monitor, Moon, Network, Sun } from "lucide-react";
import { Fragment } from "react";
import { useRoute } from "wouter";
import { areaOf, decisionHref, waitingHref } from "../engine/model/links";
import { SearchPalette } from "../features/search/SearchPalette";
import { Button } from "../ui/button";
import { Tip } from "../ui/tooltip";
import { useModel } from "./providers/model";
import { type ThemeMode, useTheme } from "./providers/theme";

// The header: the product name, a breadcrumb that follows the route (Areas, the area, the entry in focus) and the theme
// switch. Every crumb is a real link.

const ICONS: Readonly<Record<ThemeMode, typeof Sun>> = { system: Monitor, light: Sun, dark: Moon };
const last = (address: string): string => address.slice(address.lastIndexOf("/") + 1);
const decoded = (value: string): string => {
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
};

function crumbs(area: string | null, address: string | null): { label: string; href: string | null }[] {
  const trail: { label: string; href: string | null }[] = [{ label: "Areas", href: "/" }];
  if (area)
    trail.push({
      label: area === "*" ? "every area" : area,
      href: address ? `/board/${encodeURIComponent(area)}` : null,
    });
  if (address) trail.push({ label: last(address), href: null });
  return trail;
}

const LINK =
  "inline-flex items-center whitespace-nowrap rounded-md px-2 py-1 text-sm font-medium hover:bg-accent max-sm:min-h-[40px]";

/** What waits, as a link. At zero (decision board-at-zero) it says what was heard and links the starter card instead. */
export function WaitingLink({
  waiting,
  start,
}: {
  waiting: number | null;
  start: { open: string; line: string } | null;
}) {
  if (start)
    return (
      <a href={decisionHref(start.open)} data-part="start-line" className={LINK}>
        {start.line}
      </a>
    );
  return (
    <a href={waitingHref()} data-part="waiting-link" data-waiting={waiting ?? ""} className={LINK}>
      Waiting{waiting === null ? "" : ` (${waiting})`}
    </a>
  );
}

export function Header() {
  const [onBoard, board] = useRoute("/board/:area/*?");
  const [onFlow, flow] = useRoute("/flow/*");
  const area = onBoard ? decoded(board?.area ?? "") : null;
  const address = onBoard ? decoded(board?.["*"] ?? "") || null : onFlow ? decoded(flow?.["*"] ?? "") : null;
  const [onEntry, entry] = useRoute("/entry/*");
  const [onWalk, walk] = useRoute("/walk/*");
  const opened = onEntry ? decoded(entry?.["*"] ?? "") : onWalk ? decoded(walk?.["*"] ?? "") : null;
  const model = useModel();
  const waiting = model.status === "ready" ? (model.snapshot.standing?.totals.waiting ?? null) : null;
  const start = model.status === "ready" ? (model.snapshot.standing?.start ?? null) : null;
  const mode = useTheme((state) => state.mode);
  const cycle = useTheme((state) => state.cycle);
  const Icon = ICONS[mode];
  return (
    <header className="flex h-12 shrink-0 items-center gap-3 border-b border-border bg-card px-4 max-sm:gap-2 max-sm:px-3">
      <a
        href="/"
        className="flex items-center gap-2 whitespace-nowrap font-semibold max-sm:min-h-[40px] tracking-tight"
      >
        <span className="flex size-6 items-center justify-center rounded-md bg-primary text-primary-foreground">
          <Network className="size-4" />
        </span>
        ogy board
      </a>
      <nav
        aria-label="Breadcrumb"
        className="flex min-w-0 max-sm:hidden items-center gap-1 text-sm text-muted-foreground"
      >
        {crumbs(opened ? areaOf(opened) : area, opened ?? address).map((crumb, index) => (
          <Fragment key={crumb.href ?? crumb.label}>
            {index > 0 ? <ChevronRight className="size-3.5 shrink-0" /> : null}
            {crumb.href ? (
              <a className="rounded px-1 hover:text-foreground" href={crumb.href}>
                {crumb.label}
              </a>
            ) : (
              <span className="truncate px-1 text-foreground">{crumb.label}</span>
            )}
          </Fragment>
        ))}
      </nav>
      <div className="ml-auto flex items-center gap-2">
        <WaitingLink waiting={waiting} start={start} />
        <SearchPalette />
        <Tip label={`Colour scheme: ${mode}`}>
          <Button size="icon" variant="ghost" aria-label={`Colour scheme: ${mode}`} onClick={cycle}>
            <Icon />
          </Button>
        </Tip>
      </div>
    </header>
  );
}
