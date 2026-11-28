import type { Recipe } from "./types";

// What a card shows per kind and band (CARD-SPEC section 3), as data. An item is read by `projections/cards.ts`:
//   f:<field>        an own field, worded ("form web")
//   out:<field>      the names of what this entry links to by <field>
//   in:<field>       the names of what links here by <field>
//   n:out:<field>    the same as a count ("2 offers"), n:in:<field> likewise
//   kids:<kind>      the names of the entry's parts of that kind, n:kids:<kind> the count
// `map` is the Map band; `flow` and `detail` add to the band before them. A kind with no row shows its sentence only and
// the card carries the visible "no view hint" mark. Workflow cards have a recipe of their own (geometry/table.ts).
export const RECIPES: Readonly<Record<string, Recipe>> = {
  goal: { map: ["n:in:realizes"], flow: ["out:for", "in:realizes"], detail: ["out:because"] },
  capability: { map: ["n:in:realizes"], flow: ["out:realizes", "in:realizes"], detail: ["out:because"] },
  actor: { map: ["f:nature", "n:in:actor"], flow: ["in:actor", "in:allows", "in:realizes"], detail: ["in:serves"] },
  interface: {
    map: ["f:form", "n:out:shows"],
    flow: ["out:serves", "out:shows", "out:accepts", "out:offers"],
    detail: ["out:allows", "out:includes", "out:satisfies"],
  },
  entity: {
    map: ["n:kids:attribute", "n:kids:state"],
    flow: ["kids:attribute", "kids:state"],
    detail: ["kids:transition"],
  },
  enum: { map: ["f:members"], flow: ["in:of"], detail: ["in:constrains"] },
  quantity: {
    map: ["f:is", "f:unit"],
    flow: ["in:max", "in:after", "in:schedule", "in:default"],
    detail: ["in:constrains"],
  },
  setting: { map: ["f:name", "f:default"], flow: ["in:reads"], detail: ["out:satisfies"] },
  rule: { map: ["n:out:constrains"], flow: ["out:constrains", "in:satisfies"], detail: ["f:proof"] },
  decision: { map: ["n:kids:option"], flow: ["kids:option"], detail: ["f:context", "out:sets"] },
  handler: { map: ["n:out:performs"], flow: ["out:performs", "out:uses"], detail: ["out:satisfies"] },
  dependency: { map: ["f:pin"], flow: ["in:uses", "out:realizes"], detail: ["out:satisfies"] },
  pain: { map: [], flow: ["in:for"], detail: [] },
  principle: { map: [], flow: ["in:because"], detail: ["f:why"] },
  term: { map: ["f:avoid"], flow: [], detail: [] },
  area: { map: ["f:unlike"], flow: [], detail: [] },
};
