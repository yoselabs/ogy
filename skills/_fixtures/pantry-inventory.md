# Panel inventory: pantry (as of 2026-12-01)

One row per part. Ids are fixed for the panel; every lens reports against them. The system itself is in `pantry/`.

| id | part | kind of part | where defined |
|---|---|---|---|
| K1 | item | record kind | pantry/lang.md |
| K2 | lot | record kind | pantry/lang.md |
| K3 | restock | record kind | pantry/lang.md |
| K4 | recall | record kind | pantry/lang.md |
| F1 | lot.total_value | field | pantry/lang.md |
| F2 | lot.status | field | pantry/lang.md |
| F3 | lot.discarded | field | pantry/lang.md |
| F4 | owner (item.owner, recall.owner) | field | pantry/lang.md |
| F5 | item.category | field | pantry/lang.md |
| F6 | item.aisle | field | pantry/lang.md |
| F7 | --unit flag / lot.unit | field | pantry/cli.md, pantry/lang.md |
| F8 | item.name as key | field | pantry/lang.md, pantry/tool/lookup.py |
| C1 | pantry init | command | pantry/cli.md |
| C2 | pantry add | command | pantry/cli.md |
| C3 | pantry restock | command | pantry/cli.md |
| C4 | pantry sell | command | pantry/cli.md |
| C5 | pantry discard | command | pantry/cli.md |
| C6 | pantry check | command | pantry/cli.md |
| C7 | pantry audit | command | pantry/cli.md |
| C8 | pantry export-xml | command | pantry/cli.md |
| C9 | pantry notify | hook | pantry/cli.md, pantry/notify.yaml |
| X1 | expiry-past | check | pantry/checks.yaml |
| X2 | title-case | check | pantry/checks.yaml |
| X3 | value-mismatch | check | pantry/checks.yaml |
| X4 | supplier-known | check | pantry/checks.yaml |
| X5 | recall-block | check | pantry/checks.yaml |
| X6 | unit-required | check | pantry/checks.yaml |
| D1 | README Setup section | instruction text | pantry/README.md |
| D2 | error messages E01-E41 | instruction text | pantry/errors.md |
| V1 | E1 value-gate eval and its claims | evaluation | pantry/evals/E1-value-gate/ |
| V2 | E2 example-first eval | evaluation | pantry/evals/E2-example-first/ |
| V3 | E3 title-case report eval | evaluation | pantry/evals/E3-title-report/ |
| V4 | E4 proposal | evaluation | pantry/evals/E4-proposal.md |
