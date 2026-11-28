import type { BandName } from "../bands/bands";
import type { WorkflowScene } from "../projections/workflow";
import { AREAS_PAD, addText, chipLine, type Env, emptyPiece, even, PAD, type Piece, titlePxOf } from "./blocks";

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

export function layoutHead(base: Env, scene: WorkflowScene, band: BandName, width: number): Head {
  const env: Env = { ...base, titlePx: titlePxOf(band) };
  const u = env.u;
  const pad = (band === "areas" ? AREAS_PAD : PAD) * u;
  const inner = width - 2 * pad;
  const iconW = band === "areas" ? 0 : even(titlePxOf(band) * u * 1.25);
  const textX = band === "areas" ? even(pad) : even(pad + iconW + 4 * u);
  const textW = inner - (textX - pad);
  const strip = emptyPiece();
  strip.h = pad;
  addText(env, strip, "head", "title", scene.title, textX, textW, 2 * u);
  if (band !== "names" && band !== "areas") addText(env, strip, "head", "chip", "workflow", textX, textW, 2 * u);
  const stripH =
    band === "areas"
      ? even(Math.max(strip.h - 2 * u, 4 * u) + pad)
      : even(Math.max(strip.h - 2 * u, pad + iconW) + pad);
  const piece = emptyPiece();
  piece.texts.push(...strip.texts);
  piece.parts.head = { x: 0, y: 0, w: width, h: stripH, kind: "head", box: "card", tone: "behaviour" };
  if (band !== "areas")
    piece.parts.icon = { x: even(pad), y: even(pad), w: iconW, h: iconW, kind: "icon", box: "card", tone: "flow" };
  if (scene.status && band !== "areas") {
    const d = even(6 * u);
    piece.parts.dot = {
      x: even(width - pad - d),
      y: even(pad),
      w: d,
      h: d,
      kind: "dot",
      box: "card",
      tone: scene.status,
    };
  }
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
