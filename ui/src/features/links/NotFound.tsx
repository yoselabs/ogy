import { Home } from "lucide-react";
import { homeHref } from "../../engine/model/links";
import { Button } from "../../ui/button";
import { Notice } from "../../ui/notice";

/** An address or route the page cannot open: said plainly, with the way home. */
export function NotFound({ what, state = "not-found" }: { what: string; state?: string }) {
  return (
    <main className="shell mx-auto flex w-full max-w-2xl flex-col items-start gap-4 px-6 py-12" data-state={state}>
      <Notice tone="error" role="alert" data-state={state}>
        {what}
      </Notice>
      <Button asChild variant="outline">
        <a className="home-link" href={homeHref()}>
          <Home /> Home
        </a>
      </Button>
    </main>
  );
}
