# Panel format

The block every lens ends with. Each lens skill carries a generated copy of the marked block in its own SKILL.md (`just lens-text`; edit it here, never in a lens); a prompt-only role and a skill that predates the panel (ontology-designer) get this file in their brief. The runner rejects a lens output that breaks it and reruns that lens once with the error.

<!-- lens-block:start -->
The block every run ends with, standalone or in a panel, so that a synthesiser can merge this lens with others item by item.

```
Lens: <skill name>
Inventory: <the inventory's path or title and its date or version; "own" when this run built it>
Coverage: examined <N> of <M> items; not examined: <ids, or "none">   (M: the inventory ids in scope; N: those with a row)
| rank | item | finding | move | evidence | risk | impact | confidence |
```

- **item**: one inventory id, copied exactly. Every examined id gets exactly one row, so a merger can join lenses on this column. A finding that spans several ids goes on each of their rows and names the others in the finding cell. Several claims about one id go in that one row; the move is this lens's verdict on the item's job as a whole. A finding about something the inventory lacks goes in a row whose rank cell is `new` and whose item cell starts with `new: `, for example `| new | new: shelf map | ...`; never an id of your own making (such as `N1`), and never also in the ranked rows. Those rows come after the ranked rows and are not counted in Coverage.
- **finding**: one sentence, cause then effect.
- **move**: one entry from this lens's closed set, exactly as spelled there. Never free text.
- **evidence**: a quote with its location, a count this run produced, or a tag: `(inventory's word)`, `(owner's word)`, `(documented count)`, `(recalled)`, `(illustration)`.
- **risk**: what goes wrong if the move is taken and the finding is wrong. For a move that leaves the part as it is: what goes wrong if the part is cut anyway.
- **impact**: `high` changes what every user or run must do, or a decision that is wrong today; `medium` costs some users or runs; `low` a smell with evidence behind it.
- **confidence**, set by the evidence and nothing else:
  - `high`: read from the system itself in this run, and no reading that could reverse it is left reachable and undone;
  - `medium`: read from the system, but from a sample, or a reading that could reverse it was out of reach (named under Not checked);
  - `low`: resting on the inventory's word, someone's word, or recalled practice.
- **rank**: impact first, then confidence, then the number of items affected. Every examined item gets a row, including those the lens leaves as they are and those it cannot judge: leaving a part as it is, is a finding.
- The inventory fixes scope and ids, never facts. Where the system behind it can be read, the evidence comes from the system. Where it cannot, the row carries `(inventory's word)` and confidence `low`.
<!-- lens-block:end -->
