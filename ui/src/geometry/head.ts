import type { BandName } from "../bands/bands";
import type { WorkflowScene } from "../projections/workflow";
import { addText, chipLine, type Env, emptyPiece, even, PAD, type Piece, TITLE_PX } from "./blocks";

// The head of the workflow card per band. Areas: a coloured strip and nothing else (a card there is a mark). Names: the
// name, large. Map: name, sentence, starter and counts. Flow and Detail: name, sentence and starter.

export interface Head {
  readonly piece: Piece;
  readonly stripH: number;
  readonly bodyTop: number;
}

function counts(scene: WorkflowScene): string {
  const steps = scene.slots.filter((slot) => slot.kind !== "end");
  const ends = scene.slots.filter((slot) => slot.kind === "end");
  const by = (result: string) => ends.filter((slot) => slot.chip === result).length;
  const ending = [`${by("success")} success`, `${by("failure")} failure`].join(", ");
  return `${steps.length} steps. Ends: ${ending}.`;
}

export function layoutHead(env: Env, scene: WorkflowScene, band: BandName, width: number): Head {
  const u = env.u;
  const pad = PAD * u;
  const inner = width - 2 * pad;
  const strip = emptyPiece();
  strip.h = pad;
  if (band !== "areas") addText(env, strip, "head", "title", scene.title, pad, inner, 0);
  else strip.h += TITLE_PX * u * 1.25;
  const stripH = even(strip.h + pad);
  const piece = emptyPiece();
  piece.texts.push(...strip.texts);
  piece.parts.head = { x: 0, y: 0, w: width, h: stripH, kind: "head", box: "card" };
  if (band === "areas" || band === "names") return { piece, stripH, bodyTop: stripH };
  const intro = emptyPiece();
  intro.h = stripH + pad;
  addText(env, intro, "head", "says", scene.says, pad, inner, 4 * u);
  chipLine(env, intro, "head", "actor", scene.starter ? [scene.starter] : [], "actor", pad, inner, 4 * u);
  if (band === "map") addText(env, intro, "head", "chip", counts(scene), pad, inner, 4 * u);
  piece.texts.push(...intro.texts);
  Object.assign(piece.parts, intro.parts);
  return { piece, stripH, bodyTop: even(intro.h + pad - 4 * u) };
}
