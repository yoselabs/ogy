import { Button } from "../../ui/button";

// The keys of the deck, listed. There is no key that answers for the owner or answers everything at once.

const ROWS: readonly (readonly [string, string])[] = [
  ["Right arrow", "next decision"],
  ["Left arrow", "back to the one before"],
  ["1 to 9", "pick that option (it is only picked; nothing is recorded)"],
  ["Enter", "record the picked answer (Ctrl+Enter inside a text field)"],
  ["P", "show or hide the proposal"],
  ["D", "open or close the details of every option (change sketch, in words, reach)"],
  ["L", "later: leave this decision for the end of the sitting"],
  ["U", "undo: reopen the last answer given in this sitting"],
  ["?", "this help"],
  ["Escape", "close this help"],
];

export function Help({ onClose }: { onClose: () => void }) {
  return (
    <section
      aria-label="Keyboard help"
      data-part="help"
      className="flex flex-col gap-2 rounded-lg border border-border bg-card px-4 py-3 text-sm shadow-card"
    >
      <dl className="grid grid-cols-[8rem_1fr] gap-x-3 gap-y-1">
        {ROWS.map(([key, what]) => (
          <div key={key} className="contents">
            <dt>
              <kbd className="rounded border border-border px-1 font-mono text-xs">{key}</kbd>
            </dt>
            <dd>{what}</dd>
          </div>
        ))}
      </dl>
      <div>
        <Button size="sm" onClick={onClose}>
          Close
        </Button>
      </div>
    </section>
  );
}
