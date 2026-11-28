# lab30 wrap (bead ogy-uvd.4)

Pure ES module for the board's balanced title wrap (research 2.3 D8, check C6). No DOM; `measure(str, px) -> width` is passed in.

- `wrapText(text, {measure, width, fontPx, minPx=11, capWidth=480, pad=0})` returns `{lines, fontPx, width, truncated, src, fit}`.
- `width` is the box width; the text area is `width - pad`. Breaks only at spaces and after hyphens, never inside a word.
- Fewest lines first, then least sum of squared slack (balanced, not greedy).
- A piece wider than the box: lower `fontPx` to `minPx`, then widen to longest piece + `pad` up to `capWidth`, then ellipsis (`truncated: true`). `fit.need` says which step ran.
- `src` is always the full original text; `joinLines(lines)` equals `normalise(src)` (C6).
- A line that breaks at a space after a hyphen keeps one trailing space so the join stays exact.
- Browser: `measure = (s, px) => { ctx.font = px + 'px ' + family; return ctx.measureText(s).width; }`.
- Test: `node --test wrap.test.mjs`.
