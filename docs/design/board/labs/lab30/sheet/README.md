# Lab 30 contact sheet and visual regression (bead ogy-uvd.10)

Strategy section 5 (six scenes). Scenes are named in `scenes.json` and applied with `__board.scene(name)` (CONTRACT section 7).
- `node sheet/build-sheet.mjs [--page=lab30a-standalone.html] [--scene=a,b]`: one fresh Chromium page per scene at 1440x1000, writes
  `out/<scene>.png` and `out/contact-sheet.html` (self-contained, base64, each tile has scene name, band, camera and a `#scene=` link).
- `node sheet/compare.mjs [--limit=0.5] [--tol=24]`: `out/` against `accepted/`; a pixel differs if any channel is off by more than tol;
  a scene fails over limit percent, writes `out/<scene>.diff.png` (red), exit 1. `--accept` copies `out/` to `accepted/`.
- Scenes whose stage is not built (`{pending}`: design-coverage 30D, loan-selected 30C) get a placeholder tile and no png.
- Node only, reuses `shots/cdp.mjs`; run from `lab30/`. `out/` is not committed; `accepted/` is the baseline.
- Accepted baseline = 30A at commit time, five scenes. Re-accept only after the owner has looked at the sheet.
- Known gap: `fit` and `lend-borrow-33` land in band `areas`, the contract expects `names` (30B).
Proof: two identical builds compare at 0.000%; scale 1.05 instead of 1.00 on borrow-100 fails at 11.1%.
