import { Maximize } from "lucide-react";
import { useBoard } from "../../app/providers/board";
import { lensBase } from "../../engine/projections/lensMarks";
import { Badge } from "../../ui/badge";
import { Button } from "../../ui/button";
import { Tip } from "../../ui/tooltip";
import { Toggle, ToggleGroup, ToggleGroupItem } from "../../ui/toggle-group";

// The board's toolbar: the hats as one segmented control, the lenses as toggles, the band and zoom the camera is at, Fit.
// It shows what the engine says (`view.chrome`) and sends commands back; the hat and the lens are the engine's.

export function Toolbar() {
  const chrome = useBoard((state) => state.view.chrome);
  const area = useBoard((state) => state.view.area);
  const commands = useBoard((state) => state.commands);
  if (!chrome || !commands) return <div className="h-12 border-b border-border bg-card" />;
  const lens = chrome.lens ? lensBase(chrome.lens) : null;
  return (
    <div
      id="top"
      className="flex min-h-12 flex-wrap items-center gap-x-3 gap-y-2 border-b border-border bg-card px-4 py-2"
    >
      <ToggleGroup
        id="hatbar"
        type="single"
        value={chrome.hat}
        aria-label="Hat"
        onValueChange={(value) => value && commands.hat(value)}
      >
        {chrome.hats.map((hat) => (
          <Tip key={hat.id} label={`${hat.label} hat (key ${hat.key})`}>
            <ToggleGroupItem value={hat.id} data-hat={hat.id}>
              {hat.label}
            </ToggleGroupItem>
          </Tip>
        ))}
      </ToggleGroup>
      {/* biome-ignore lint/a11y/useSemanticElements: a fieldset would bring its own box; this is a plain toggle row */}
      <div className="flex items-center gap-1.5" role="group" aria-label="Lens">
        {chrome.lenses.map((item) => (
          <Tip key={item.id} label={`${item.label} lens`}>
            <Toggle
              pressed={lens === item.id}
              disabled={!item.offered}
              data-lens={item.id}
              onPressedChange={(pressed) => commands.lens(pressed ? item.id : null)}
            >
              {item.label}
            </Toggle>
          </Tip>
        ))}
      </div>
      {chrome.refusal ? (
        <Badge variant="warn" className="lens-why" role="status">
          {chrome.refusal}
        </Badge>
      ) : null}
      <div className="ml-auto flex items-center gap-2">
        {area?.unlike.map((other) => (
          <Tip key={other} label={`${area.name} is not ${other}: see its board`}>
            <a className="area-pill" data-unlike={other} href={`#/board/${encodeURIComponent(other)}`}>
              <Badge className="hover:bg-accent hover:text-foreground">not {other}</Badge>
            </a>
          </Tip>
        ))}
        <Tip label="Zoom band">
          <Badge id="bandlab" className="uppercase tracking-wide">
            {chrome.band}
          </Badge>
        </Tip>
        <Badge id="zoom" className="min-w-12 justify-end">
          {Math.round(chrome.scale * 100)}%
        </Badge>
        <Tip label="Zoom to the whole board (F)">
          <Button id="fit" size="sm" onClick={() => commands.fit()}>
            <Maximize /> Fit
          </Button>
        </Tip>
      </div>
    </div>
  );
}
