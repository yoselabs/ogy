# Perspectives and C14 (bead ogy-uvd.9, W4)

Data and a check, before 30D. No DOM, no `src/`, no KB.

- `perspectives.js`: PerspectiveSpec for `business`, `design`, `build`, `operate`, `all`.
  Per hat: `kinds` (card|row|chip|hidden), `layerKinds` (software `rule` differs from product `rule`),
  `links` (arrow|rollup|chip|quicklook|inner, one entry per field word), `lenses` + `lensEffect`
  (coverage, waiting, work, workflow recolour; none moves a card), `layout` (`product` or `joined`).
- `c14.mjs`: `checkC14(model, spec, {band})`, `checkAllHats`, `report`. Each link must land once.
  Rules: no-landing, two-landings, unknown-mode, unknown-kind, dangling-end, inner-across-cards,
  rollup-inside-card, plus spec-shell checks. `inner` is exempt below flow.
- A link whose end the hat does not draw (hidden kind) becomes a quick-look line; a chip needs one
  visible end. Quick look can open any entry, so no hat forbids anything.
- `fixture.mjs`: small model with every kind and field word. Also run against lab 29D data: 82 links, all hats ok.
- `c14.test.mjs`: `node --test`. Injection cases mutate clones of the tables from outside and
  must fail C14 (dropped field per hat, doubled mode, bad mode, removed kind, new data field, broken shell).

My reading, not the strategy's: Operate row, field words the strategy does not name (`when`, `after`,
`max`, `offers`, ...), and `all` on the Joined layout (the contract's 30A example says Product).
Not run in a browser; the page-level C14 (`.link-chip`, `.ql-link`) is 30D's.
