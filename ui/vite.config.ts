import { defineConfig } from "vite";

// The build ships as package data under src/ogy/web/static/app/ and is served at /app/ behind the board's CSP
// (default-src 'self'): no inline script or style, no data: URLs, no import map, nothing from a CDN.
// The page borrows the board's tokens by linking its stylesheet (one owner of every colour). Vite would try to
// resolve a link in the source page, so the tag is written after it has processed the page.
const boardCss = {
  name: "board-css-link",
  transformIndexHtml: {
    order: "post" as const,
    handler: (html: string) =>
      html.replace(
        "<!--board-css-->",
        '<link rel="icon" type="image/svg+xml" href="../icon.svg"><link rel="stylesheet" href="../board.css">',
      ),
  },
};

export default defineConfig({
  plugins: [boardCss],
  base: "./",
  build: {
    outDir: "../src/ogy/web/static/app",
    emptyOutDir: true,
    assetsInlineLimit: 0,
    modulePreload: { polyfill: false },
    cssCodeSplit: false,
    sourcemap: false,
  },
});
