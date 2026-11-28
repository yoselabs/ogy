import { joinedLayout } from "./joined";
import type { Layout } from "./layout";
import { productLayout } from "./layout";

/** The layouts of the board by id (a hat names one in its PerspectiveSpec). Add a layout: add an entry. */
export const LAYOUTS: Readonly<Record<string, Layout>> = {
  product: productLayout,
  joined: joinedLayout,
};
