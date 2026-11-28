import { mergeConfig } from "vitest/config";
import viteConfig from "./vite.config";

// Unit tests and the coverage floor; the build itself lives in vite.config.ts.
export default mergeConfig(viteConfig, {
  test: {
    environment: "node",
    include: ["tests/**/*.test.ts"],
    // The floor sits just under the measured coverage (80.5 lines, 70.4 branches, 74.7 functions, 79.4 statements)
    // and only rises. The shell, store and entry are exercised in the browser check, not here.
    coverage: {
      provider: "v8",
      reportsDirectory: "node_modules/.coverage",
      include: ["src/**/*.ts"],
      thresholds: { lines: 80, branches: 70, functions: 74, statements: 79 },
    },
  },
});
