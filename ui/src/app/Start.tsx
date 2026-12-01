import { useEffect, useRef } from "react";
import { useLocation } from "wouter";
import { decisionHref } from "../engine/model/links";
import { useModel } from "./providers/model";

// Decision product/inspection/decision/board-at-zero: a knowledge base that holds only the person's first sentence opens on
// its starter card, not on a page of zero counts. Once per load and only from the front page; the entry is replaced, so
// Back does not bounce to the card again and a later click on the overview reaches it.

export function OpenOnStart() {
  const model = useModel();
  const [location, navigate] = useLocation();
  const done = useRef(false);
  useEffect(() => {
    if (done.current || model.status !== "ready" || !model.snapshot.standing) return;
    done.current = true;
    const start = model.snapshot.standing.start;
    if (start && location === "/") navigate(decisionHref(start.open), { replace: true });
  }, [model, location, navigate]);
  return null;
}
