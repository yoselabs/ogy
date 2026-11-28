import type { ComponentProps } from "react";
import { cn } from "./cn";

/** Native scrolling with a thin scrollbar: Radix's ScrollArea writes a <style> element, which a strict CSP refuses. */
export function ScrollArea({ className, ...props }: ComponentProps<"div">) {
  return <div className={cn("overflow-auto [scrollbar-width:thin]", className)} {...props} />;
}
