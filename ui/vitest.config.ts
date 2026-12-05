import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { mergeConfig } from "vitest/config";
import viteConfig from "./vite.config";

// Unit tests and the coverage floor; the build itself lives in vite.config.ts.
//
// A test outcome must never depend on wall-clock time: no per-test timeout racing real work, no assertion on elapsed time, no
// engine decision read off a clock (tests/clock.test.ts guards that, and builds the lending board under three clocks to prove it).
// Do the expensive build in a beforeAll with timeout 0 and assert in plain tests, so a loaded machine is slower, never red.
// Coverage goes to a per-process temp folder so two runs in one checkout cannot collide on one reports directory.
const coverageDir = mkdtempSync(join(tmpdir(), "ogy-ui-coverage-"));
process.once("exit", () => rmSync(coverageDir, { recursive: true, force: true }));
export default mergeConfig(viteConfig, {
  test: {
    environment: "node",
    include: ["tests/**/*.test.{ts,tsx}"],
    // The floor sits just under the measured coverage (94.2 lines, 84.3 branches, 90.7 functions, 92.9 statements)
    // and only rises. The shell, store and entry are exercised in the browser check, not here.
    coverage: {
      provider: "v8",
      reportsDirectory: coverageDir,
      include: ["src/**/*.ts"],
      // Browser-only code (worker entry, canvas measurer, the board mount, focus and quick look, defect hooks, API fetch) is
      // exercised by the lab30 harness through docs/design/board/qa/lab30-adapter.ts; React components (.tsx) by the page tests.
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
