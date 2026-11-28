import { mergeConfig } from "vitest/config";
import viteConfig from "./vite.config";

// Unit tests and the coverage floor; the build itself lives in vite.config.ts.
export default mergeConfig(viteConfig, {
  test: {
    environment: "node",
    include: ["tests/**/*.test.{ts,tsx}"],
    // The floor sits just under the measured coverage (94.2 lines, 84.3 branches, 90.7 functions, 92.9 statements)
    // and only rises. The shell, store and entry are exercised in the browser check, not here.
    coverage: {
      provider: "v8",
      reportsDirectory: "node_modules/.coverage",
      include: ["src/**/*.ts"],
      // Browser-only code (worker entry, canvas measurer, the board mount, focus and quick look, defect hooks, API fetch) is
      // exercised by the lab30 harness through docs/design/board/qa/lab30-adapter.mjs; React components (.tsx) by the page tests.
      exclude: [
        "src/engine/views/defects.ts",
        "src/engine/views/area/board.ts",
        "src/engine/views/area/focus.ts",
        "src/engine/views/area/quicklook.ts",
        "src/engine/views/area/perspective.ts",
        "src/engine/router/elkWorker.ts",
        "src/engine/router/gridWorker.ts",
        "src/engine/text/canvasMeasure.ts",
        "src/features/area-board/deps.ts",
        "src/app/providers/*.ts",
      ],
      thresholds: { lines: 94, branches: 84, functions: 92, statements: 93 },
    },
  },
});
