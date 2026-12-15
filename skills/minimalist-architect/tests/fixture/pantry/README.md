# pantry

Stock records for Corner Deli (one shop, owner Mara Lind, three clerks). Deliveries are entered from supplier
invoices, mostly by an LLM agent working from a photo of the invoice; clerks record sales and discards at the till.
Records are YAML files in `data/`; the CLI `pantry` reads and writes them and runs the checks in `checks.yaml`.
Record language: `lang.md`. Commands: `cli.md`. Error messages: `errors.md`.

## Setup

Before your first write, run `pantry init` in an empty folder. `pantry init` creates `data/`, `checks.yaml` and
`notify.yaml`. Every record lives in `data/`. Do not create `data/` by hand: `pantry init` creates it for you.

Then create the items you sell. An item must exist before a lot can point at it. Items live in `data/items.yaml`.
Each item needs a name, a category, an aisle and an owner.

Then record deliveries. A delivery of an item is a lot. If the item already has lots, use `restock`; if it is the
first delivery, use `add`. Lots live in `data/lots.yaml`.

### Setup, again in short

1. `pantry init` creates `data/` and the config files.
2. Create items in `data/items.yaml` before any lot.
3. Record the first lot of an item with `add`, later lots with `restock`.

### Setup checklist

- [ ] ran `pantry init` (it creates `data/`)
- [ ] items exist in `data/items.yaml` (each with name, category, aisle, owner)
- [ ] first lot via `add`, later lots via `restock`

## Your first delivery

```
pantry add --item "Feta Cheese" --qty 12 --unit pcs --unit-price 3.40 --total-value 40.80 \
  --received 2026-11-28 --best-before 2026-12-20 --supplier "Dodoni" 
```

## History

- 2025-06: the accountant moved from Ledgerly to a spreadsheet Mara keeps; `export-xml` was written for Ledgerly.
- 2026-02-01: `value-mismatch` added after lot totals drifted from qty x price.
- 2026-03-14: Dodoni recalled hummus lot L-0412; `recall` kind and `recall-block` check added the same week.
