import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The build ships as package data in src/ogy/web/static/ and is served at / by `ogy serve` (one process, no front-end server).
// The page keeps to default-src 'self': no inline script or style, no data: URLs, no import map, nothing from a CDN.
// The theme (src/ui/theme.css, Tailwind v4) is the one owner of every colour; vite bundles it into the one stylesheet.
export default defineConfig({
  base: "./",
  plugins: [react(), tailwindcss()],
  // Third-party code is split from ours into stable-named assets/vendor-*.js files, which the Python checks treat as vendored
  // (no colour or size rules for code we do not author; the d3 colour parser alone carries rgb( literals).
  worker: {
    rollupOptions: {
      output: {
        entryFileNames: (chunk) =>
          chunk.name === "gridWorker" ? "assets/vendor-grid-worker.js" : "assets/vendor-elk-worker.js",
      },
    },
  },
  build: {
    outDir: "../src/ogy/web/static",
    emptyOutDir: true,
    assetsInlineLimit: 0,
    modulePreload: { polyfill: false },
    cssCodeSplit: false,
    sourcemap: false,
    rollupOptions: {
      output: {
        // the bundler's runtime chunk is named by its own name: it goes beside the other assets, never at the root
        chunkFileNames: (chunk) => (chunk.name.startsWith("assets/") ? "[name].js" : "assets/[name].js"),
        codeSplitting: { groups: [{ name: "assets/vendor-libs", test: /node_modules/ }] },
      },
    },
  },
});
