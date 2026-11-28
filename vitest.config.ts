// A pointer, not a second config: the coverage thresholds live in ui/vitest.config.ts and `just ui-test` runs from ui/.
// blueprint's stack.node.coverage floor check looks for vitest.config.* with "thresholds" at the repo root, whatever
// the node root is (blueprint bug: _floor_holds drops the root); delete this file when that is fixed.
export { default } from "./ui/vitest.config";
