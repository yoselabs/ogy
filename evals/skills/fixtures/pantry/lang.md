# Record language

Two files: `data/items.yaml` (kind `item`) and `data/lots.yaml` (kinds `lot`, `restock`), plus `data/recalls.yaml`
(kind `recall`). Every record is a YAML mapping with `kind` first.

## item
| field | required | meaning |
|---|---|---|
| name | yes | the item's name; also its key: lots point at an item by this name |
| category | yes | food type: dairy, deli, bakery, dry, drinks, produce |
| aisle | yes | shelf location code, A1..C6, used for the shelf map and the audit walk |
| unit | yes | how the item is counted: pcs, kg, l |
| owner | yes | the supplier's contact person for this item |

## lot
| field | required | meaning |
|---|---|---|
| id | yes | L-NNNN, assigned by `pantry add` / `pantry restock` |
| item | yes | name of an item |
| qty | yes | quantity received |
| unit | yes | pcs, kg or l; must equal the item's unit |
| unit_price | yes | price per unit on the invoice |
| total_value | yes | qty x unit_price, written by the clerk or agent |
| received | yes | date |
| best_before | yes | date |
| supplier | yes | supplier name |
| status | no | open, sold-out, discarded (default open) |
| discarded | no | true when the lot was thrown away (added 2025-11 for the waste report) |

## restock
Same fields as `lot`. A `restock` is a lot of an item that already has at least one lot. `pantry restock` refuses an
item with no lots ("use add for a first delivery").

## recall
| field | required | meaning |
|---|---|---|
| id | yes | R-NN |
| item | yes | name of an item |
| lots | yes | list of lot ids |
| reason | yes | text |
| date | yes | date announced |
| owner | yes | the clerk handling the recall in the shop |
| closed | no | date the recall was closed |

## Rules
- A lot's `item` must name an existing item exactly (see `tool/lookup.py`).
- `status: discarded` and `discarded: true` both mark a thrown-away lot; the waste report reads `discarded`,
  the shelf map reads `status`.
