import type { BandName } from "../../bands/bands";
import { ROW_GAP } from "../../geometry/layout";
import type { GeomTable, NodeGeom } from "../../geometry/types";
import type { Measurer, Rect } from "../../model/types";
import type { BoardModel, PaintChip, PaintEdge } from "../../paint/board";
import type { ModelLink } from "../../projections/cards";
import { withHops } from "../../router/polyline";
import { isShown, type Landing, landingsOf } from "../../projections/perspective";
import { SPECS } from "../../registry/perspectives";
import type { Registry } from "../../registry/resolve";
import type { AreaBoard, LayoutBuild } from "./assemble";

// What one hat draws of one layout in one band: the cards its kinds show (plus the selected card as a ghost when the hat
// hides it), the routes that carry a link it draws as an arrow or roll-up (a roll-up keeps only the members that land on
// it), and the chips for the links it puts on a card. Everything is selected from tables already built: no measuring beyond
// the width of a pill's word, no routing. Cached per (hat, layout, band, ghost).

type HatId = keyof typeof SPECS;

export interface HatModels {
  /** The hat's model of one band of a built layout. */
  model(hat: string, layout: string, band: BandName, ghost: string | null): BoardModel;
  /** Where each link lands (edge, chip or quick-look line) in the hat, layout and band. */
  landings(hat: string, layout: string, band: BandName): ReadonlyMap<string, Landing>;
}

const keyParts = (key: string): [string, string, string] => {
  const [from = "", field = "", to = ""] = key.split(">");
  return [from, field, to];
};

const inside = (frame: Rect, r: Rect): boolean => {
  const [x, y] = [r.x + r.w / 2, r.y + r.h / 2];
  return x >= frame.x && x <= frame.x + frame.w && y >= frame.y && y <= frame.y + frame.h;
};

export function createHatModels(
  board: AreaBoard,
  registry: Registry,
  measure: Measurer,
  dropped: string | null,
): HatModels {
  const cards = board.cards;
  const links = board.scene.allLinks;
  const spec = (hat: string) => SPECS[hat as HatId];
  const indexes = new Map<string, ReadonlyMap<string, string>>();
  const routeIndex = (layout: string, band: BandName, build: LayoutBuild): ReadonlyMap<string, string> => {
    const id = `${layout}|${band}`;
    let found = indexes.get(id);
    if (!found) {
      const made = new Map<string, string>();
      for (const edge of build.models[band].edges) {
        for (const key of edge.members ?? [`${edge.fromAddress}>${edge.field}>${edge.toAddress}`])
          made.set(key, edge.id);
      }
      indexes.set(id, made);
      found = made;
    }
    return found;
  };
  const landed = new Map<string, ReadonlyMap<string, Landing>>();
  const landings = (hat: string, layout: string, band: BandName): ReadonlyMap<string, Landing> => {
    const id = `${hat}|${layout}|${band}`;
    let found = landed.get(id);
    if (!found) {
      const build = board.built.get(layout) as LayoutBuild;
      const index = routeIndex(layout, band, build);
      found = landingsOf(links, {
        spec: spec(hat),
        band,
        card: (card) => cards.get(card),
        routeOf: (key) => index.get(key),
        dropped,
      });
      landed.set(id, found);
    }
    return found;
  };

  const filteredEdges = (build: LayoutBuild, band: BandName, lands: ReadonlyMap<string, Landing>): PaintEdge[] =>
    build.models[band].edges.flatMap((edge) => {
      const all = edge.members ?? [`${edge.fromAddress}>${edge.field}>${edge.toAddress}`];
      const mine = all.filter((key) => {
        const at = lands.get(key);
        return at?.kind === "edge" && at.id === edge.id;
      });
      if (mine.length === 0) return [];
      if (mine.length === all.length) return [edge];
      const [from, field, to] = keyParts(mine[0] as string);
      const words = [...new Set(mine.map((key) => registry.field(keyParts(key)[1]).word ?? keyParts(key)[1]))];
      return [
        {
          ...edge,
          field,
          fromAddress: from,
          toAddress: to,
          tone: registry.field(field).tone ?? edge.tone,
          members: mine.length > 1 ? mine : null,
          label: edge.label ? { ...edge.label, text: words.join(" · ") } : null,
        },
      ];
    });

  /**
   * The edges a hat draws, with their hops worked out again for that set: a hat that draws fewer routes than the layout made
   * must not keep a hop over an arrow that is not there, and an arrow inside a card crosses the arrows between cards too.
   * Every piece is one polyline; a hop belongs to the horizontal one of two crossing pieces and names the other edge.
   */
  const edgesOf = (build: LayoutBuild, band: BandName, lands: ReadonlyMap<string, Landing>): PaintEdge[] => {
    const drawn = filteredEdges(build, band, lands);
    const pieces = drawn.flatMap((edge) => edge.pieces.map((piece, i) => ({ id: `${edge.id}|${i}`, pts: piece.pts })));
    const hops = new Map(withHops(pieces).map((route) => [route.id, route.hops] as const));
    return drawn.map((edge) => ({
      ...edge,
      pieces: edge.pieces.map((piece, i) => ({
        ...piece,
        hops: (hops.get(`${edge.id}|${i}`) ?? []).map((hop) => ({ ...hop, over: hop.over.split("|")[0] as string })),
      })),
    }));
  };

  const chipsOf = (
    table: GeomTable,
    lands: ReadonlyMap<string, Landing>,
    linkOf: ReadonlyMap<string, ModelLink>,
  ): PaintChip[] => {
    const u = table.u;
    const host = new Map<string, Map<string, { key: string; other: string }[]>>();
    for (const [key, at] of lands) {
      const link = linkOf.get(key);
      if (at.kind !== "chip" || !link || !table.cards[at.host]) continue;
      const out = link.fromCard === at.host;
      const byField = host.get(at.host) ?? new Map();
      byField.set(link.field, [
        ...(byField.get(link.field) ?? []),
        { key, other: out ? link.toAddress : link.fromAddress },
      ]);
      host.set(at.host, byField);
    }
    const [h, pad, dot] = [17 * u, 5 * u, 3.5 * u];
    const room = Math.max(1, Math.floor((ROW_GAP - 12 * u) / (h + 3 * u)));
    const nameOf = (address: string) => cards.get(address)?.title ?? address.slice(address.lastIndexOf("/") + 1);
    const out: PaintChip[] = [];
    for (const [id, byField] of host) {
      const rect = table.nodes.find((n) => n.id === id)?.rect as Rect;
      const groups = [...byField].sort(([a], [b]) => a.localeCompare(b));
      // more fields than fit under the card: the last pill holds the rest, every link still has its dot
      const fit =
        groups.length > room
          ? [...groups.slice(0, room - 1), ["more", groups.slice(room - 1).flatMap(([, items]) => items)] as const]
          : groups;
      fit.forEach(([field, items], i) => {
        const word = registry.field(field).word ?? field;
        const w = measure(word, 11 * u, true) + 2 * pad + items.length * (2 * dot + 3 * u);
        const [x, y] = [rect.x + 4 * u, rect.y + rect.h + 6 * u + i * (h + 3 * u)];
        const first = keyParts(items[0]?.key ?? "")[1];
        out.push({
          node: id,
          field,
          word,
          tone: registry.field(first).tone ?? "neutral",
          x,
          y,
          w,
          h,
          dotR: dot,
          dots: items.map((item, k) => ({
            link: item.key,
            cx: x + pad + measure(word, 11 * u, true) + dot + 3 * u + k * (2 * dot + 3 * u),
            cy: y + h / 2,
            title: `${word} ${link2(linkOf, item.key, id)} ${nameOf(item.other)}`,
          })),
        });
      });
    }
    return out;
  };

  const linkOf = new Map(links.map((link) => [link.key, link]));
  const link2 = (map: ReadonlyMap<string, ModelLink>, key: string, host: string): string =>
    map.get(key)?.fromCard === host ? "to" : "from";
  const made = new Map<string, BoardModel>();
  return {
    landings,
    model(hat, layout, band, ghost) {
      const id = `${hat}|${layout}|${band}|${ghost ?? ""}`;
      const have = made.get(id);
      if (have) return have;
      const build = board.built.get(layout) as LayoutBuild;
      const table = build.tables[band];
      const lands = landings(hat, layout, band);
      const shown = (node: NodeGeom) =>
        node.kind !== "area" && (isShown(spec(hat), cards.get(node.id)) || node.id === ghost);
      const cardNodes = table.nodes.filter(shown);
      const frames = table.nodes.filter(
        (node) => node.kind === "area" && cardNodes.some((c) => inside(node.rect, c.rect)),
      );
      const keep = new Set([...frames, ...cardNodes].map((node) => node.id));
      const filtered: GeomTable = {
        ...table,
        nodes: table.nodes.filter((node) => keep.has(node.id)),
        cards: Object.fromEntries(Object.entries(table.cards).filter(([node]) => keep.has(node))),
      };
      const ghosts = new Set(ghost && !isShown(spec(hat), cards.get(ghost)) && keep.has(ghost) ? [ghost] : []);
      const model: BoardModel = {
        table: filtered,
        edges: edgesOf(build, band, lands),
        chips: chipsOf(filtered, lands, linkOf),
        ghosts,
      };
      made.set(id, model);
      return model;
    },
  };
}
