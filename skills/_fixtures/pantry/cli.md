# Commands

| command | does | flags |
|---|---|---|
| `pantry init` | creates `data/`, `checks.yaml`, `notify.yaml` | none |
| `pantry add` | writes a new lot (kind lot) | --item --qty --unit --unit-price --total-value --received --best-before --supplier (all required) |
| `pantry restock` | writes a new lot (kind restock) for an item that already has lots | same as add |
| `pantry sell` | records a sale against a lot; sets status sold-out at qty 0 | --lot --qty |
| `pantry discard` | marks a lot thrown away: sets `discarded: true` (does not touch status) | --lot --reason |
| `pantry check` | runs every check in checks.yaml over data/ and prints findings | none |
| `pantry audit` | prints a shelf walk sheet by aisle; the clerk ticks what is physically there; the command reports lots on record but not on the shelf | --aisle |
| `pantry export-xml` | writes lots in Ledgerly XML to stdout | --from --to |
| `pantry notify` | hook run after every write; emails Mara when an item's open qty falls under its threshold in notify.yaml | none (run by the tool) |
