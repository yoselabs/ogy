import { mergeConfig } from "vitest/config";
import viteConfig from "./vite.config";

// Unit tests and the coverage floor; the build itself lives in vite.config.ts.
export default mergeConfig(viteConfig, {
  test: {
    environment: "node",
    include: ["tests/**/*.test.ts"],
    // The floor sits just under the measured coverage (94.2 lines, 84.3 branches, 90.7 functions, 92.9 statements)
    // and only rises. The shell, store and entry are exercised in the browser check, not here.
    coverage: {
      provider: "v8",
      reportsDirectory: "node_modules/.coverage",
      include: ["src/**/*.ts"],
      // Browser-only code (worker entry, canvas measurer, the flow view, the view host, defect hooks) is exercised by the
      // lab30 harness through docs/design/board/qa/lab30-adapter.mjs, not by node tests.
      exclude: [
        "src/views/flow.ts",
        "src/views/defects.ts",
        "src/views/area/board.ts",
        "src/views/area/focus.ts",
        "src/views/area/quicklook.ts",
        "src/views/area/perspective.ts",
        "src/views/area/chrome.ts",
        "src/shell/host.ts",
        "src/router/elkWorker.ts",
        "src/text/canvasMeasure.ts",
      ],
      thresholds: { lines: 93, branches: 83, functions: 90, statements: 92 },
    },
  },
});
