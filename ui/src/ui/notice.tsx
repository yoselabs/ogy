import { cva, type VariantProps } from "class-variance-authority";
import type { ComponentProps } from "react";
import { cn } from "./cn";

const noticeVariants = cva("rounded-lg border px-3 py-2 text-sm", {
  variants: {
    tone: {
      info: "border-border bg-card text-muted-foreground",
      ok: "border-ok-line bg-ok-soft text-foreground",
      warn: "border-warn-line bg-warn-soft text-warn",
      error: "border-fail bg-fail-soft text-fail",
    },
  },
  defaultVariants: { tone: "info" },
});

/** A line the page says as it is: loading, a refused document, a missing address. */
export function Notice({ className, tone, ...props }: ComponentProps<"p"> & VariantProps<typeof noticeVariants>) {
  return <p className={cn(noticeVariants({ tone }), className)} {...props} />;
}
