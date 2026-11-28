import { Em } from "../../ui/em";
import { Minus, Pin, PinOff, Plus, X, ZoomIn } from "lucide-react";
import { useEffect, useRef } from "react";
import { useBoard } from "../../app/providers/board";
import { entryHref, walkHref } from "../../engine/model/links";
import type { QuickPicture } from "../../engine/views/area/view";
import { Badge } from "../../ui/badge";
import { Button } from "../../ui/button";
import { ScrollArea } from "../../ui/scroll-area";
import { Tip } from "../../ui/tooltip";

// The quick look (CONTRACT C13): a side panel one band deeper than the canvas. The engine decides what it shows (the card
// at the next band, or its facts after Detail, and every link of the card) and the keys (Enter zooms, Backspace goes back,
// Esc closes); this draws it. It is a non-modal `popover="manual"` element, not a dialog: no backdrop and no focus trap, so
// the board stays clickable while it is open.

function Picture({ picture }: { picture: QuickPicture }) {
  const svg = useRef<SVGSVGElement>(null);
  useEffect(() => {
    if (svg.current) picture.paint(svg.current);
  }, [picture]);
  return (
    <svg
      ref={svg}
      className="ql-svg mx-auto block max-w-full"
      width={picture.width}
      height={picture.height}
      viewBox={picture.viewBox}
    />
  );
}

export function QuickLookPanel() {
  const quick = useBoard((state) => state.view.quick);
  const commands = useBoard((state) => state.commands);
  const panel = useRef<HTMLDivElement>(null);
  const open = quick !== null;
  useEffect(() => {
    const element = panel.current;
    if (!element) return;
    if (open && !element.matches(":popover-open")) element.showPopover();
    if (!open && element.matches(":popover-open")) element.hidePopover();
  }, [open]);
  return (
    <div
      ref={panel}
      id="quicklook"
      popover="manual"
      data-node={quick?.address}
      data-band={quick?.band}
      className="fixed top-auto right-4 bottom-4 left-auto m-0 flex max-h-[min(70vh,34rem)] w-[min(22rem,40vw)] flex-col overflow-hidden rounded-card border border-border bg-card p-0 text-card-foreground shadow-panel"
    >
      {quick && commands ? (
        <>
          <div className="ql-head flex items-center gap-1 border-b border-border px-3 py-2">
            <div className="min-w-0 flex-1">
              <div className="ql-title truncate text-sm font-semibold">{quick.title}</div>
              <Badge className="ql-band mt-0.5">{quick.band}</Badge>
            </div>
            <Tip label="Look one band up">
              <Button
                className="ql-step"
                size="icon"
                variant="ghost"
                data-dir="-1"
                onClick={() => commands.quickStep(-1)}
              >
                <Minus />
              </Button>
            </Tip>
            <Tip label="Look one band down">
              <Button
                className="ql-step"
                size="icon"
                variant="ghost"
                data-dir="1"
                onClick={() => commands.quickStep(1)}
              >
                <Plus />
              </Button>
            </Tip>
            <Tip label="Zoom to this (Enter); Backspace goes back">
              <Button
                className="ql-zoom"
                size="icon"
                variant="ghost"
                aria-label="zoom"
                onClick={() => commands.quickZoom()}
              >
                <ZoomIn />
              </Button>
            </Tip>
            <Tip label={quick.pinned ? "Unpin" : "Pin"}>
              <Button
                className="ql-pin"
                size="icon"
                variant="ghost"
                aria-label="pin"
                onClick={() => commands.quickPin()}
              >
                {quick.pinned ? <PinOff /> : <Pin />}
              </Button>
            </Tip>
            <Tip label="Close (Esc)">
              <Button
                className="ql-close"
                size="icon"
                variant="ghost"
                aria-label="close"
                onClick={() => commands.quickClose()}
              >
                <X />
              </Button>
            </Tip>
          </div>
          <ScrollArea className="flex-1 px-3 py-3 text-sm">
            {quick.picture ? (
              <div className="ql-scroll overflow-auto">
                <Picture picture={quick.picture} />
              </div>
            ) : (
              <div className="ql-facts flex flex-col gap-1.5">
                <div className="ql-says">{quick.says ? <Em>{quick.says}</Em> : null}</div>
                <div className="ql-meta text-xs text-muted-foreground">
                  {quick.kind}
                  {quick.status ? ` · ${quick.status}` : ""}
                </div>
                {quick.lines.map((line) => (
                  <div className="ql-line" key={`${line.word}/${line.text}`}>
                    {line.word ?? ""} <Em>{line.text}</Em>
                  </div>
                ))}
              </div>
            )}
            <div className="ql-open mt-3 flex flex-wrap gap-2">
              <Button asChild size="sm" variant="outline">
                <a className="ql-details" href={entryHref(quick.address)}>
                  Open details
                </a>
              </Button>
              {quick.kind === "workflow" ? (
                <Button asChild size="sm" variant="outline">
                  <a className="ql-walk" href={walkHref(quick.address)}>
                    Walk it
                  </a>
                </Button>
              ) : null}
            </div>
            <div className="ql-links mt-3 border-t border-border pt-2">
              <div className="ql-lh mb-1 text-xs font-medium text-muted-foreground">Every link of this card</div>
              {quick.links.map((link) => (
                <div
                  className="ql-link py-0.5"
                  data-link={link.key}
                  data-dir={link.dir}
                  key={`${link.key}/${link.dir}`}
                >
                  <span className="ql-f text-muted-foreground">{link.field}</span> {link.dir === "out" ? "to" : "from"}{" "}
                  <a className="ql-name font-medium text-primary hover:underline" href={link.href}>
                    {link.name}
                  </a>
                </div>
              ))}
            </div>
          </ScrollArea>
        </>
      ) : null}
    </div>
  );
}
