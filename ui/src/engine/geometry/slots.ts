import type { BandName } from "../bands/bands";
import type { EffectSpec, RowSpec, SlotSpec } from "../projections/workflow";
import { addText, chipLine, type Env, emptyPiece, even, PAD, type Piece, translate } from "./blocks";

// One slot (a step or an end) of the workflow card, laid out at local origin (0,0) for one band. The slot's world width is
// fixed across bands (the columns are shared), so only what stands inside it changes: Map shows the sentence, Flow adds the
// actor and the rows' names, Detail every row with its condition, handlers and effects.

const ROW_GAP = 5;
const ROW_PAD = 5;

const effectWord: Record<string, string> = {
  create: "+",
  write: "~",
  delete: "-",
  tell: ">",
  transition: ">",
  move: ">",
};

/** An effect badge inside a row: a white box with the verb mark and the entity, then the lines the effect sets. */
function badge(env: Env, owner: string, index: number, effect: EffectSpec, width: number): Piece {
  const u = env.u;
  const piece = emptyPiece();
  const id = `badge/${owner}/${index}`;
  const inner = width - 2 * ROW_PAD * u;
  piece.h = ROW_PAD * u;
  addText(env, piece, id, "badge", `${effectWord[effect.op] ?? "~"} ${effect.target}`, ROW_PAD * u, inner, u);
  for (const line of effect.lines) addText(env, piece, id, "says", line, ROW_PAD * u, inner, u);
  piece.h = even(piece.h - u + ROW_PAD * u);
  piece.parts[id] = { x: 0, y: 0, w: even(width), h: piece.h, kind: "badge", box: owner, tone: effect.op };
  return piece;
}

function rowBody(env: Env, row: RowSpec, band: BandName, width: number): Piece {
  const u = env.u;
  const piece = emptyPiece();
  const inner = width - 2 * ROW_PAD * u;
  piece.h = ROW_PAD * u;
  addText(env, piece, row.id, "row", row.text, ROW_PAD * u, inner, 2 * u);
  if (band !== "detail") {
    piece.h = piece.h - 2 * u + ROW_PAD * u;
    return piece;
  }
  const sub = row.when ? (row.kind === "choice" ? `Only when: ${row.when}` : row.when) : null;
  addText(env, piece, row.id, "says", sub, ROW_PAD * u, inner, 3 * u);
  chipLine(env, piece, `${row.id}/when`, "when", row.reads, "data", ROW_PAD * u, inner, 3 * u);
  row.effects.forEach((effect, i) => {
    const made = badge(env, row.id, i, effect, inner);
    translate(made, ROW_PAD * u, piece.h, piece);
    piece.h += made.h + 3 * u;
  });
  chipLine(env, piece, `${row.id}/performs`, "performs", row.performs, "code", ROW_PAD * u, inner, 3 * u);
  piece.h = even(piece.h - 3 * u + ROW_PAD * u);
  return piece;
}

/** The slot's own head: the sentence (the title when there is none), then the actor chip. */
function slotHead(env: Env, slot: SlotSpec, band: BandName, inner: number, pad: number): Piece {
  const piece = emptyPiece();
  piece.h = pad;
  addText(env, piece, slot.id, band === "map" ? "says" : "title", slot.says ?? slot.title, pad, inner, 4 * env.u);
  if (band !== "map" && slot.actor) chipLine(env, piece, slot.id, null, [slot.actor], "actor", pad, inner, 4 * env.u);
  return piece;
}

export function layoutSlot(env: Env, slot: SlotSpec, band: BandName, width: number): Piece {
  const u = env.u;
  const pad = PAD * u;
  const piece = slotHead(env, slot, band, width - 2 * pad, pad);
  const rows = band === "map" ? [] : slot.rows;
  for (const row of rows) {
    const made = rowBody(env, row, band, width - 2 * pad);
    const top = piece.h;
    const h = even(made.h);
    translate(made, pad, top, piece);
    piece.parts[row.id] = {
      x: even(pad),
      y: even(top),
      w: even(width - 2 * pad),
      h,
      kind: "row",
      box: slot.id,
      tone: row.kind,
    };
    piece.h = even(top) + h + ROW_GAP * u;
  }
  piece.h = even(rows.length > 0 ? piece.h - ROW_GAP * u + pad : piece.h - (piece.h > pad ? 4 * u : 0) + pad);
  piece.parts[slot.id] = {
    x: 0,
    y: 0,
    w: width,
    h: piece.h,
    kind: "slot",
    box: slot.id,
    ...(slot.chip ? { tone: slot.chip } : {}),
  };
  return piece;
}
