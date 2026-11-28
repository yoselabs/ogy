import { ToggleGroup as Group, Toggle as TogglePrimitive } from "radix-ui";
import type { ComponentProps } from "react";
import { cn } from "./cn";

const item =
  "inline-flex h-7 items-center justify-center gap-1 rounded-md px-2.5 text-xs font-medium text-muted-foreground outline-none transition-colors hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-40 data-[state=on]:bg-card data-[state=on]:text-foreground data-[state=on]:shadow-card";

/** A segmented control: one value is on (the hats). */
export function ToggleGroup({ className, ...props }: ComponentProps<typeof Group.Root>) {
  return (
    <Group.Root className={cn("inline-flex items-center gap-0.5 rounded-lg bg-muted p-0.5", className)} {...props} />
  );
}

export function ToggleGroupItem({ className, ...props }: ComponentProps<typeof Group.Item>) {
  return <Group.Item className={cn(item, className)} {...props} />;
}

/** A single two-state button (the lenses). */
export function Toggle({ className, ...props }: ComponentProps<typeof TogglePrimitive.Root>) {
  return (
    <TogglePrimitive.Root
      className={cn(
        item,
        "border border-border bg-card shadow-card data-[state=on]:border-primary data-[state=on]:text-primary",
        className,
      )}
      {...props}
    />
  );
}
