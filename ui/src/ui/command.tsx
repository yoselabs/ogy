import { Command as Primitive } from "cmdk";
import { type ComponentProps, useEffect, useRef } from "react";
import { cn } from "./cn";

// The shadcn Command: cmdk's list with the board's tokens, inside a native modal <dialog>: the browser traps the focus, makes
// the rest of the page inert, closes on Escape and gives the focus back to what had it. (Radix Dialog would do the same, but its
// scroll lock injects a <style> element, and the page keeps to no injected style.) cmdk itself only sets a hidden label's
// style and one CSS custom property through the CSSOM.

export function CommandDialog({
  label,
  open,
  onOpenChange,
  children,
  ...props
}: {
  label: string;
  open: boolean;
  onOpenChange: (open: boolean) => void;
} & ComponentProps<typeof Primitive>) {
  const dialog = useRef<HTMLDialogElement>(null);
  // `close` fires a task after element.close(); a reopen in between must not be undone by that late event
  const closedHere = useRef(false);
  useEffect(() => {
    const element = dialog.current;
    if (!element) return;
    if (open && !element.open) {
      element.showModal();
      element.querySelector("input")?.focus();
    } else if (!open && element.open) {
      closedHere.current = true;
      element.close();
    }
  }, [open]);
  return (
    <dialog
      ref={dialog}
      aria-label={label}
      className="fixed top-[12vh] left-1/2 m-0 w-[min(40rem,calc(100vw-2rem))] -translate-x-1/2 overflow-hidden rounded-card border border-border bg-card p-0 text-foreground shadow-panel outline-none backdrop:bg-black/40"
      onClose={() => {
        if (closedHere.current) closedHere.current = false;
        else onOpenChange(false);
      }}
      onClick={(event) => {
        if (event.target === event.currentTarget) onOpenChange(false);
      }}
      onKeyDown={(event) => {
        // the board clears its selection on any Escape that reaches the window; this one only closes the palette
        if (event.key !== "Escape") return;
        event.preventDefault();
        event.stopPropagation();
        onOpenChange(false);
      }}
    >
      {open ? (
        <Primitive label={label} {...props}>
          {children}
        </Primitive>
      ) : null}
    </dialog>
  );
}

export function CommandInput({ className, ...props }: ComponentProps<typeof Primitive.Input>) {
  return (
    <Primitive.Input
      className={cn(
        "h-11 w-full border-b border-border bg-transparent px-4 text-sm outline-none placeholder:text-muted-foreground",
        className,
      )}
      {...props}
    />
  );
}

export function CommandList({ className, ...props }: ComponentProps<typeof Primitive.List>) {
  return <Primitive.List className={cn("max-h-[min(26rem,60vh)] overflow-y-auto p-1.5", className)} {...props} />;
}

export function CommandGroup({ className, ...props }: ComponentProps<typeof Primitive.Group>) {
  return (
    <Primitive.Group
      className={cn(
        "[&_[cmdk-group-heading]]:px-2.5 [&_[cmdk-group-heading]]:py-1.5 [&_[cmdk-group-heading]]:text-xs [&_[cmdk-group-heading]]:font-medium [&_[cmdk-group-heading]]:text-muted-foreground",
        className,
      )}
      {...props}
    />
  );
}

export function CommandItem({ className, ...props }: ComponentProps<typeof Primitive.Item>) {
  return (
    <Primitive.Item
      className={cn(
        "flex cursor-pointer items-start gap-2.5 rounded-md px-2.5 py-1.5 text-sm outline-none data-[selected=true]:bg-accent",
        className,
      )}
      {...props}
    />
  );
}
