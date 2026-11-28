import { useEffect, useRef } from "react";
import { useBoard } from "../../app/providers/board";
import type { Snapshot } from "../../contracts/snapshot";
import type { Graph } from "../../engine/graph/toGraph";
import { type MountedBoard, mountBoard } from "../../engine/views/area/board";
import { cn } from "../../ui/cn";
import { buildBoardDeps } from "./deps";

// The one React component the drawing engine is wrapped in: a host element, an effect that mounts the board into it and
// lets go of it, and the store bridge (`useBoard`) the toolbar and the quick look read. The engine draws; React does not
// touch what is inside the host.

/** The board's text is measured with the page font: wait until it is loaded, or wrapped text would overflow its card. */
async function fontsReady(): Promise<void> {
  const faces = ['400 13px "Inter Variable"', '600 13px "Inter Variable"'];
  await Promise.all(faces.map((face) => document.fonts.load(face))).catch(() => undefined);
  await document.fonts.ready;
}

export function BoardCanvas({
  area,
  target,
  snapshot,
  graph,
  hidden,
}: {
  area: string;
  target: string | null;
  snapshot: Snapshot;
  graph: Graph;
  hidden: boolean;
}) {
  const host = useRef<HTMLDivElement>(null);
  const mounted = useRef<MountedBoard | null>(null);
  const wanted = useRef<string | null>(target);
  const shown = useRef<string | null>(null);
  const attach = useBoard((state) => state.attach);
  wanted.current = target;

  useEffect(() => {
    const element = host.current;
    if (!element) return;
    let cancelled = false;
    let detach: (() => void) | null = null;
    let board: MountedBoard | null = null;
    void (async () => {
      await fontsReady();
      if (cancelled) return;
      const first = wanted.current;
      const opened = await mountBoard(element, area, buildBoardDeps(snapshot, graph), first ?? undefined);
      if (cancelled) {
        opened.destroy();
        return;
      }
      board = opened;
      mounted.current = opened;
      shown.current = first;
      detach = attach(opened);
      // a link followed while the board was building
      if (wanted.current !== first) {
        shown.current = wanted.current;
        opened.goto(wanted.current);
      }
    })();
    return () => {
      cancelled = true;
      detach?.();
      board?.destroy();
      mounted.current = null;
    };
  }, [area, snapshot, graph, attach]);

  // a followed link inside the open board moves it; it never builds the board again
  useEffect(() => {
    if (mounted.current && shown.current !== target) {
      shown.current = target;
      mounted.current.goto(target);
    }
  }, [target]);

  return <div id="stage" ref={host} className={cn("absolute inset-0", hidden && "hidden")} />;
}
