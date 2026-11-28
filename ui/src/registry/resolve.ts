import { FIELDS } from "./fields";
import { HATS, VIEWS } from "./hats";
import { KINDS } from "./kinds";
import type { FieldView, Hat, HatMode, KindView, ResolvedField, ResolvedKind, ViewSpec } from "./types";

/** The slice of an ontology kind the defaults read: parts make a frame, the rest a note. */
export interface KindDescriptor {
  readonly parts?: readonly string[];
}

export interface RegistryData {
  readonly kinds: Readonly<Record<string, KindView>>;
  readonly fields: Readonly<Record<string, FieldView>>;
  readonly hats: readonly Hat[];
  readonly views: readonly ViewSpec[];
}

export interface Registry {
  kind(kind: string, descriptor?: KindDescriptor): ResolvedKind;
  field(field: string): ResolvedField;
  hatMode(hat: string, kind: string): HatMode;
  hats(): readonly Hat[];
  views(): readonly ViewSpec[];
  /** Kinds of a document the registry has no row for: the coverage list a test and the page both show. */
  undeclared(kinds: Iterable<string>): string[];
}

const FALLBACK_RANK = 500;

export function createRegistry(data: RegistryData): Registry {
  const has = (table: object, key: string) => Object.hasOwn(table, key);
  return {
    kind(kind, descriptor) {
      const declared = has(data.kinds, kind) ? data.kinds[kind] : undefined;
      if (declared) return { ...declared, hint: "declared" };
      const family = (descriptor?.parts?.length ?? 0) > 0 ? "frame" : "note";
      return { icon: "dot", tone: "neutral", family, rank: FALLBACK_RANK, hint: "default" };
    },
    field(field) {
      const declared = has(data.fields, field) ? data.fields[field] : undefined;
      if (declared) return { ...declared, hint: "declared" };
      return { role: "reference", arrow: false, hint: "default" };
    },
    hatMode(hat, kind) {
      const found = data.hats.find((item) => item.id === hat);
      return (found && has(found.kinds, kind) ? found.kinds[kind] : undefined) ?? "quicklook";
    },
    hats: () => data.hats,
    views: () => data.views,
    undeclared: (kinds) => [...new Set(kinds)].filter((kind) => !has(data.kinds, kind)).sort(),
  };
}

export const registry = createRegistry({ kinds: KINDS, fields: FIELDS, hats: HATS, views: VIEWS });
